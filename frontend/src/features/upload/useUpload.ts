import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { useAppStore } from '@/store';
import { getSampleCsvFile } from '@/lib/sampleData';
import type { Dataset } from '@/types';

interface UseUploadReturn {
  uploadMutation: ReturnType<typeof useMutation<Dataset, Error, File>>;
  isUploading: boolean;
  uploadError: Error | null;
  uploadFile: (file: File) => void;
  uploadDemo: () => void;
  isDemoUploading: boolean;
  demoMutation: ReturnType<typeof useMutation<Dataset, Error, void>>;
}

export function useUpload(): UseUploadReturn {
  const queryClient = useQueryClient();
  const setActiveDataset = useAppStore((s) => s.setActiveDataset);

  const uploadMutation = useMutation<Dataset, Error, File>({
    mutationFn: (file: File) => api.datasets.uploadFile(file),
    onSuccess: (dataset: Dataset) => {
      setActiveDataset(dataset);
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
    },
  });

  const demoMutation = useMutation<Dataset, Error, void>({
    mutationFn: () => {
      const file = getSampleCsvFile();
      return api.datasets.uploadFile(file);
    },
    onSuccess: (dataset: Dataset) => {
      setActiveDataset(dataset);
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
    },
  });

  return {
    uploadMutation,
    isUploading: uploadMutation.isPending,
    uploadError: uploadMutation.error,
    uploadFile: (file: File) => uploadMutation.mutate(file),
    uploadDemo: () => demoMutation.mutate(),
    isDemoUploading: demoMutation.isPending,
    demoMutation,
  };
}
