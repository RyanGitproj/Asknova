import React, { useState } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { Copy, Check, Database } from 'lucide-react';

interface SqlDisplayProps {
  sql: string;
  className?: string;
}

const SqlDisplay: React.FC<SqlDisplayProps> = ({ sql, className = '' }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(sql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback for environments where clipboard API is not available
      const textArea = document.createElement('textarea');
      textArea.value = sql;
      document.body.appendChild(textArea);
      textArea.select();
      document.execCommand('copy');
      document.body.removeChild(textArea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div
      className={`rounded-lg border border-nova-dark-border overflow-hidden animate-fade-in ${className}`}
    >
      <div className="flex items-center justify-between border-b border-nova-dark-border bg-nova-dark-card px-4 py-2">
        <div className="flex items-center gap-2">
          <Database className="h-4 w-4 text-nova-green" />
          <span className="text-xs font-semibold uppercase tracking-wider text-nova-green">
            Generated SQL
          </span>
        </div>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 rounded-md px-2 py-1 text-xs text-gray-400 transition-colors hover:bg-nova-dark-border hover:text-white"
          aria-label="Copy SQL"
        >
          {copied ? (
            <>
              <Check className="h-3.5 w-3.5 text-nova-green" />
              <span className="text-nova-green">Copied!</span>
            </>
          ) : (
            <>
              <Copy className="h-3.5 w-3.5" />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <div className="max-h-80 overflow-auto">
        <SyntaxHighlighter
          language="sql"
          style={vscDarkPlus}
          customStyle={{
            margin: 0,
            padding: '1rem',
            background: '#0d0d0d',
            fontSize: '0.8125rem',
            lineHeight: '1.6',
          }}
          wrapLongLines
        >
          {sql}
        </SyntaxHighlighter>
      </div>
    </div>
  );
};

export default SqlDisplay;
