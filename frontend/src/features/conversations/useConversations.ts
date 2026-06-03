import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { Conversation } from '@/types';

interface UseConversationsReturn {
  conversations: Conversation[] | undefined;
  isLoading: boolean;
  deleteConversation: (id: string) => void;
}

export function useConversations(datasetId: string | undefined): UseConversationsReturn {
  const queryClient = useQueryClient();

  const query = useQuery<Conversation[], Error>({
    queryKey: ['conversations', datasetId],
    queryFn: () => api.conversations.listConversations(datasetId!),
    enabled: !!datasetId,
  });

  const deleteMutation = useMutation<void, Error, string>({
    mutationFn: (id: string) => api.conversations.deleteConversation(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations', datasetId] });
    },
  });

  return {
    conversations: query.data,
    isLoading: query.isLoading,
    deleteConversation: (id: string) => deleteMutation.mutate(id),
  };
}
