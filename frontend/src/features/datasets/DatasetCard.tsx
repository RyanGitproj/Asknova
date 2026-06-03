import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileText,
  FileSpreadsheet,
  Trash2,
  Table2,
  File,
  AlertTriangle,
} from 'lucide-react';
import type { Dataset, FileType } from '@/types';
import { useAppStore } from '@/store';

const fileTypeIcons: Record<FileType, React.ReactNode> = {
  csv: <FileText className="h-5 w-5 text-green-400" />,
  xlsx: <FileSpreadsheet className="h-5 w-5 text-blue-400" />,
  pdf: <File className="h-5 w-5 text-red-400" />,
};

interface DatasetCardProps {
  dataset: Dataset;
  onDelete: (id: string) => void;
}

const DatasetCard: React.FC<DatasetCardProps> = ({ dataset, onDelete }) => {
  const navigate = useNavigate();
  const setActiveDataset = useAppStore((s) => s.setActiveDataset);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const handleClick = () => {
    setActiveDataset(dataset);
    navigate(`/chat/${dataset.id}`);
  };

  const handleDeleteClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirmDelete) {
      onDelete(dataset.id);
      setConfirmDelete(false);
    } else {
      setConfirmDelete(true);
      setTimeout(() => setConfirmDelete(false), 3000);
    }
  };

  const formattedDate = new Date(dataset.created_at).toLocaleDateString(
    undefined,
    {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    }
  );

  return (
    <div
      onClick={handleClick}
      className="group cursor-pointer rounded-xl border border-[#262626] bg-[#141414] p-5 transition-all duration-200 hover:border-nova-green/50 hover:shadow-lg hover:shadow-nova-green/5 animate-fade-in"
    >
      <div className="mb-3 flex items-start justify-between">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-nova-dark-bg">
          {fileTypeIcons[dataset.file_type]}
        </div>

        <button
          onClick={handleDeleteClick}
          className={`
            rounded-md p-1.5 transition-all duration-200
            ${
              confirmDelete
                ? 'bg-red-500/20 text-red-400'
                : 'text-gray-600 opacity-0 group-hover:opacity-100 hover:bg-nova-dark-border hover:text-red-400'
            }
          `}
          aria-label={confirmDelete ? 'Confirm delete' : 'Delete dataset'}
        >
          {confirmDelete ? (
            <AlertTriangle className="h-4 w-4" />
          ) : (
            <Trash2 className="h-4 w-4" />
          )}
        </button>
      </div>

      <h3 className="mb-1 truncate font-medium text-white">{dataset.name}</h3>

      <div className="flex flex-wrap items-center gap-2 text-xs text-gray-500">
        <span className="rounded-md bg-nova-dark-bg px-2 py-0.5 uppercase">
          {dataset.file_type}
        </span>
        {dataset.row_count !== null && (
          <span className="flex items-center gap-1">
            <Table2 className="h-3 w-3" />
            {dataset.row_count.toLocaleString()} rows
          </span>
        )}
        {dataset.page_count !== null && (
          <span className="flex items-center gap-1">
            <FileText className="h-3 w-3" />
            {dataset.page_count} pages
          </span>
        )}
      </div>

      <div className="mt-3 border-t border-[#262626] pt-3 text-xs text-gray-600">
        {formattedDate}
      </div>
    </div>
  );
};

export default DatasetCard;
