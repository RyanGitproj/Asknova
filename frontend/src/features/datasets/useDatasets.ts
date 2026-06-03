import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import type { DatasetList } from '@/types';

interface UseDatasetsReturn {
  datasets: DatasetList | undefined;
  isLoading: boolean;
  error: Error | null;
  deleteDataset: (id: string) => void;
  refetch: () => void;
}

export function useDatasets(): UseDatasetsReturn {
  const queryClient = useQueryClient();

  const query = useQuery<DatasetList, Error>({
    queryKey: ['datasets'],
    queryFn: () => api.datasets.listDatasets(),
  });

  const deleteMutation = useMutation<void, Error, string>({
    mutationFn: (id: string) => api.datasets.deleteDataset(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
    },
  });

  return {
    datasets: query.data,
    isLoading: query.isLoading,
    error: query.error,
    deleteDataset: (id: string) => deleteMutation.mutate(id),
    refetch: query.refetch,
  };
}
