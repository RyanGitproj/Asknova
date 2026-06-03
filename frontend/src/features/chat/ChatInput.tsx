import React, { useRef, useEffect, useCallback } from 'react';
import { Send } from 'lucide-react';
import LoadingSpinner from '@/components/LoadingSpinner';

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  disabled?: boolean;
  loading?: boolean;
}

const ChatInput: React.FC<ChatInputProps> = ({
  value,
  onChange,
  onSend,
  disabled = false,
  loading = false,
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const adjustHeight = useCallback(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;

    textarea.style.height = 'auto';
    const lineHeight = parseInt(getComputedStyle(textarea).lineHeight, 10) || 24;
    const maxHeight = lineHeight * 5;
    const scrollHeight = textarea.scrollHeight;

    textarea.style.height = `${Math.min(scrollHeight, maxHeight)}px`;
    textarea.style.overflowY = scrollHeight > maxHeight ? 'auto' : 'hidden';
  }, []);

  useEffect(() => {
    adjustHeight();
  }, [value, adjustHeight]);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!disabled && !loading && value.trim()) {
        onSend();
      }
    }
  };

  const canSend = value.trim().length > 0 && !disabled && !loading;

  return (
    <div className="border-t border-nova-dark-border bg-nova-dark-bg px-4 py-4">
      <div className="mx-auto flex max-w-3xl items-end gap-3">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your data…"
          disabled={disabled}
          rows={1}
          className={`
            flex-1 resize-none rounded-lg border border-nova-dark-border
            bg-nova-dark-card px-4 py-2.5 text-sm text-white
            placeholder-gray-500 transition-all duration-200
            focus:outline-none focus:border-nova-green focus:ring-1 focus:ring-nova-green/50
            disabled:opacity-50 disabled:cursor-not-allowed
            scrollbar-thin
          `}
        />

        <button
          onClick={onSend}
          disabled={!canSend}
          className={`
            flex h-10 w-10 flex-shrink-0 items-center justify-center
            rounded-lg transition-all duration-200
            ${
              canSend
                ? 'bg-nova-green text-black hover:bg-nova-green/90 shadow-lg shadow-nova-green/20'
                : 'bg-nova-dark-border text-gray-600 cursor-not-allowed'
            }
          `}
          aria-label="Send message"
        >
          {loading ? (
            <LoadingSpinner size="sm" className="border-black/30 border-t-black" />
          ) : (
            <Send className="h-4 w-4" />
          )}
        </button>
      </div>
    </div>
  );
};

export default ChatInput;
