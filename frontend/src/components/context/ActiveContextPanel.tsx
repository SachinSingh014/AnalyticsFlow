import React from 'react';
import clsx from 'clsx';

interface ActiveContextPanelProps {
  isOpen: boolean;
  onClose: () => void;
}

const ActiveContextPanel: React.FC<ActiveContextPanelProps> = ({ isOpen, onClose }) => {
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
            Compare Q3 sales by representative & regional variance against baseline models.
          </div>
          <div className="pt-1.5 space-y-1.5 font-label-sm text-xs">
            <div className="flex items-center justify-between text-on-surface-variant">
              <span>Active Filter:</span>
              <span className="font-mono text-on-surface font-semibold">Quarter == 'Q3'</span>
            </div>
            <div className="flex items-center justify-between text-on-surface-variant">
              <span>Fiscal Year:</span>
              <span className="font-mono text-on-surface font-semibold">2024</span>
            </div>
            <div className="flex items-center justify-between text-on-surface-variant">
              <span>Status:</span>
              <span className="text-tertiary font-semibold flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-tertiary"></span> Complete (3.42s)
              </span>
            </div>
          </div>
        </div>
        <div className="h-px bg-outline-variant/40"></div>

        {/* Section 2: Agent Telemetry */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Agent Telemetry</div>
          <div className="space-y-2">
            <div className="p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
              <div className="font-bold text-on-surface">Data Strategist</div>
              <div className="text-on-surface-variant text-[11px] mt-0.5">Schema mapped: 12 columns, 8,420 rows</div>
            </div>
            <div className="p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
              <div className="font-bold text-on-surface">Code Executor</div>
              <div className="text-on-surface-variant text-[11px] mt-0.5">DuckDB Python kernel: exit 0</div>
            </div>
            <div className="p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
              <div className="font-bold text-on-surface">Validation Agent</div>
              <div className="text-on-surface-variant text-[11px] mt-0.5">P-value &lt; 0.01; 0 anomalies detected</div>
            </div>
          </div>
        </div>
        <div className="h-px bg-outline-variant/40"></div>

        {/* Section 3: Generated Artifacts Index */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Session Artifacts (3)</div>
          <ul className="space-y-1.5 text-xs text-on-surface">
            <li className="flex items-center gap-2 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40">
              <span className="material-symbols-outlined text-[16px] text-primary">analytics</span>
              <span className="truncate font-medium">Interactive Regional Chart</span>
            </li>
            <li className="flex items-center gap-2 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40">
              <span className="material-symbols-outlined text-[16px] text-primary">description</span>
              <span className="truncate font-medium">Executive Brief (.docx)</span>
            </li>
            <li className="flex items-center gap-2 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40">
              <span className="material-symbols-outlined text-[16px] text-primary">table_chart</span>
              <span className="truncate font-medium">Cleaned SQL Output (.csv)</span>
            </li>
          </ul>
        </div>
        <div className="h-px bg-outline-variant/40"></div>

        {/* Section 4: Suggested Next Actions */}
        <div className="space-y-2">
          <div className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-bold">Suggested Next Steps</div>
          <div className="flex flex-col gap-1.5">
            <button className="w-full text-left p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/50 hover:border-primary text-xs text-on-surface transition-colors font-medium flex items-center justify-between group">
              <span>Forecast Q4 revenue trends</span>
              <span className="material-symbols-outlined text-[15px] text-primary group-hover:translate-x-0.5 transition-transform">arrow_forward</span>
            </button>
            <button className="w-full text-left p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/50 hover:border-primary text-xs text-on-surface transition-colors font-medium flex items-center justify-between group">
              <span>Deep dive into APAC underperformance</span>
              <span className="material-symbols-outlined text-[15px] text-primary group-hover:translate-x-0.5 transition-transform">arrow_forward</span>
            </button>
            <button className="w-full text-left p-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant/50 hover:border-primary text-xs text-on-surface transition-colors font-medium flex items-center justify-between group">
              <span>Export slide deck summary (.pptx)</span>
              <span className="material-symbols-outlined text-[15px] text-primary group-hover:translate-x-0.5 transition-transform">arrow_forward</span>
            </button>
          </div>
        </div>

      </div>
    </aside>
  );
};

export default ActiveContextPanel;
