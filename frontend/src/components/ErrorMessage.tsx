import React from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';

interface ErrorMessageProps {
  message: string;
  onRetry?: () => void;
  className?: string;
}

const ErrorMessage: React.FC<ErrorMessageProps> = ({
  message,
  onRetry,
  className = '',
}) => {
  return (
    <div
      className={`
        flex items-start gap-3 rounded-lg border border-red-900/50
        bg-red-950/20 px-4 py-3 animate-fade-in
        ${className}
      `}
      role="alert"
    >
      <AlertCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-red-400" />
      <div className="flex-1">
        <p className="text-sm font-medium text-red-300">Error</p>
        <p className="mt-1 text-sm text-red-400/80">{message}</p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="flex-shrink-0 rounded-md p-1.5 text-red-400 transition-colors hover:bg-red-900/30 hover:text-red-300"
          aria-label="Retry"
        >
          <RefreshCw className="h-4 w-4" />
        </button>
      )}
    </div>
  );
};

export default ErrorMessage;
