import React from 'react';

const TopHeader = () => {
  return (
    <header className="h-16 px-6 bg-surface-bright/95 backdrop-blur-md border-b border-outline-variant/50 flex items-center justify-between shrink-0 z-20">
      {/* Breadcrumb info */}
      <div className="flex items-center gap-3 min-w-0">
        <span className="px-2 py-0.5 rounded text-[10px] font-label-sm bg-primary-container text-primary font-bold">PRO</span>
        <div className="h-4 w-px bg-outline-variant"></div>
        <div className="flex items-center gap-2 truncate">
          <span className="text-on-surface-variant text-sm font-medium">Workspace</span>
          <span className="material-symbols-outlined text-[16px] text-outline-variant">chevron_right</span>
          <span className="text-on-surface text-sm font-bold truncate">Q3 Revenue Analysis</span>
        </div>
      </div>

      {/* Center Tabs */}
      <nav className="hidden md:flex items-center gap-1 bg-surface-container-low p-1 rounded-lg border border-outline-variant/50">
        <button className="px-3 py-1.5 rounded-md bg-surface-container-lowest shadow-sm border border-outline-variant/30 text-on-surface text-xs font-semibold flex items-center gap-1.5">
          <span className="material-symbols-outlined text-[16px] text-primary">chat</span>
          Console
        </button>
        <button className="px-3 py-1.5 rounded-md text-on-surface-variant hover:text-on-surface hover:bg-surface-container text-xs font-medium flex items-center gap-1.5 transition-colors">
          <span className="material-symbols-outlined text-[16px]">account_tree</span>
          Orchestration
        </button>
        <button className="px-3 py-1.5 rounded-md text-on-surface-variant hover:text-on-surface hover:bg-surface-container text-xs font-medium flex items-center gap-1.5 transition-colors">
          <span className="material-symbols-outlined text-[16px]">database</span>
          Data Catalog
        </button>
      </nav>

      {/* Utilities */}
      <div className="flex items-center gap-1.5">
        <button className="w-8 h-8 flex items-center justify-center rounded-lg text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" title="Share">
          <span className="material-symbols-outlined text-[20px]">share</span>
        </button>
        <button className="w-8 h-8 flex items-center justify-center rounded-lg text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors" title="Export">
          <span className="material-symbols-outlined text-[20px]">download</span>
        </button>
        <div className="w-px h-4 bg-outline-variant mx-1"></div>
        <button className="w-8 h-8 flex items-center justify-center rounded-lg text-primary bg-primary-container/50 hover:bg-primary-container transition-colors" title="Toggle Sidebar">
          <span className="material-symbols-outlined text-[20px]">dock_to_right</span>
        </button>
      </div>
    </header>
  );
};

export default TopHeader;
