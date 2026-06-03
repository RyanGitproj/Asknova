import React, { useState } from 'react';
import { ChevronDown, ChevronUp, BookOpen } from 'lucide-react';
import type { SourcePassage } from '@/types';

interface SourcePassagesProps {
  passages: SourcePassage[];
  className?: string;
}

function getScoreColor(score: number): string {
  if (score >= 0.8) return 'text-nova-green';
  if (score >= 0.5) return 'text-yellow-400';
  return 'text-red-400';
}

function getScoreBarWidth(score: number): string {
  return `${Math.round(score * 100)}%`;
}

const SourcePassages: React.FC<SourcePassagesProps> = ({
  passages,
  className = '',
}) => {
  const [expandedIndices, setExpandedIndices] = useState<Set<number>>(
    new Set()
  );

  const toggleExpanded = (index: number) => {
    setExpandedIndices((prev) => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  };

  if (passages.length === 0) {
    return null;
  }

  return (
    <div className={`space-y-3 animate-fade-in ${className}`}>
      <div className="flex items-center gap-2">
        <BookOpen className="h-4 w-4 text-nova-green" />
        <span className="text-xs font-semibold uppercase tracking-wider text-nova-green">
          Source Passages
        </span>
      </div>

      <div className="space-y-2">
        {passages.map((passage, index) => {
          const isExpanded = expandedIndices.has(index);
          const isLong = passage.text.length > 200;
          const displayText =
            isLong && !isExpanded
              ? `${passage.text.slice(0, 200)}…`
              : passage.text;

          return (
            <div
              key={index}
              className="rounded-lg border border-nova-dark-border bg-nova-dark-card p-4 transition-colors hover:border-gray-600"
            >
              <div className="mb-2 flex items-center justify-between">
                <span className="inline-flex items-center rounded-md bg-nova-green/10 px-2.5 py-0.5 text-xs font-medium text-nova-green">
                  Page {passage.page}
                </span>

                <div className="flex items-center gap-2">
                  <div className="h-1.5 w-16 overflow-hidden rounded-full bg-nova-dark-border">
                    <div
                      className="h-full rounded-full bg-nova-green transition-all duration-300"
                      style={{ width: getScoreBarWidth(passage.score) }}
                    />
                  </div>
                  <span
                    className={`text-xs font-medium ${getScoreColor(passage.score)}`}
                  >
                    {(passage.score * 100).toFixed(0)}%
                  </span>
                </div>
              </div>

              <p className="text-sm leading-relaxed text-gray-300">
                {displayText}
              </p>

              {isLong && (
                <button
                  onClick={() => toggleExpanded(index)}
                  className="mt-2 flex items-center gap-1 text-xs text-nova-green transition-colors hover:text-green-400"
                >
                  {isExpanded ? (
                    <>
                      <ChevronUp className="h-3.5 w-3.5" />
                      Show less
                    </>
                  ) : (
                    <>
                      <ChevronDown className="h-3.5 w-3.5" />
                      Show more
                    </>
                  )}
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default SourcePassages;
