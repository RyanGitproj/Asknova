import React, { useState, useMemo } from 'react';
import { ArrowUpDown, ArrowUp, ArrowDown, Rows3 } from 'lucide-react';

type SortDirection = 'asc' | 'desc' | null;

interface SortState {
  column: string | null;
  direction: SortDirection;
}

interface ResultTableProps {
  data: Record<string, unknown>[];
  className?: string;
}

function getSortIcon(
  column: string,
  sortState: SortState
): React.ReactNode {
  if (sortState.column !== column || sortState.direction === null) {
    return <ArrowUpDown className="h-3.5 w-3.5 text-gray-500" />;
  }
  if (sortState.direction === 'asc') {
    return <ArrowUp className="h-3.5 w-3.5 text-nova-green" />;
  }
  return <ArrowDown className="h-3.5 w-3.5 text-nova-green" />;
}

const ResultTable: React.FC<ResultTableProps> = ({ data, className = '' }) => {
  const [sortState, setSortState] = useState<SortState>({
    column: null,
    direction: null,
  });

  const columns = useMemo<string[]>(() => {
    if (data.length === 0) return [];
    return Object.keys(data[0]);
  }, [data]);

  const handleSort = (column: string) => {
    setSortState((prev) => {
      if (prev.column !== column) {
        return { column, direction: 'asc' };
      }
      if (prev.direction === 'asc') {
        return { column, direction: 'desc' };
      }
      if (prev.direction === 'desc') {
        return { column: null, direction: null };
      }
      return { column, direction: 'asc' };
    });
  };

  const sortedData = useMemo(() => {
    if (!sortState.column || !sortState.direction) return data;

    return [...data].sort((a, b) => {
      const valA = a[sortState.column as string];
      const valB = b[sortState.column as string];

      if (valA === null || valA === undefined) return 1;
      if (valB === null || valB === undefined) return -1;

      const numA = Number(valA);
      const numB = Number(valB);

      if (!isNaN(numA) && !isNaN(numB)) {
        return sortState.direction === 'asc' ? numA - numB : numB - numA;
      }

      const strA = String(valA);
      const strB = String(valB);
      const comparison = strA.localeCompare(strB);
      return sortState.direction === 'asc' ? comparison : -comparison;
    });
  }, [data, sortState]);

  if (data.length === 0) {
    return (
      <div className="rounded-lg border border-nova-dark-border bg-nova-dark-card px-4 py-8 text-center text-sm text-gray-500">
        No results to display
      </div>
    );
  }

  return (
    <div
      className={`rounded-lg border border-nova-dark-border overflow-hidden animate-fade-in ${className}`}
    >
      <div className="flex items-center justify-between border-b border-nova-dark-border bg-nova-dark-card px-4 py-2">
        <div className="flex items-center gap-2">
          <Rows3 className="h-4 w-4 text-nova-green" />
          <span className="text-xs font-semibold uppercase tracking-wider text-nova-green">
            Query Results
          </span>
        </div>
        <span className="text-xs text-gray-400">
          {data.length} row{data.length !== 1 ? 's' : ''}
        </span>
      </div>
      <div className="max-h-96 overflow-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 z-10 bg-nova-dark-card">
            <tr className="border-b border-nova-dark-border">
              {columns.map((col) => (
                <th
                  key={col}
                  onClick={() => handleSort(col)}
                  className="cursor-pointer whitespace-nowrap px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider text-nova-green transition-colors hover:text-green-400"
                >
                  <div className="flex items-center gap-1.5">
                    {col}
                    {getSortIcon(col, sortState)}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-nova-dark-border">
            {sortedData.map((row, rowIdx) => (
              <tr
                key={rowIdx}
                className="bg-nova-dark-bg transition-colors hover:bg-nova-dark-card/50"
              >
                {columns.map((col) => (
                  <td
                    key={col}
                    className="whitespace-nowrap px-4 py-2.5 font-mono text-xs text-gray-300"
                  >
                    {row[col] !== null && row[col] !== undefined
                      ? String(row[col])
                      : '—'}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default ResultTable;
