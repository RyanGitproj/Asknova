import React from 'react';

type SpinnerSize = 'sm' | 'md' | 'lg';

interface LoadingSpinnerProps {
  size?: SpinnerSize;
  className?: string;
}

const sizeMap: Record<SpinnerSize, string> = {
  sm: 'h-4 w-4 border-2',
  md: 'h-8 w-8 border-2',
  lg: 'h-12 w-12 border-3',
};

const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = 'md',
  className = '',
}) => {
  return (
    <div
      className={`
        inline-block rounded-full
        border-nova-dark-border border-t-nova-green
        animate-spin
        ${sizeMap[size]}
        ${className}
      `}
      role="status"
      aria-label="Loading"
    />
  );
};

export default LoadingSpinner;
