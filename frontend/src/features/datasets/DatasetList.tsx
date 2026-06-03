import React from 'react';
import { Database } from 'lucide-react';
import LoadingSkeleton from '@/components/LoadingSkeleton';
import ErrorMessage from '@/components/ErrorMessage';
import DatasetCard from './DatasetCard';
import { useDatasets } from './useDatasets';

const DatasetList: React.FC = () => {
  const { datasets, isLoading, error, deleteDataset, refetch } = useDatasets();

  if (isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }, (_, i) => (
          <div
            key={i}
            className="rounded-xl border border-[#262626] bg-[#141414] p-5"
          >
            <LoadingSkeleton lines={4} />
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return <ErrorMessage message={error.message} onRetry={() => refetch()} />;
  }

  if (!datasets || datasets.datasets.length === 0) {
    return (
      <div className="rounded-xl border border-[#262626] bg-[#141414] px-6 py-16 text-center animate-fade-in">
        <Database className="mx-auto mb-4 h-12 w-12 text-gray-600" />
        <h3 className="mb-1 text-lg font-medium text-gray-300">
          No datasets yet
        </h3>
        <p className="text-sm text-gray-500">
          Upload your first file! We support CSV, XLSX, and PDF.
        </p>
      </div>
    );
  }

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {datasets.datasets.map((dataset) => (
        <DatasetCard
          key={dataset.id}
          dataset={dataset}
          onDelete={deleteDataset}
        />
      ))}
    </div>
  );
};

export default DatasetList;
