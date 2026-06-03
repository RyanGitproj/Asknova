import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Zap, Database, FileText, Cpu, Play } from 'lucide-react';
import Layout from '@/components/Layout';
import UploadSection from '@/features/upload/UploadSection';
import { useUpload } from '@/features/upload/useUpload';
import LoadingSpinner from '@/components/LoadingSpinner';

const Home: React.FC = () => {
  const navigate = useNavigate();
  const { demoMutation, isDemoUploading } = useUpload();
  const [demoError, setDemoError] = useState<string | null>(null);

  const handleDemo = () => {
    setDemoError(null);
    demoMutation.mutate(undefined, {
      onSuccess: (dataset) => {
        navigate(`/chat/${dataset.id}`);
      },
      onError: (err) => {
        setDemoError(err.message || 'Demo upload failed');
      },
    });
  };

  return (
    <Layout>
      <div className="animate-fade-in">
        {/* Hero Section */}
        <div className="flex flex-col items-center text-center">
          <div className="mb-6 flex h-20 w-20 items-center justify-center rounded-2xl bg-nova-green/10">
            <Zap className="h-10 w-10 text-nova-green" />
          </div>
          <h1 className="mb-3 text-4xl font-bold tracking-tight sm:text-5xl">
            <span className="text-white">Ask</span>
            <span className="text-nova-green">Nova</span>
          </h1>
          <p className="mb-2 text-xl text-gray-300">
            AI-Powered Data Analysis
          </p>
          <p className="mb-8 max-w-lg text-gray-400">
            Upload your data, ask questions in plain English, and get instant
            AI-powered insights with generated SQL, RAG search, and
            visualizations.
          </p>
        </div>

        {/* Upload Section */}
        <UploadSection />

        {/* Demo Button */}
        <div className="mx-auto mt-6 max-w-xl flex flex-col items-center">
          <div className="flex w-full items-center gap-4">
            <div className="h-px flex-1 bg-[#262626]" />
            <span className="text-xs font-medium uppercase tracking-wider text-gray-500">
              or
            </span>
            <div className="h-px flex-1 bg-[#262626]" />
          </div>

          <button
            onClick={handleDemo}
            disabled={isDemoUploading}
            className="mt-4 flex items-center gap-2 rounded-lg border border-nova-green/40 bg-transparent px-5 py-2.5 text-sm font-semibold text-nova-green transition-all duration-200 hover:border-nova-green hover:bg-nova-green/10 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isDemoUploading ? (
              <>
                <LoadingSpinner size="sm" />
                Loading Demo…
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Try Demo
              </>
            )}
          </button>

          {demoError && (
            <p className="mt-2 text-xs text-red-400">{demoError}</p>
          )}

          <p className="mt-2 text-xs text-gray-500">
            Pre-loaded sales dataset with 10 rows
          </p>
        </div>

        {/* Feature Cards */}
        <div className="mx-auto mt-16 grid max-w-3xl gap-6 sm:grid-cols-3">
          <div
            className="rounded-xl border border-nova-dark-border bg-nova-dark-card p-6 transition-all duration-300 hover:border-nova-green/40 animate-slide-up"
          >
            <Database className="mb-3 h-8 w-8 text-nova-green" />
            <h3 className="mb-1 font-semibold text-white">SQL Analysis</h3>
            <p className="text-sm text-gray-400">
              Upload CSV or Excel files and ask questions. AI generates and
              executes SQL queries in real time.
            </p>
          </div>

          <div
            className="rounded-xl border border-nova-dark-border bg-nova-dark-card p-6 transition-all duration-300 hover:border-nova-green/40 animate-slide-up"
            style={{ animationDelay: '0.1s' }}
          >
            <FileText className="mb-3 h-8 w-8 text-nova-green" />
            <h3 className="mb-1 font-semibold text-white">RAG Search</h3>
            <p className="text-sm text-gray-400">
              Upload PDF documents and search through them with AI-powered
              retrieval-augmented generation.
            </p>
          </div>

          <div
            className="rounded-xl border border-nova-dark-border bg-nova-dark-card p-6 transition-all duration-300 hover:border-nova-green/40 animate-slide-up"
            style={{ animationDelay: '0.2s' }}
          >
            <Cpu className="mb-3 h-8 w-8 text-nova-green" />
            <h3 className="mb-1 font-semibold text-white">Multi-Provider LLM</h3>
            <p className="text-sm text-gray-400">
              Switch between Groq, Gemini, and local Ollama models seamlessly.
              Choose the best provider for your task.
            </p>
          </div>
        </div>
      </div>
    </Layout>
  );
};

export default Home;
