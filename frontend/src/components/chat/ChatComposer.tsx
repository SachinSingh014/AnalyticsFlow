import React, { useState } from 'react';

interface ChatComposerProps {
  onSubmit: (message: string) => void;
  isLoading: boolean;
}

const ChatComposer = ({ onSubmit, isLoading }: ChatComposerProps) => {
  const [message, setMessage] = useState('');

  const handleSend = () => {
    if (message.trim() && !isLoading) {
      onSubmit(message.trim());
      setMessage('');
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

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
        </div>

        {/* Textarea input field */}
        <div className="w-full">
          <textarea 
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isLoading}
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
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden md:inline text-[11px] font-label-sm text-on-surface-variant">↵ to send, Shift+↵ for newline</span>
            <button 
              onClick={handleSend}
              disabled={isLoading || !message.trim()}
              className={`flex items-center justify-center w-8 h-8 rounded-lg shadow-sm transition-all ${isLoading || !message.trim() ? 'bg-surface-container text-on-surface-variant cursor-not-allowed' : 'bg-primary hover:bg-primary-dark text-white'}`}
              title="Execute Query"
            >
              <span className="material-symbols-outlined text-[18px]">arrow_upward</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatComposer;

