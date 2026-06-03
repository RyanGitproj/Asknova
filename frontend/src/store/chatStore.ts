import { create } from 'zustand';
import { api } from '@/lib/api';
import type { Message, QueryResponse, QueryRequest } from '@/types';
import { useAppStore } from './index';

interface ChatState {
  messages: Message[];
  currentQuery: string;
  isLoading: boolean;
  isStreaming: boolean;
  useStreaming: boolean;
  conversationId: string | undefined;

  setUseStreaming: (value: boolean) => void;
  setConversationId: (id: string | undefined) => void;
  sendMessage: (
    datasetId: string,
    question: string,
    conversationId?: string
  ) => Promise<QueryResponse>;
  loadConversation: (conversationId: string) => Promise<void>;
  clearMessages: () => void;
}

// Stream buffer for batching token updates (avoid excessive re-renders)
let streamBuffer = '';
let flushTimer: ReturnType<typeof setTimeout> | null = null;
let streamingMessageId: string | null = null;

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [],
  currentQuery: '',
  isLoading: false,
  isStreaming: false,
  useStreaming: true,
  conversationId: undefined,

  setUseStreaming: (value) => set({ useStreaming: value }),
  setConversationId: (id) => set({ conversationId: id }),

  sendMessage: async (datasetId, question, convId) => {
    const state = get();
    const llmProvider = useAppStore.getState().llmProvider;

    set({ currentQuery: question });

    // Add user message
    const userMessage: Message = {
      id: `user-${Date.now()}`,
      conversation_id: convId ?? '',
      role: 'user',
      content: question,
      metadata_json: null,
      created_at: new Date().toISOString(),
    };
    set((s) => ({ messages: [...s.messages, userMessage], isLoading: true }));

    try {
      if (state.useStreaming) {
        // Streaming path
        const assistantId = `assistant-stream-${Date.now()}`;
        streamingMessageId = assistantId;
        streamBuffer = '';

        const placeholderMessage: Message = {
          id: assistantId,
          conversation_id: convId ?? '',
          role: 'assistant',
          content: '',
          metadata_json: null,
          created_at: new Date().toISOString(),
        };
        set((s) => ({
          messages: [...s.messages, placeholderMessage],
          isStreaming: true,
        }));

        const request: QueryRequest = {
          question,
          conversation_id: convId,
          llm_provider: llmProvider,
        };

        const onToken = (token: string) => {
          streamBuffer += token;
          if (!flushTimer) {
            flushTimer = setTimeout(() => {
              const accumulated = streamBuffer;
              const msgId = streamingMessageId;
              streamBuffer = '';
              flushTimer = null;
              if (!msgId) return;

              set((s) => ({
                messages: s.messages.map((msg) =>
                  msg.id === msgId
                    ? { ...msg, content: (msg.content ?? '') + accumulated }
                    : msg
                ),
              }));
            }, 16);
          }
        };

        try {
          const response = await api.query.askDatasetStream(
            datasetId,
            request,
            onToken
          );

          // Flush remaining buffer
          if (flushTimer) {
            clearTimeout(flushTimer);
            flushTimer = null;
          }
          streamingMessageId = null;

          // Update with final response
          set((s) => ({
            messages: s.messages.map((msg) =>
              msg.id === assistantId
                ? {
                    ...msg,
                    content: response.answer,
                    conversation_id: response.conversation_id,
                    metadata_json: {
                      sql_query: response.sql_query,
                      result_table: response.result_table,
                      source_passages: response.source_passages,
                    },
                  }
                : msg
            ),
            conversationId: response.conversation_id,
            isStreaming: false,
            isLoading: false,
            currentQuery: '',
          }));

          return response;
        } catch (error) {
          if (flushTimer) {
            clearTimeout(flushTimer);
            flushTimer = null;
          }
          streamingMessageId = null;

          const errMsg =
            error instanceof Error ? error.message : 'Streaming failed';

          set((s) => ({
            messages: s.messages.map((msg) =>
              msg.id === assistantId
                ? {
                    ...msg,
                    content: msg.content
                      ? `${msg.content}\n\n⚠️ Stream interrupted: ${errMsg}`
                      : `Error: ${errMsg}`,
                  }
                : msg
            ),
            isStreaming: false,
            isLoading: false,
            currentQuery: '',
          }));

          throw error;
        }
      } else {
        // Non-streaming path
        const request: QueryRequest = {
          question,
          conversation_id: convId,
          llm_provider: llmProvider,
        };

        const response = await api.query.askDataset(datasetId, request);

        const assistantMessage: Message = {
          id: `assistant-${Date.now()}`,
          conversation_id: response.conversation_id,
          role: 'assistant',
          content: response.answer,
          metadata_json: {
            sql_query: response.sql_query,
            result_table: response.result_table,
            source_passages: response.source_passages,
          },
          created_at: new Date().toISOString(),
        };

        set((s) => ({
          messages: [...s.messages, assistantMessage],
          conversationId: response.conversation_id,
          isLoading: false,
          currentQuery: '',
        }));

        return response;
      }
    } catch {
      set({ isLoading: false, currentQuery: '' });
      throw new Error('Failed to send message');
    }
  },

  loadConversation: async (conversationId) => {
    set({ isLoading: true });
    try {
      const fetchedMessages = await api.conversations.getMessages(
        conversationId
      );
      set({ messages: fetchedMessages, conversationId, isLoading: false });
    } catch {
      set({ messages: [], conversationId, isLoading: false });
    }
  },

  clearMessages: () => {
    set({
      messages: [],
      currentQuery: '',
      conversationId: undefined,
    });
  },
}));
