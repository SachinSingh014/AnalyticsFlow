import React from 'react';

const ChatComposer = () => {
  return (
    <div className="absolute bottom-5 left-0 right-0 flex justify-center px-4 pointer-events-none z-30">
      <div className="w-full max-w-[840px] pointer-events-auto bg-surface-container-lowest/95 backdrop-blur-xl rounded-2xl shadow-xl border border-outline-variant p-3.5 flex flex-col gap-2.5">
        
        {/* Attached Files Strip */}
        <div className="flex items-center gap-2 overflow-x-auto custom-scrollbar pb-1">
          <div className="flex items-center gap-2 px-2.5 py-1 rounded-lg bg-surface-container-low border border-outline-variant/50 text-xs font-label-sm text-on-surface shrink-0">
            <span className="material-symbols-outlined text-[14px] text-tertiary">table_view</span>
            <span className="font-semibold">sales_data_q3.xlsx</span>
            <span className="text-on-surface-variant/70 text-[11px]">· 2.4 MB</span>
            <button className="text-on-surface-variant hover:text-error ml-1 transition-colors" title="Remove">✕</button>
          </div>
          <div className="flex items-center gap-2 px-2.5 py-1 rounded-lg bg-surface-container-low border border-outline-variant/50 text-xs font-label-sm text-on-surface shrink-0">
            <span className="material-symbols-outlined text-[14px] text-primary">picture_as_pdf</span>
            <span className="font-semibold">q3_regional_targets.pdf</span>
            <span className="text-on-surface-variant/70 text-[11px]">· 840 KB</span>
            <button className="text-on-surface-variant hover:text-error ml-1 transition-colors" title="Remove">✕</button>
          </div>
        </div>

        {/* Textarea input field */}
        <div className="w-full">
          <textarea 
            className="w-full bg-transparent resize-none outline-none text-xs sm:text-sm text-on-surface placeholder:text-on-surface-variant/60 py-1 max-h-28" 
            placeholder="Ask AnalyticsFlow to analyze your data or inspect deeper correlations..." 
            rows={2}
          ></textarea>
        </div>

        {/* Composer Footer Controls */}
        <div className="flex items-center justify-between pt-1 border-t border-surface-container">
          <div className="flex items-center gap-1.5">
            <button className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors" title="Attach file">
              <span className="material-symbols-outlined text-[19px]">attach_file</span>
            </button>
            <button className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors" title="Voice dictation">
              <span className="material-symbols-outlined text-[19px]">mic</span>
            </button>
            <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-surface-container text-xs font-label-sm text-on-surface font-semibold cursor-pointer hover:bg-surface-container-high transition-colors">
              <span className="w-2 h-2 rounded-full bg-primary"></span>
              <span>AnalyticsFlow Engine v2.4 (Multi-Agent)</span>
              <span className="material-symbols-outlined text-[14px] text-on-surface-variant">expand_more</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden md:inline text-[11px] font-label-sm text-on-surface-variant">↵ to send, Shift+↵ for newline</span>
            <button className="flex items-center justify-center w-8 h-8 rounded-lg bg-primary hover:bg-primary-dark text-white shadow-sm transition-all" title="Execute Query">
              <span className="material-symbols-outlined text-[18px]">arrow_upward</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatComposer;
