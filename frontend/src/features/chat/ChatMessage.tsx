import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Copy, Check, Bot, User } from 'lucide-react';
import SqlDisplay from '@/components/SqlDisplay';
import ResultTable from '@/components/ResultTable';
import SourcePassages from '@/components/SourcePassages';
import type { Message, SourcePassage } from '@/types';

interface ChatMessageProps {
  message: Message;
}

const ChatMessage: React.FC<ChatMessageProps> = ({ message }) => {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const sqlQuery = message.metadata_json?.sql_query as string | undefined;
  const resultTable = message.metadata_json?.result_table as
    | Record<string, unknown>[]
    | undefined;
  const sourcePassages = message.metadata_json?.source_passages as
    | SourcePassage[]
    | undefined;

  const hasMetadata =
    (sqlQuery !== undefined && sqlQuery !== null) ||
    (resultTable !== undefined && resultTable !== null) ||
    (sourcePassages !== undefined && sourcePassages !== null);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      const textArea = document.createElement('textarea');
      textArea.value = message.content;
      document.body.appendChild(textArea);
      textArea.select();
      document.execCommand('copy');
      document.body.removeChild(textArea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const formattedTime = new Date(message.created_at).toLocaleTimeString(
    undefined,
    {
      hour: '2-digit',
      minute: '2-digit',
    }
  );

  return (
    <div
      className={`flex gap-3 animate-fade-in ${
        isUser ? 'justify-end' : 'justify-start'
      }`}
    >
      {/* Assistant avatar */}
      {!isUser && (
        <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-nova-green/10">
          <Bot className="h-4 w-4 text-nova-green" />
        </div>
      )}

      {/* Message bubble */}
      <div
        className={`group relative max-w-2xl space-y-3 ${
          isUser
            ? 'rounded-2xl rounded-tr-sm bg-nova-green/10 px-4 py-3'
            : ''
        }`}
      >
        {/* Content */}
        {isUser ? (
          <p className="text-sm text-white">{message.content}</p>
        ) : (
          <div className="prose prose-invert prose-sm max-w-none">
            <ReactMarkdown>{message.content}</ReactMarkdown>
          </div>
        )}

        {/* Metadata components for assistant messages */}
        {!isUser && hasMetadata && (
          <div className="space-y-3">
            {sqlQuery && <SqlDisplay sql={sqlQuery} />}
            {resultTable && resultTable.length > 0 && (
              <ResultTable data={resultTable} />
            )}
            {sourcePassages && sourcePassages.length > 0 && (
              <SourcePassages passages={sourcePassages} />
            )}
          </div>
        )}

        {/* Footer: timestamp + copy for assistant */}
        {!isUser && (
          <div className="flex items-center justify-between pt-1">
            <span className="text-[10px] text-gray-600">{formattedTime}</span>
            <button
              onClick={handleCopy}
              className="flex items-center gap-1 rounded-md px-2 py-1 text-xs text-gray-500 opacity-0 transition-all duration-200 hover:bg-nova-dark-border hover:text-white group-hover:opacity-100"
              aria-label="Copy message"
            >
              {copied ? (
                <>
                  <Check className="h-3 w-3 text-nova-green" />
                  <span className="text-nova-green">Copied!</span>
                </>
              ) : (
                <>
                  <Copy className="h-3 w-3" />
                  <span>Copy</span>
                </>
              )}
            </button>
          </div>
        )}

        {/* User message timestamp */}
        {isUser && (
          <span className="block text-right text-[10px] text-gray-500">
            {formattedTime}
          </span>
        )}
      </div>

      {/* User avatar */}
      {isUser && (
        <div className="flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-blue-500/10">
          <User className="h-4 w-4 text-blue-400" />
        </div>
      )}
    </div>
  );
};

export default ChatMessage;
