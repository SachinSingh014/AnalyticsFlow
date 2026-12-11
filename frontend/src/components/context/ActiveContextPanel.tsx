import React from 'react';
import clsx from 'clsx';

interface ActiveContextPanelProps {
  isOpen: boolean;
  onClose: () => void;
  whiteboard?: any;
  datasetNameMap?: Record<string, string>;
}

const ActiveContextPanel: React.FC<ActiveContextPanelProps> = ({ isOpen, onClose, whiteboard, datasetNameMap }) => {
  return (
    <aside className={clsx(
      "h-full bg-surface-container-low border-l border-outline-variant/60 flex flex-col shrink-0 overflow-y-auto custom-scrollbar transition-all duration-300",
      isOpen ? "w-[320px]" : "w-0 border-l-0 opacity-0 overflow-hidden"
    )}>
      {/* Header */}
      <div className="p-4 border-b border-outline-variant/50 flex items-center justify-between shrink-0 bg-surface-container-low sticky top-0 z-10 w-[320px]">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary text-[19px]">hub</span>
          <span className="font-headline-sm text-sm font-bold text-on-surface">Active Context</span>
        </div>
        <button onClick={onClose} className="p-1 rounded-md text-on-surface-variant hover:bg-surface-container hover:text-on-surface transition-colors">
          <span className="material-symbols-outlined text-[18px]">close</span>
        </button>
      </div>

      <div className="p-4 space-y-5 w-[320px]">
        {/* Section 1: Goal */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Current Goal</div>
          <div className="p-3 rounded-lg bg-surface-container-lowest border border-outline-variant/50 text-xs font-medium text-on-surface leading-relaxed">
            {whiteboard?.current_goal || "No goal established yet."}
          </div>
          <div className="pt-1.5 space-y-1.5 font-label-sm text-xs">
            <div className="flex items-center justify-between text-on-surface-variant">
              <span>Status:</span>
              <span className="text-tertiary font-semibold flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-tertiary"></span> {whiteboard?.current_goal ? "In Progress" : "Waiting"}
              </span>
            </div>
          </div>
        </div>
        <div className="h-px bg-outline-variant/40"></div>

        {/* Section: Active Documents */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Active Documents</div>
          <div className="space-y-2">
            {whiteboard?.active_datasets && whiteboard.active_datasets.length > 0 ? (
              whiteboard.active_datasets.map((datasetId: string) => {
                const filename =
                  whiteboard.dataset_id_to_filename?.[datasetId] ||
                  whiteboard.active_dataset_metadata?.[datasetId]?.filename ||
                  datasetNameMap?.[datasetId] ||
                  datasetId;
                return (
                  <div key={datasetId} className="flex items-center gap-2.5 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs text-on-surface shadow-sm">
                    <span className="material-symbols-outlined text-[16px] text-tertiary">table_chart</span>
                    <span className="font-semibold truncate" title={filename}>{filename}</span>
                  </div>
                );
              })
            ) : (
              <div className="text-on-surface-variant text-xs italic">No documents loaded.</div>
            )}
          </div>
        </div>
        <div className="h-px bg-outline-variant/40"></div>

        {/* Section 2: Established Facts */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Established Facts</div>
          <div className="space-y-2">
            {whiteboard?.established_facts && whiteboard.established_facts.length > 0 ? (
              whiteboard.established_facts.map((fact: string, idx: number) => (
                <div key={idx} className="p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs text-on-surface whitespace-pre-wrap leading-relaxed">
                  {fact}
                </div>
              ))
            ) : (
              <div className="text-on-surface-variant text-xs italic">No facts gathered yet.</div>
            )}
          </div>
        </div>
        <div className="h-px bg-outline-variant/40"></div>

        {/* Section 3: Active Scope */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Active Scope</div>
          <ul className="space-y-1.5 text-xs text-on-surface">
            <li className="flex justify-between items-center">
               <span className="text-on-surface-variant">Datasets Loaded:</span>
               <span className="font-semibold">{whiteboard?.active_datasets?.length || 0}</span>
            </li>
            <li className="flex justify-between items-center">
               <span className="text-on-surface-variant">Relevant Columns:</span>
               <span className="font-semibold">{whiteboard?.relevant_columns?.length || 0}</span>
            </li>
          </ul>
        </div>
        
      </div>
    </aside>
  );
};

export default ActiveContextPanel;
