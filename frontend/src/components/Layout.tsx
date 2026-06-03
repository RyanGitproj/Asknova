import React from 'react';
import { PanelLeftClose, PanelLeft } from 'lucide-react';
import Navbar from '@/components/Navbar';
import { useAppStore } from '@/store';

interface LayoutProps {
  children: React.ReactNode;
  sidebar?: React.ReactNode;
  className?: string;
}

const Layout: React.FC<LayoutProps> = ({
  children,
  sidebar,
  className = '',
}) => {
  const { sidebarOpen, toggleSidebar } = useAppStore();

  return (
    <div className="flex h-screen flex-col bg-nova-dark-bg">
      <Navbar />

      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar */}
        {sidebar && (
          <>
            {/* Sidebar container */}
            <aside
              className={`
                flex-shrink-0 border-r border-nova-dark-border bg-nova-dark-card
                transition-all duration-300 ease-in-out
                ${sidebarOpen ? 'w-72' : 'w-0'}
                overflow-hidden
              `}
            >
              <div className="flex h-full w-72 flex-col">
                {/* Sidebar header */}
                <div className="flex items-center justify-between border-b border-nova-dark-border px-4 py-3">
                  <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-500">
                    History
                  </h2>
                  <button
                    onClick={toggleSidebar}
                    className="rounded-md p-1 text-gray-400 transition-colors hover:bg-nova-dark-border hover:text-white"
                    aria-label="Close sidebar"
                  >
                    <PanelLeftClose className="h-4 w-4" />
                  </button>
                </div>

                {/* Sidebar content */}
                <div className="flex-1 overflow-y-auto p-3">
                  {sidebar}
                </div>
              </div>
            </aside>

            {/* Toggle button when sidebar is collapsed */}
            {!sidebarOpen && (
              <button
                onClick={toggleSidebar}
                className="absolute left-0 top-16 z-20 rounded-r-lg border border-l-0 border-nova-dark-border bg-nova-dark-card p-2 text-gray-400 transition-colors hover:bg-nova-dark-border hover:text-white animate-fade-in"
                aria-label="Open sidebar"
              >
                <PanelLeft className="h-4 w-4" />
              </button>
            )}
          </>
        )}

        {/* Main content */}
        <main
          className={`
            flex-1 overflow-y-auto
            ${className}
          `}
        >
          <div className="mx-auto w-full max-w-5xl px-4 py-6 sm:px-6 lg:px-8">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};

export default Layout;
