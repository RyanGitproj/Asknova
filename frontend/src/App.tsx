import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import LoadingSpinner from '@/components/LoadingSpinner';

const Home: React.FC = React.lazy(() => import('@/pages/Home'));
const Chat: React.FC = React.lazy(() => import('@/pages/Chat'));
const Datasets: React.FC = React.lazy(() => import('@/pages/Datasets'));

const App: React.FC = () => {
  return (
    <React.Suspense
      fallback={
        <div className="flex h-screen items-center justify-center bg-nova-dark-bg">
          <LoadingSpinner size="lg" />
        </div>
      }
    >
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/datasets" element={<Datasets />} />
        <Route path="/chat" element={<Chat />} />
        <Route path="/chat/:datasetId" element={<Chat />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </React.Suspense>
  );
};

export default App;
