import React, { useState, useRef } from 'react';

interface AttachedFile {
  file: File;
  status: 'uploading' | 'success' | 'error' | 'duplicate';
  message?: string;
  dataset_id?: string;
  chunks?: number;
}

interface ChatComposerProps {
  onSubmit: (message: string) => void;
  isLoading: boolean;
  userId?: string;
}

const FILE_ICONS: Record<string, string> = {
  xlsx: 'table_view',
  xls: 'table_view',
  csv: 'table_chart',
  pdf: 'picture_as_pdf',
  txt: 'text_snippet',
  doc: 'description',
  docx: 'description',
};

function getFileIcon(filename: string): string {
  const ext = filename.split('.').pop()?.toLowerCase() || '';
  return FILE_ICONS[ext] || 'attach_file';
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

const ChatComposer = ({ onSubmit, isLoading, userId = 'default_user' }: ChatComposerProps) => {
  const [message, setMessage] = useState('');
  const [attachedFiles, setAttachedFiles] = useState<AttachedFile[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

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

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    if (!files.length) return;

    // Reset input so same file can be re-selected if needed
    e.target.value = '';

    for (const file of files) {
      const entry: AttachedFile = { file, status: 'uploading' };
      setAttachedFiles(prev => [...prev, entry]);

      try {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('user_id', userId);

        const res = await fetch('http://localhost:8000/api/upload', {
          method: 'POST',
          body: formData,
        });

        const data = await res.json();

        if (!res.ok) {
          setAttachedFiles(prev =>
            prev.map(f =>
              f.file === file
                ? { ...f, status: 'error', message: data.detail || 'Upload failed' }
                : f
            )
          );
        } else if (data.status === 'already_exists') {
          setAttachedFiles(prev =>
            prev.map(f =>
              f.file === file
                ? { ...f, status: 'duplicate', message: 'Already ingested', dataset_id: data.dataset_id }
                : f
            )
          );
        } else {
          setAttachedFiles(prev =>
            prev.map(f =>
              f.file === file
                ? {
                    ...f,
                    status: 'success',
                    message: `${data.chunks_indexed} chunks indexed`,
                    dataset_id: data.dataset_id,
                    chunks: data.chunks_indexed,
                  }
                : f
            )
          );
        }
      } catch (err) {
        setAttachedFiles(prev =>
          prev.map(f =>
            f.file === file
              ? { ...f, status: 'error', message: 'Network error' }
              : f
          )
        );
      }
    }
  };

  const removeFile = (file: File) => {
    setAttachedFiles(prev => prev.filter(f => f.file !== file));
  };

  const statusColor: Record<AttachedFile['status'], string> = {
    uploading: 'text-on-surface-variant',
    success: 'text-tertiary',
    error: 'text-error',
    duplicate: 'text-primary',
  };

  const statusIcon: Record<AttachedFile['status'], string> = {
    uploading: 'progress_activity',
    success: 'check_circle',
    error: 'error',
    duplicate: 'info',
  };

  return (
    <div className="absolute bottom-5 left-0 right-0 flex justify-center px-4 pointer-events-none z-30">
      <div className="w-full max-w-[840px] pointer-events-auto bg-surface-container-lowest/95 backdrop-blur-xl rounded-2xl shadow-xl border border-outline-variant p-3.5 flex flex-col gap-2.5">

        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.xlsx,.xls,.csv,.txt,.doc,.docx"
          className="hidden"
          onChange={handleFileChange}
        />

        {/* Attached Files Strip */}
        {attachedFiles.length > 0 && (
          <div className="flex items-center gap-2 overflow-x-auto custom-scrollbar pb-1">
            {attachedFiles.map((af, idx) => (
              <div
                key={idx}
                className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-surface-container-low border border-outline-variant/50 text-xs font-label-sm text-on-surface shrink-0 min-w-0 max-w-[220px] group"
                title={af.message}
              >
                {/* File type icon */}
                <span className="material-symbols-outlined text-[14px] text-tertiary flex-shrink-0">
                  {getFileIcon(af.file.name)}
                </span>

                {/* Filename */}
                <span className="font-semibold truncate max-w-[90px]">{af.file.name}</span>

                {/* Size */}
                <span className="text-on-surface-variant/70 text-[11px] flex-shrink-0">
                  · {formatSize(af.file.size)}
                </span>

                {/* Status indicator */}
                <span
                  className={`material-symbols-outlined text-[13px] flex-shrink-0 ${statusColor[af.status]} ${af.status === 'uploading' ? 'animate-spin' : ''}`}
                >
                  {statusIcon[af.status]}
                </span>

                {/* Status badge */}
                {af.status !== 'uploading' && (
                  <span className={`text-[10px] flex-shrink-0 ${statusColor[af.status]}`}>
                    {af.status === 'success' && af.chunks !== undefined
                      ? `${af.chunks} chunks`
                      : af.status === 'duplicate'
                      ? 'cached'
                      : af.status}
                  </span>
                )}

                {/* Remove button */}
                <button
                  onClick={() => removeFile(af.file)}
                  className="text-on-surface-variant hover:text-error ml-0.5 transition-colors flex-shrink-0 opacity-0 group-hover:opacity-100"
                  title="Remove"
                >
                  <span className="material-symbols-outlined text-[13px]">close</span>
                </button>
              </div>
            ))}
          </div>
        )}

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
            <button
              onClick={() => fileInputRef.current?.click()}
              className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-colors relative"
              title="Attach file (.pdf, .xlsx, .csv, .txt, .docx)"
            >
              <span className="material-symbols-outlined text-[19px]">attach_file</span>
              {attachedFiles.some(f => f.status === 'uploading') && (
                <span className="absolute -top-0.5 -right-0.5 w-2 h-2 bg-primary rounded-full animate-pulse" />
              )}
            </button>
          </div>
          <div className="flex items-center gap-3">
            <span className="hidden md:inline text-[11px] font-label-sm text-on-surface-variant">
              ↵ to send, Shift+↵ for newline
            </span>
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
