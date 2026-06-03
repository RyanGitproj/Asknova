import React from 'react';
import { MessageSquare, Trash2, Plus } from 'lucide-react';
import LoadingSkeleton from '@/components/LoadingSkeleton';
import { useConversations } from './useConversations';
import { useChat } from '@/features/chat/useChat';

interface ConversationSidebarProps {
  datasetId: string | undefined;
  onNewChat: () => void;
}

const ConversationSidebar: React.FC<ConversationSidebarProps> = ({
  datasetId,
  onNewChat,
}) => {
  const { conversations, isLoading, deleteConversation } =
    useConversations(datasetId);
  const { loadConversation } = useChat();

  const handleConversationClick = async (conversationId: string) => {
    await loadConversation(conversationId);
  };

  return (
    <div className="flex h-full flex-col">
      {/* New Chat button */}
      <button
        onClick={onNewChat}
        className="mb-3 flex w-full items-center justify-center gap-2 rounded-lg border border-nova-dark-border bg-nova-dark-bg px-3 py-2 text-xs font-medium text-gray-300 transition-colors hover:border-nova-green/50 hover:text-nova-green"
      >
        <Plus className="h-3.5 w-3.5" />
        New Chat
      </button>

      {/* Loading state */}
      {isLoading && <LoadingSkeleton lines={4} />}

      {/* Empty state */}
      {!isLoading && (!conversations || conversations.length === 0) && (
        <div className="py-8 text-center">
          <MessageSquare className="mx-auto mb-2 h-8 w-8 text-gray-700" />
          <p className="text-xs text-gray-600">No conversations yet</p>
        </div>
      )}

      {/* Conversation list */}
      {!isLoading && conversations && conversations.length > 0 && (
        <div className="flex-1 space-y-1 overflow-y-auto scrollbar-thin">
          {conversations.map((conversation) => (
            <div
              key={conversation.id}
              className="group flex items-center gap-2 rounded-lg px-3 py-2 text-left transition-colors hover:bg-nova-dark-border cursor-pointer"
              onClick={() => handleConversationClick(conversation.id)}
            >
              <MessageSquare className="h-3.5 w-3.5 flex-shrink-0 text-gray-500" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-gray-300">
                  {conversation.title || 'Untitled Conversation'}
                </p>
                <p className="text-[10px] text-gray-600">
                  {new Date(conversation.updated_at).toLocaleDateString()}
                </p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteConversation(conversation.id);
                }}
                className="flex-shrink-0 rounded p-1 text-gray-600 opacity-0 transition-all hover:bg-nova-dark-bg hover:text-red-400 group-hover:opacity-100"
                aria-label="Delete conversation"
              >
                <Trash2 className="h-3 w-3" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default ConversationSidebar;
