import React, { useState } from 'react';
import ActiveContextPanel from '../components/context/ActiveContextPanel';
import ChatComposer from '../components/chat/ChatComposer';

const Workspace = () => {
  const [isContextOpen, setIsContextOpen] = useState(true);

  return (
    <>
      {/* WORKSPACE SECONDARY BANNER / STATUS STRIP */}
      <div className="px-6 py-2.5 bg-surface-container-low/70 border-b border-outline-variant/40 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <h1 className="font-headline-sm text-sm sm:text-base font-bold text-on-surface">Q3 Regional Revenue Analysis</h1>
          <span className="font-label-sm text-[10px] px-2 py-0.5 rounded bg-surface-container-high text-on-surface-variant font-mono font-medium">SESSION #8492</span>
          
          <div className="hidden md:flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-surface-container-lowest border border-outline-variant/50 text-[11px] font-label-sm text-on-surface-variant">
            <span className="material-symbols-outlined text-[14px] text-tertiary">table_chart</span>
            <span className="font-semibold text-on-surface">sales_data_q3.xlsx</span>
            <span className="text-on-surface-variant/70">· 2.4 MB</span>
          </div>
        </div>
        
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-tertiary-fixed text-on-tertiary-fixed text-xs font-label-sm font-semibold">
            <span className="w-1.5 h-1.5 rounded-full bg-tertiary animate-ping"></span>
            <span>DuckDB Kernel Ready</span>
          </div>
          <button 
            onClick={() => setIsContextOpen(!isContextOpen)}
            className="flex items-center gap-1.5 px-3 py-1 rounded-md bg-surface-container-lowest border border-outline-variant hover:border-primary text-xs font-semibold text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-[15px] text-primary">view_sidebar</span>
            <span>Analytical Context</span>
          </button>
        </div>
      </div>

      {/* MAIN SCROLLABLE CONTENT BODY WITH RIGHT DRAWER */}
      <div className="flex-1 flex overflow-hidden relative h-[calc(100vh-105px)]">
        
        {/* SCROLLABLE CHAT & SYNTHESIS FEED */}
        <div className="flex-1 overflow-y-auto custom-scrollbar px-4 sm:px-8 py-6 space-y-6 pb-36">
          <div className="max-w-[880px] mx-auto space-y-6">
            
            {/* USER QUERY BUBBLE */}
            <div className="flex justify-end w-full">
              <div className="max-w-[90%] sm:max-w-[78%] rounded-2xl p-4 bg-surface-container-lowest border border-outline-variant/60 shadow-xs flex flex-col gap-2.5">
                <div className="flex items-center justify-between text-xs pb-1 border-b border-surface-container">
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-primary"></span>
                    <span className="font-semibold text-primary">Dr. Elena Vance</span>
                  </div>
                  <span className="font-label-sm text-[11px] text-on-surface-variant">10:42 AM</span>
                </div>
                <p className="text-xs sm:text-sm text-on-surface leading-relaxed">
                  Compare Q3 sales performance by region against our initial projections and break down revenue contributions by sales representative. Provide visual charts and exportable summary artifacts.
                </p>
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-surface-container-low border border-outline-variant/40 text-[11px] font-label-sm text-on-surface font-medium">
                    <span className="material-symbols-outlined text-[14px] text-primary">attach_file</span> sales_data_q3.xlsx
                  </span>
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-surface-container-low border border-outline-variant/40 text-[11px] font-label-sm text-on-surface font-medium">
                    <span className="material-symbols-outlined text-[14px] text-primary">picture_as_pdf</span> q3_regional_targets.pdf
                  </span>
                </div>
              </div>
            </div>

            {/* AGENT WORKFLOW & REASONING TRACE */}
            <div className="w-full rounded-xl bg-surface-container-low border border-outline-variant/50 p-4 shadow-xs">
              <div className="flex items-center justify-between pb-3 border-b border-outline-variant/30">
                <div className="flex items-center gap-2.5">
                  <div className="relative flex h-2.5 w-2.5">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-primary"></span>
                  </div>
                  <span className="font-headline-sm text-xs font-bold text-on-surface tracking-wide uppercase">AnalyticsFlow Multi-Agent Pipeline</span>
                </div>
                <span className="font-label-sm text-[11px] text-on-surface-variant font-mono">Elapsed: 3.42s · 4 Nodes Synced</span>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 pt-3">
                <div className="flex items-start gap-2.5 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
                  <span className="material-symbols-outlined text-[16px] text-tertiary mt-0.5 shrink-0">check_circle</span>
                  <div className="min-w-0">
                    <span className="font-semibold text-on-surface">Interaction Agent:</span>
                    <p className="text-on-surface-variant text-[11px] leading-snug">Parsed query variance & generated prompt vectors</p>
                  </div>
                </div>
                
                <div className="flex items-start gap-2.5 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
                  <span className="material-symbols-outlined text-[16px] text-tertiary mt-0.5 shrink-0">check_circle</span>
                  <div className="min-w-0">
                    <span className="font-semibold text-on-surface">Data Strategist:</span>
                    <p className="text-on-surface-variant text-[11px] leading-snug">Normalized schema (12 cols, 8,420 rows indexed)</p>
                  </div>
                </div>
                
                <div className="flex items-start gap-2.5 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
                  <span className="material-symbols-outlined text-[16px] text-primary mt-0.5 shrink-0">cached</span>
                  <div className="min-w-0">
                    <span className="font-semibold text-primary">Code Executor:</span>
                    <p className="text-on-surface-variant text-[11px] leading-snug">Aggregated DuckDB variance by <code className="bg-surface-container px-1 rounded text-primary">region, rep_id</code></p>
                  </div>
                </div>
                
                <div className="flex items-start gap-2.5 p-2 rounded-lg bg-surface-container-lowest border border-outline-variant/40 text-xs">
                  <span className="material-symbols-outlined text-[16px] text-tertiary mt-0.5 shrink-0">check_circle</span>
                  <div className="min-w-0">
                    <span className="font-semibold text-on-surface">Validation Agent:</span>
                    <p className="text-on-surface-variant text-[11px] leading-snug">Confidence check &gt; 99% (0 anomalies detected)</p>
                  </div>
                </div>
              </div>
            </div>

            {/* ASSISTANT COMPREHENSIVE RESPONSE */}
            <div className="w-full space-y-5">
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-[11px] font-label-sm text-primary uppercase tracking-wider font-semibold">
                  <span className="w-1.5 h-1.5 rounded-full bg-primary"></span>
                  <span>Synthesized Brief · Q3 Execution</span>
                </div>
                <h2 className="font-headline-lg text-xl sm:text-2xl text-on-surface font-bold tracking-tight">
                  Q3 Revenue Analysis & Regional Performance
                </h2>
                <p className="text-xs sm:text-sm text-on-surface leading-relaxed">
                  Consolidated evaluation of enterprise revenue streams against target benchmarks for the third quarter. The organization attained <span className="font-semibold text-primary">$2.45M total closed volume</span>, surpassing organizational baseline expectations by <span className="text-tertiary font-semibold">+14.2%</span>, with significant divergence across territory clusters.
                </p>
              </div>

              {/* Bento Metric Highlight Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
                <div className="bg-surface-container-lowest p-4 rounded-xl border border-outline-variant/50 shadow-xs flex flex-col justify-between">
                  <span className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-semibold">Total Closed Rev</span>
                  <div className="my-2">
                    <span className="font-headline-md text-2xl font-bold text-on-surface tracking-tight">$2,450,000</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-tertiary font-label-sm text-xs font-semibold">
                    <span className="material-symbols-outlined text-[15px]">trending_up</span>
                    <span>+14.2% vs Q3 target</span>
                  </div>
                </div>
                
                <div className="bg-surface-container-lowest p-4 rounded-xl border border-outline-variant/50 shadow-xs flex flex-col justify-between">
                  <span className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-semibold">Dominant Territory</span>
                  <div className="my-2">
                    <span className="font-headline-md text-2xl font-bold text-on-surface tracking-tight">North America</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-primary font-label-sm text-xs font-semibold">
                    <span className="material-symbols-outlined text-[15px]">military_tech</span>
                    <span>$1.50M closed (61.2%)</span>
                  </div>
                </div>
                
                <div className="bg-surface-container-lowest p-4 rounded-xl border border-outline-variant/50 shadow-xs flex flex-col justify-between">
                  <span className="text-[11px] font-label-sm text-on-surface-variant uppercase tracking-wider font-semibold">Primary Growth Vector</span>
                  <div className="my-2">
                    <span className="font-headline-md text-2xl font-bold text-on-surface tracking-tight">Enterprise Tier</span>
                  </div>
                  <div className="flex items-center gap-1.5 text-on-surface-variant font-label-sm text-xs font-medium">
                    <span className="material-symbols-outlined text-[15px] text-tertiary">domain</span>
                    <span>ACV surge of +28% QoQ</span>
                  </div>
                </div>
              </div>

              {/* Visual Analytics Card (Interactive Bar Chart placeholder) */}
              <div className="w-full bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/50 shadow-xs space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2 border-b border-surface-container">
                  <div>
                    <h3 className="font-headline-sm text-base font-bold text-on-surface">Regional Revenue vs Target (Q3 2024)</h3>
                  </div>
                </div>
                <div className="w-full h-60 bg-surface flex items-center justify-center text-on-surface-variant text-sm border border-outline-variant/30 rounded-lg">
                  [Interactive Chart Placeholder]
                </div>
              </div>

              {/* Structured Data Table Card */}
              <div className="w-full bg-surface-container-lowest rounded-xl p-5 border border-outline-variant/50 shadow-xs space-y-3">
                <div className="flex items-center justify-between pb-2 border-b border-surface-container">
                  <span className="font-headline-sm text-sm sm:text-base font-bold text-on-surface">Sales Representative Matrix</span>
                </div>
                <div className="overflow-x-auto w-full">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="bg-surface-container-low text-[11px] font-label-md text-on-surface-variant uppercase tracking-wider border-y border-outline-variant/40">
                        <th className="py-2.5 px-3 font-semibold">Sales Rep</th>
                        <th className="py-2.5 px-3 font-semibold text-right">Actual Closed</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant/30">
                      <tr className="hover:bg-surface-container-low/60 transition-colors">
                        <td className="py-2.5 px-3 font-medium text-on-surface">Sarah Jenkins</td>
                        <td className="py-2.5 px-3 text-right font-mono font-bold text-on-surface">$615,000</td>
                      </tr>
                      <tr className="hover:bg-surface-container-low/60 transition-colors">
                        <td className="py-2.5 px-3 font-medium text-on-surface">Marcus Lindqvist</td>
                        <td className="py-2.5 px-3 text-right font-mono font-bold text-on-surface">$485,000</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
              
            </div>
          </div>
        </div>

        {/* RIGHT SIDE ANALYTICAL CONTEXT INSPECTOR */}
        <ActiveContextPanel isOpen={isContextOpen} onClose={() => setIsContextOpen(false)} />
        
        {/* MODERN CHAT INPUT COMPOSER */}
        <ChatComposer />
      </div>
    </>
  );
};

export default Workspace;
