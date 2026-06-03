import React, { useState, useEffect, useRef, useCallback } from 'react';
import { X, Eye, EyeOff, Save, Loader2, AlertCircle } from 'lucide-react';
import { useAppStore } from '@/store';
import { api } from '@/lib/api';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose }) => {
  const {
    groqApiKey,
    geminiApiKey,
    ollamaBaseUrl,
    llmProvider,
    setGroqApiKey,
    setGeminiApiKey,
    setOllamaBaseUrl,
    setLLMProvider,
  } = useAppStore();

  const [localGroqKey, setLocalGroqKey] = useState(groqApiKey);
  const [localGeminiKey, setLocalGeminiKey] = useState(geminiApiKey);
  const [localOllamaUrl, setLocalOllamaUrl] = useState(ollamaBaseUrl);
  const [localProvider, setLocalProvider] = useState(llmProvider);
  const [showGroq, setShowGroq] = useState(false);
  const [showGemini, setShowGemini] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const overlayRef = useRef<HTMLDivElement>(null);

  // Sync store → local state when modal opens
  useEffect(() => {
    if (isOpen) {
      setLocalGroqKey(groqApiKey);
      setLocalGeminiKey(geminiApiKey);
      setLocalOllamaUrl(ollamaBaseUrl);
      setLocalProvider(llmProvider);
      setSaved(false);
    }
  }, [isOpen, groqApiKey, geminiApiKey, ollamaBaseUrl, llmProvider]);

  // Close on Escape
  useEffect(() => {
    if (!isOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKey);
    return () => document.removeEventListener('keydown', handleKey);
  }, [isOpen, onClose]);

  const handleOverlayClick = useCallback(
    (e: React.MouseEvent) => {
      if (e.target === overlayRef.current) onClose();
    },
    [onClose]
  );

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      // Send updated keys to the backend
      const payload: Record<string, string> = {};
      if (localGroqKey) payload.groq_api_key = localGroqKey;
      if (localGeminiKey) payload.gemini_api_key = localGeminiKey;
      if (localOllamaUrl) payload.ollama_base_url = localOllamaUrl;
      if (localProvider) payload.llm_provider = localProvider;

      await api.llm.updateKeys(payload);

      // Also save to localStorage via store
      setGroqApiKey(localGroqKey);
      setGeminiApiKey(localGeminiKey);
      setOllamaBaseUrl(localOllamaUrl);
      setLLMProvider(localProvider);

      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div
      ref={overlayRef}
      onClick={handleOverlayClick}
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm animate-fade-in"
    >
      <div
        className="relative w-full max-w-lg rounded-xl border border-[#262626] bg-[#141414] p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="mb-6 flex items-center justify-between">
          <h2 className="text-xl font-bold text-white">Settings</h2>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-gray-400 transition-colors hover:bg-[#262626] hover:text-white"
            aria-label="Close settings"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="space-y-5">
          {/* Groq API Key */}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-300">
              Groq API Key
            </label>
            <div className="relative">
              <input
                type={showGroq ? 'text' : 'password'}
                value={localGroqKey}
                onChange={(e) => setLocalGroqKey(e.target.value)}
                placeholder="gsk_..."
                className="w-full rounded-lg border border-[#262626] bg-[#1a1a1a] px-3 py-2 pr-10 text-sm text-white placeholder-gray-600 outline-none transition-colors focus:border-nova-green"
              />
              <button
                type="button"
                onClick={() => setShowGroq(!showGroq)}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-gray-500 hover:text-gray-300"
                aria-label={showGroq ? 'Hide Groq API key' : 'Show Groq API key'}
              >
                {showGroq ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            </div>
          </div>

          {/* Gemini API Key */}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-300">
              Gemini API Key
            </label>
            <div className="relative">
              <input
                type={showGemini ? 'text' : 'password'}
                value={localGeminiKey}
                onChange={(e) => setLocalGeminiKey(e.target.value)}
                placeholder="AIza..."
                className="w-full rounded-lg border border-[#262626] bg-[#1a1a1a] px-3 py-2 pr-10 text-sm text-white placeholder-gray-600 outline-none transition-colors focus:border-nova-green"
              />
              <button
                type="button"
                onClick={() => setShowGemini(!showGemini)}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-gray-500 hover:text-gray-300"
                aria-label={showGemini ? 'Hide Gemini API key' : 'Show Gemini API key'}
              >
                {showGemini ? (
                  <EyeOff className="h-4 w-4" />
                ) : (
                  <Eye className="h-4 w-4" />
                )}
              </button>
            </div>
          </div>

          {/* Ollama Base URL */}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-300">
              Ollama Base URL
            </label>
            <input
              type="text"
              value={localOllamaUrl}
              onChange={(e) => setLocalOllamaUrl(e.target.value)}
              placeholder="http://localhost:11434"
              className="w-full rounded-lg border border-[#262626] bg-[#1a1a1a] px-3 py-2 text-sm text-white placeholder-gray-600 outline-none transition-colors focus:border-nova-green"
            />
          </div>

          {/* Default LLM Provider */}
          <div>
            <label className="mb-1.5 block text-sm font-medium text-gray-300">
              Default LLM Provider
            </label>
            <select
              value={localProvider}
              onChange={(e) => setLocalProvider(e.target.value)}
              className="w-full rounded-lg border border-[#262626] bg-[#1a1a1a] px-3 py-2 text-sm text-white outline-none transition-colors focus:border-nova-green appearance-none"
            >
              <option value="groq">Groq</option>
              <option value="gemini">Gemini</option>
              <option value="ollama">Ollama</option>
            </select>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-6 flex items-center justify-end gap-3">
          {error && (
            <span className="mr-auto flex items-center gap-1 text-sm text-red-400 animate-fade-in">
              <AlertCircle className="h-3.5 w-3.5" />
              {error}
            </span>
          )}
          {saved && (
            <span className="text-sm text-nova-green animate-fade-in">
              Saved!
            </span>
          )}
          <button
            onClick={onClose}
            className="rounded-lg border border-[#262626] bg-transparent px-4 py-2 text-sm font-medium text-gray-300 transition-colors hover:bg-[#262626] hover:text-white"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 rounded-lg bg-nova-green px-4 py-2 text-sm font-semibold text-black transition-colors hover:bg-nova-green/90 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {saving ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Save className="h-4 w-4" />
            )}
            {saving ? 'Saving...' : 'Save'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default SettingsModal;
