import React, { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { FileUp, FileText, FileSpreadsheet, FileType } from 'lucide-react';

interface FileDropzoneProps {
  onFileAccepted: (file: File) => void;
  className?: string;
}

const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

const ACCEPTED_TYPES: Record<string, string[]> = {
  'text/csv': ['.csv'],
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
  'application/vnd.ms-excel': ['.xls'],
  'application/pdf': ['.pdf'],
};

const fileTypeIcons: Record<string, React.ReactNode> = {
  csv: <FileSpreadsheet className="h-8 w-8 text-nova-green" />,
  xlsx: <FileSpreadsheet className="h-8 w-8 text-blue-400" />,
  xls: <FileSpreadsheet className="h-8 w-8 text-blue-400" />,
  pdf: <FileText className="h-8 w-8 text-red-400" />,
};

function getFileExtension(fileName: string): string {
  return fileName.split('.').pop()?.toLowerCase() ?? '';
}

const FileDropzone: React.FC<FileDropzoneProps> = ({
  onFileAccepted,
  className = '',
}) => {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        onFileAccepted(acceptedFiles[0]);
      }
    },
    [onFileAccepted]
  );

  const { getRootProps, getInputProps, isDragActive, acceptedFiles } =
    useDropzone({
      onDrop,
      accept: ACCEPTED_TYPES,
      maxSize: MAX_FILE_SIZE,
      multiple: false,
    });

  const hasFile = acceptedFiles.length > 0;
  const fileExt = hasFile ? getFileExtension(acceptedFiles[0].name) : '';

  return (
    <div
      {...getRootProps()}
      className={`
        relative cursor-pointer rounded-xl border-2 border-dashed
        transition-all duration-300 ease-in-out
        ${
          isDragActive
            ? 'border-nova-green bg-nova-green/5 scale-[1.01]'
            : hasFile
            ? 'border-nova-green/50 bg-nova-dark-card'
            : 'border-nova-dark-border bg-nova-dark-card hover:border-gray-500'
        }
        ${className}
      `}
    >
      <input {...getInputProps()} />

      <div className="flex flex-col items-center justify-center gap-3 px-6 py-12">
        {hasFile ? (
          <>
            {fileTypeIcons[fileExt] ?? <FileType className="h-8 w-8 text-gray-400" />}
            <p className="text-sm font-medium text-white">
              {acceptedFiles[0].name}
            </p>
            <p className="text-xs text-gray-400">
              {(acceptedFiles[0].size / 1024 / 1024).toFixed(2)} MB — Click or
              drop to replace
            </p>
          </>
        ) : isDragActive ? (
          <>
            <FileUp className="h-10 w-10 text-nova-green animate-bounce" />
            <p className="text-sm font-medium text-nova-green">
              Drop your file here…
            </p>
          </>
        ) : (
          <>
            <FileUp className="h-10 w-10 text-gray-500" />
            <p className="text-sm font-medium text-gray-300">
              Drop your file here or click to browse
            </p>
            <p className="text-xs text-gray-500">
              Supports CSV, XLSX, PDF — Max 50 MB
            </p>
          </>
        )}
      </div>
    </div>
  );
};

export default FileDropzone;
