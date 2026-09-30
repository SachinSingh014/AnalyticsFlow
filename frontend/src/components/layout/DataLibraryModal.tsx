import React, { useEffect, useState } from 'react';

interface Dataset {
  dataset_id: string;
  filename: string;
  source_type: string;
  updated_at: string;
  rag_reference?: {
    chunk_count: number;
  };
  semantic_metadata?: {
    description?: string;
    row_count?: number;
    columns?: string[];
  };
}

interface DataLibraryModalProps {
  isOpen: boolean;
  onClose: () => void;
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

function getFileIcon(type: string): string {
  return FILE_ICONS[type.toLowerCase()] || 'draft';
}

const DataLibraryModal = ({ isOpen, onClose }: DataLibraryModalProps) => {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (isOpen) {
      fetchDatasets();
    }
  }, [isOpen]);

  const fetchDatasets = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await fetch('http://localhost:8000/api/datasets');
      if (!res.ok) throw new Error('Failed to fetch datasets');
      const data = await res.json();
      setDatasets(data.datasets || []);
    } catch (err: any) {
      setError(err.message || 'An error occurred');
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6 bg-surface-container-lowest/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="w-full max-w-3xl max-h-[85vh] bg-surface-container-low rounded-2xl shadow-2xl border border-outline-variant/50 flex flex-col overflow-hidden animate-in zoom-in-95 duration-200">
        
        {/* Header */}
        <div className="px-6 py-5 border-b border-outline-variant/30 flex items-center justify-between bg-surface-container-lowest shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary-container text-primary flex items-center justify-center shadow-sm">
              <span className="material-symbols-outlined text-[22px]">database</span>
            </div>
            <div>
              <h2 className="text-lg font-headline-sm font-bold text-on-surface">Data Library</h2>
              <p className="text-xs font-label-sm text-on-surface-variant">
                Documents and datasets available to the agents
              </p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-surface-container-high text-on-surface-variant transition-colors"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto custom-scrollbar p-6 bg-surface-container-low">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center h-40 gap-3 text-on-surface-variant">
              <span className="material-symbols-outlined animate-spin text-[32px]">progress_activity</span>
              <span className="text-sm">Loading library...</span>
            </div>
          ) : error ? (
            <div className="flex flex-col items-center justify-center h-40 gap-3 text-error">
              <span className="material-symbols-outlined text-[32px]">error</span>
              <span className="text-sm">{error}</span>
              <button onClick={fetchDatasets} className="text-xs font-semibold underline mt-2">Retry</button>
            </div>
          ) : datasets.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-40 gap-3 text-on-surface-variant/70">
              <span className="material-symbols-outlined text-[48px] opacity-50">folder_open</span>
              <span className="text-sm">No documents have been uploaded yet.</span>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {datasets.map((dataset) => (
                <div key={dataset.dataset_id} className="flex flex-col p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 hover:border-outline transition-colors shadow-xs group">
                  <div className="flex items-start gap-3 mb-3">
                    <span className="material-symbols-outlined text-[28px] text-tertiary opacity-90">
                      {getFileIcon(dataset.source_type)}
                    </span>
                    <div className="flex-1 min-w-0">
                      <h3 className="text-sm font-semibold text-on-surface truncate" title={dataset.filename}>
                        {dataset.filename}
                      </h3>
                      <div className="flex items-center gap-2 mt-0.5">
                        <span className="text-[10px] font-label-sm px-1.5 py-0.5 rounded-md bg-surface-container-high text-on-surface-variant uppercase">
                          {dataset.source_type}
                        </span>
                        <span className="text-[10px] text-on-surface-variant truncate">
                          {new Date(dataset.updated_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  {dataset.semantic_metadata?.description && (
                    <p className="text-xs text-on-surface-variant line-clamp-2 mb-3">
                      {dataset.semantic_metadata.description}
                    </p>
                  )}

                  <div className="mt-auto pt-3 border-t border-outline-variant/30 flex items-center justify-between text-[11px] text-on-surface-variant">
                    <span className="font-mono text-[9px] opacity-70">ID: {dataset.dataset_id.split('_')[1]}</span>
                    <div className="flex items-center gap-3">
                      {dataset.semantic_metadata?.row_count !== undefined && (
                        <span className="flex items-center gap-1" title="Rows">
                          <span className="material-symbols-outlined text-[12px]">format_list_numbered</span>
                          {dataset.semantic_metadata.row_count.toLocaleString()}
                        </span>
                      )}
                      {dataset.rag_reference?.chunk_count !== undefined && (
                        <span className="flex items-center gap-1" title="Vector Chunks">
                          <span className="material-symbols-outlined text-[12px]">data_array</span>
                          {dataset.rag_reference.chunk_count}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default DataLibraryModal;
