import React, { useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { Database } from 'lucide-react';
import Layout from '@/components/Layout';
import ChatInterface from '@/features/chat/ChatInterface';
import ConversationSidebar from '@/features/conversations/ConversationSidebar';
import { useAppStore } from '@/store';
import { useChat } from '@/features/chat/useChat';

const Chat: React.FC = () => {
  const { datasetId } = useParams<{ datasetId: string }>();
  const activeDataset = useAppStore((s) => s.activeDataset);
  const { clearMessages } = useChat();

  const effectiveDatasetId = datasetId ?? activeDataset?.id;

  const handleNewChat = useCallback(() => {
    clearMessages();
  }, [clearMessages]);

  // No dataset selected at all
  if (!effectiveDatasetId) {
    return (
      <Layout>
        <div className="flex h-[60vh] flex-col items-center justify-center text-center animate-fade-in">
          <Database className="mb-4 h-16 w-16 text-gray-700" />
          <h2 className="mb-2 text-xl font-semibold text-gray-300">
            Select a dataset to start chatting
          </h2>
          <p className="max-w-md text-sm text-gray-500">
            Choose a dataset from the Datasets page or upload a new file to
            begin.
          </p>
        </div>
      </Layout>
    );
  }

  return (
    <Layout
      sidebar={
        <ConversationSidebar
          datasetId={effectiveDatasetId}
          onNewChat={handleNewChat}
        />
      }
    >
      <div className="-mx-4 -my-6 sm:-mx-6 lg:-mx-8">
        <ChatInterface datasetId={effectiveDatasetId} />
      </div>
    </Layout>
  );
};

export default Chat;
