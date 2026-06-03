import { create } from 'zustand';
import type { Dataset } from '@/types';

interface AppState {
  activeDataset: Dataset | null;
  llmProvider: string;
  sidebarOpen: boolean;
  groqApiKey: string;
  geminiApiKey: string;
  ollamaBaseUrl: string;

  setActiveDataset: (dataset: Dataset | null) => void;
  setLLMProvider: (provider: string) => void;
  toggleSidebar: () => void;
  setGroqApiKey: (key: string) => void;
  setGeminiApiKey: (key: string) => void;
  setOllamaBaseUrl: (url: string) => void;
}

function loadFromStorage(key: string, fallback: string): string {
  try {
    const stored = localStorage.getItem(key);
    return stored ?? fallback;
  } catch {
    return fallback;
  }
}

export const useAppStore = create<AppState>((set) => ({
  activeDataset: null,
  llmProvider: loadFromStorage('nova_llmProvider', 'groq'),
  sidebarOpen: true,
  groqApiKey: loadFromStorage('nova_groqApiKey', ''),
  geminiApiKey: loadFromStorage('nova_geminiApiKey', ''),
  ollamaBaseUrl: loadFromStorage('nova_ollamaBaseUrl', 'http://localhost:11434'),

  setActiveDataset: (dataset) => set({ activeDataset: dataset }),
  setLLMProvider: (provider) => {
    localStorage.setItem('nova_llmProvider', provider);
    set({ llmProvider: provider });
  },
  toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
  setGroqApiKey: (key) => {
    localStorage.setItem('nova_groqApiKey', key);
    set({ groqApiKey: key });
  },
  setGeminiApiKey: (key) => {
    localStorage.setItem('nova_geminiApiKey', key);
    set({ geminiApiKey: key });
  },
  setOllamaBaseUrl: (url) => {
    localStorage.setItem('nova_ollamaBaseUrl', url);
    set({ ollamaBaseUrl: url });
  },
}));
