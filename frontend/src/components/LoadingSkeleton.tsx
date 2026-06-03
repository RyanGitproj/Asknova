import React from 'react';

interface LoadingSkeletonProps {
  lines?: number;
  className?: string;
}

const LoadingSkeleton: React.FC<LoadingSkeletonProps> = ({
  lines = 3,
  className = '',
}) => {
  return (
    <div className={`animate-pulse space-y-3 ${className}`}>
      {Array.from({ length: lines }, (_, index) => (
        <div
          key={index}
          className={`
            h-4 rounded bg-nova-dark-border
            ${index === lines - 1 ? 'w-2/3' : 'w-full'}
          `}
        />
      ))}
    </div>
  );
};

export default LoadingSkeleton;
