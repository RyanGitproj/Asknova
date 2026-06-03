import React from 'react';
import Layout from '@/components/Layout';
import UploadSection from '@/features/upload/UploadSection';
import DatasetList from '@/features/datasets/DatasetList';

const Datasets: React.FC = () => {
  return (
    <Layout>
      <div className="animate-fade-in">
        {/* Page header */}
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Datasets</h1>
            <p className="mt-1 text-sm text-gray-400">
              Manage your uploaded datasets
            </p>
          </div>
        </div>

        {/* Upload section */}
        <div className="mb-8">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-gray-500">
            Upload New Dataset
          </h2>
          <UploadSection />
        </div>

        {/* Divider */}
        <div className="mb-8 border-t border-nova-dark-border" />

        {/* Dataset list */}
        <div>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-gray-500">
            Your Datasets
          </h2>
          <DatasetList />
        </div>
      </div>
    </Layout>
  );
};

export default Datasets;
