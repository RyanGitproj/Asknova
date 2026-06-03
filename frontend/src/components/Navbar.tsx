import React, { useState, useEffect, useRef } from 'react';
import { Settings, ChevronDown, Zap } from 'lucide-react';
import { api } from '@/lib/api';
import { useAppStore } from '@/store';
import SettingsModal from '@/components/SettingsModal';
import type { LLMProvider } from '@/types';

interface NavbarProps {
  className?: string;
}

const Navbar: React.FC<NavbarProps> = ({ className = '' }) => {
  const { llmProvider, setLLMProvider } = useAppStore();
  const [providers, setProviders] = useState<LLMProvider[]>([]);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const fetchProviders = async () => {
      setLoading(true);
      try {
        const result = await api.llm.getProviders();
        setProviders(result);
        // Set first available provider as default if current one is not available
        if (result.length > 0) {
          const currentAvailable = result.find(
            (p) => p.name === llmProvider && p.available
          );
          if (!currentAvailable) {
            const firstAvailable = result.find((p) => p.available);
            if (firstAvailable) {
              setLLMProvider(firstAvailable.name);
            }
          }
        }
      } catch {
        // Silently fail — providers list is non-critical
      } finally {
        setLoading(false);
      }
    };

    fetchProviders();
  }, [llmProvider, setLLMProvider]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(event.target as Node)
      ) {
        setDropdownOpen(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const activeProvider = providers.find((p) => p.name === llmProvider);

  return (
    <nav
      className={`
        sticky top-0 z-50 flex h-14 items-center justify-between
        border-b border-nova-dark-border bg-nova-dark-bg/80 px-4
        backdrop-blur-md
        ${className}
      `}
    >
      {/* Logo */}
      <div className="flex items-center gap-2">
        <Zap className="h-6 w-6 text-nova-green" />
        <span className="text-lg font-bold tracking-tight">
          <span className="text-white">Ask</span>
          <span className="text-nova-green">Nova</span>
        </span>
      </div>

      {/* Right side controls */}
      <div className="flex items-center gap-3">
        {/* LLM Provider dropdown */}
        <div className="relative" ref={dropdownRef}>
          <button
            onClick={() => setDropdownOpen(!dropdownOpen)}
            className="flex items-center gap-2 rounded-lg border border-nova-dark-border bg-nova-dark-card px-3 py-1.5 text-xs font-medium text-gray-300 transition-colors hover:border-gray-500 hover:text-white"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                activeProvider?.available ? 'bg-nova-green' : 'bg-red-500'
              }`}
            />
            <span>{activeProvider?.model || llmProvider}</span>
            <ChevronDown
              className={`h-3.5 w-3.5 transition-transform duration-200 ${
                dropdownOpen ? 'rotate-180' : ''
              }`}
            />
          </button>

          {dropdownOpen && (
            <div className="absolute right-0 mt-2 w-64 rounded-lg border border-nova-dark-border bg-nova-dark-card py-1 shadow-xl animate-fade-in">
              <div className="border-b border-nova-dark-border px-3 py-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-gray-500">
                  LLM Providers
                </span>
              </div>
              {loading ? (
                <div className="px-3 py-4 text-center text-xs text-gray-500">
                  Loading…
                </div>
              ) : providers.length === 0 ? (
                <div className="px-3 py-4 text-center text-xs text-gray-500">
                  No providers available
                </div>
              ) : (
                providers.map((provider) => (
                  <button
                    key={provider.name}
                    onClick={() => {
                      if (provider.available) {
                        setLLMProvider(provider.name);
                        setDropdownOpen(false);
                      }
                    }}
                    disabled={!provider.available}
                    className={`
                      flex w-full items-center gap-3 px-3 py-2.5 text-left text-xs transition-colors
                      ${
                        provider.name === llmProvider
                          ? 'bg-nova-green/10 text-nova-green'
                          : provider.available
                          ? 'text-gray-300 hover:bg-nova-dark-border hover:text-white'
                          : 'text-gray-600 cursor-not-allowed'
                      }
                    `}
                  >
                    <span
                      className={`h-2 w-2 flex-shrink-0 rounded-full ${
                        provider.available ? 'bg-nova-green' : 'bg-red-500'
                      }`}
                    />
                    <div className="flex-1">
                      <div className="font-medium">{provider.name}</div>
                      <div className="text-gray-500">{provider.model}</div>
                    </div>
                    {!provider.available && (
                      <span className="text-red-400">Offline</span>
                    )}
                  </button>
                ))
              )}
            </div>
          )}
        </div>

        {/* Settings button */}
        <button
          onClick={() => setSettingsOpen(true)}
          className="rounded-lg p-2 text-gray-400 transition-colors hover:bg-nova-dark-card hover:text-white"
          aria-label="Settings"
        >
          <Settings className="h-4 w-4" />
        </button>
      </div>

      {/* Settings Modal */}
      <SettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
      />
    </nav>
  );
};

export default Navbar;
