import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, ArrowRight } from 'lucide-react';
import FileDropzone from '@/components/FileDropzone';
import Button from '@/components/Button';
import ErrorMessage from '@/components/ErrorMessage';
import LoadingSpinner from '@/components/LoadingSpinner';
import { useUpload } from './useUpload';

const UploadSection: React.FC = () => {
  const navigate = useNavigate();
  const { uploadMutation, isUploading, uploadError } = useUpload();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState(false);

  const handleFileAccepted = (file: File) => {
    setSelectedFile(file);
    setUploadSuccess(false);
  };

  const handleUpload = () => {
    if (!selectedFile) return;
    uploadMutation.mutate(selectedFile, {
      onSuccess: (dataset) => {
        setUploadSuccess(true);
        setSelectedFile(null);
        setTimeout(() => {
          navigate(`/chat/${dataset.id}`);
        }, 1200);
      },
    });
  };

  return (
    <div className="mx-auto max-w-xl animate-fade-in">
      <FileDropzone onFileAccepted={handleFileAccepted} />

      {uploadError && (
        <ErrorMessage
          message={uploadError.message}
          onRetry={handleUpload}
          className="mt-4"
        />
      )}

      {isUploading && (
        <div className="mt-4 flex items-center justify-center gap-2 text-sm text-gray-400">
          <LoadingSpinner size="sm" />
          <span>Processing your file…</span>
        </div>
      )}

      {uploadSuccess && (
        <div className="mt-4 flex items-center justify-center gap-2 text-sm text-nova-green animate-fade-in">
          <CheckCircle2 className="h-5 w-5" />
          <span>Upload complete! Redirecting to chat…</span>
        </div>
      )}

      <div className="mt-4 flex justify-center">
        <Button
          size="lg"
          onClick={handleUpload}
          loading={isUploading}
          disabled={!selectedFile || isUploading || uploadSuccess}
        >
          Upload & Analyze
          <ArrowRight className="h-4 w-4" />
        </Button>
      </div>
    </div>
  );
};

export default UploadSection;
