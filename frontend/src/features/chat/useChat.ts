/**
 * Chat hook — thin convenience wrapper around the shared Zustand chat store.
 *
 * All components that call useChat() share the SAME state because the state
 * lives in the Zustand store (chatStore.ts), not in local useState.
 */
import { useChatStore } from '@/store/chatStore';
import type { QueryResponse } from '@/types';

interface UseChatReturn {
  messages: ReturnType<typeof useChatStore.getState>['messages'];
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

export function useChat(): UseChatReturn {
  const messages = useChatStore((s) => s.messages);
  const currentQuery = useChatStore((s) => s.currentQuery);
  const isLoading = useChatStore((s) => s.isLoading);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const useStreaming = useChatStore((s) => s.useStreaming);
  const conversationId = useChatStore((s) => s.conversationId);
  const setUseStreaming = useChatStore((s) => s.setUseStreaming);
  const setConversationId = useChatStore((s) => s.setConversationId);
  const sendMessage = useChatStore((s) => s.sendMessage);
  const loadConversation = useChatStore((s) => s.loadConversation);
  const clearMessages = useChatStore((s) => s.clearMessages);

  return {
    messages,
    currentQuery,
    isLoading,
    isStreaming,
    useStreaming,
    conversationId,
    setUseStreaming,
    setConversationId,
    sendMessage,
    loadConversation,
    clearMessages,
  };
}
