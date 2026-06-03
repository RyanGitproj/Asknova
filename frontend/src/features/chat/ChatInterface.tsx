import React, { useRef, useEffect, useState } from 'react';
import { Bot, Database, Zap, ZapOff } from 'lucide-react';
import LoadingSkeleton from '@/components/LoadingSkeleton';
import ChatMessage from './ChatMessage';
import ChatInput from './ChatInput';
import { useChat } from './useChat';
import { useAppStore } from '@/store';

interface ChatInterfaceProps {
  datasetId?: string;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ datasetId }) => {
  const activeDataset = useAppStore((s) => s.activeDataset);
  const {
    messages,
    isLoading,
    isStreaming,
    useStreaming,
    setUseStreaming,
    sendMessage,
    clearMessages,
    conversationId,
    setConversationId,
  } = useChat();
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [initialLoad, setInitialLoad] = useState(true);

  const effectiveDatasetId = datasetId ?? activeDataset?.id;

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (effectiveDatasetId) {
      setInitialLoad(false);
    }
  }, [effectiveDatasetId]);

  const handleSend = async () => {
    const trimmed = inputValue.trim();
    if (!trimmed || !effectiveDatasetId || isLoading) return;

    setInputValue('');

    try {
      const response = await sendMessage(
        effectiveDatasetId,
        trimmed,
        conversationId
      );
      setConversationId(response.conversation_id);
    } catch {
      // Error is handled inside chatStore
    }
  };

  // No dataset selected
  if (!effectiveDatasetId) {
    return (
      <div className="flex h-full flex-col items-center justify-center text-center animate-fade-in">
        <Database className="mb-4 h-16 w-16 text-gray-700" />
        <h2 className="mb-2 text-xl font-semibold text-gray-300">
          Select a dataset to start chatting
        </h2>
        <p className="max-w-md text-sm text-gray-500">
          Choose a dataset from the sidebar or upload a new one to begin asking
          questions.
        </p>
      </div>
    );
  }

  if (initialLoad) {
    return (
      <div className="flex h-full items-center justify-center p-8">
        <LoadingSkeleton lines={4} />
      </div>
    );
  }

  const handleNewChat = () => {
    clearMessages();
    setInputValue('');
  };

  return (
    <div className="flex h-full flex-col">
      {/* Dataset header */}
      <div className="flex items-center justify-between border-b border-nova-dark-border bg-nova-dark-card/50 px-4 py-3">
        <div className="flex items-center gap-2">
          <Database className="h-4 w-4 text-nova-green" />
          <span className="text-sm font-medium text-white">
            {activeDataset?.name ?? 'Dataset'}
          </span>
          {activeDataset && (
            <span className="rounded-md bg-nova-green/10 px-2 py-0.5 text-xs text-nova-green">
              {activeDataset.file_type.toUpperCase()}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setUseStreaming(!useStreaming)}
            className={`flex items-center gap-1 rounded-md px-2 py-1 text-xs transition-colors ${
              useStreaming
                ? 'bg-nova-green/10 text-nova-green hover:bg-nova-green/20'
                : 'bg-gray-700/50 text-gray-400 hover:bg-gray-700 hover:text-gray-300'
            }`}
            title={useStreaming ? 'Streaming mode ON – tokens appear as they arrive' : 'Streaming mode OFF – waiting for full response'}
          >
            {useStreaming ? <Zap className="h-3 w-3" /> : <ZapOff className="h-3 w-3" />}
            {useStreaming ? 'Stream' : 'Batch'}
          </button>
          <button
            onClick={handleNewChat}
            className="rounded-md px-3 py-1 text-xs text-gray-400 transition-colors hover:bg-nova-dark-border hover:text-white"
          >
            New Chat
          </button>
        </div>
      </div>

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-4 py-6 scrollbar-thin">
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center text-center">
            <Bot className="mb-4 h-16 w-16 text-gray-700" />
            <h2 className="mb-2 text-xl font-semibold text-gray-300">
              Ask anything about your data
            </h2>
            <p className="max-w-md text-sm text-gray-500">
              Type a question in natural language and AskNova will generate SQL,
              query your data, and return insights.
            </p>
          </div>
        )}

        <div className="space-y-6">
          {messages.map((msg) => (
            <ChatMessage key={msg.id} message={msg} />
          ))}

          {isStreaming && (
            <div className="flex items-center gap-2 text-sm text-nova-green/80 animate-fade-in">
              <Zap className="h-4 w-4 animate-pulse" />
              <span>Streaming response…</span>
            </div>
          )}
          {isLoading && !isStreaming && messages.length > 0 && (
            <div className="flex items-center gap-2 text-sm text-gray-400 animate-fade-in">
              <Bot className="h-4 w-4 text-nova-green animate-pulse" />
              <span>Analyzing your question…</span>
            </div>
          )}
        </div>

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <ChatInput
        value={inputValue}
        onChange={setInputValue}
        onSend={handleSend}
        disabled={!effectiveDatasetId}
        loading={isLoading}
      />
    </div>
  );
};

export default ChatInterface;
