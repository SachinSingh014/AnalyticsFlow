import React, { useState, useEffect } from 'react';

const Settings = () => {
  const [config, setConfig] = useState<any>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState("");

  useEffect(() => {
    fetch('http://localhost:8000/api/config')
      .then(res => res.json())
      .then(data => setConfig(data))
      .catch(err => console.error("Failed to fetch config:", err));
  }, []);

  const handleSave = async () => {
    setIsSaving(true);
    setSaveStatus("");
    try {
      const res = await fetch('http://localhost:8000/api/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      if (res.ok) {
        setSaveStatus("Saved!");
        setTimeout(() => setSaveStatus(""), 3000);
      } else {
        setSaveStatus("Error saving");
      }
    } catch (err) {
      console.error(err);
      setSaveStatus("Error saving");
    } finally {
      setIsSaving(false);
    }
  };

  const updateLlm = (key: string, value: any) => {
    setConfig((prev: any) => ({
      ...prev,
      llm: { ...prev.llm, [key]: value }
    }));
  };

  const updateAgent = (key: string, value: boolean) => {
    setConfig((prev: any) => ({
      ...prev,
      agents: { ...prev.agents, [key]: value }
    }));
  };

  if (!config) return <div className="p-8 text-on-surface">Loading settings...</div>;

  return (
    <div className="flex-1 flex flex-col lg:flex-row h-[calc(100vh-64px)] overflow-hidden">
      
      {/* SETTINGS SUB-NAV */}
      <aside className="w-full lg:w-[280px] shrink-0 bg-surface-container-low border-r border-outline-variant/60 p-4 lg:p-5 flex flex-col overflow-y-auto">
        <div className="space-y-4">
          <div>
            <div className="flex items-center justify-between mb-1">
              <h2 className="font-headline-sm text-lg font-semibold text-on-surface tracking-tight">Configuration</h2>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-surface-container text-on-surface-variant font-medium border border-outline-variant/50">v2.4.1</span>
            </div>
            <p className="text-xs text-on-surface-variant leading-relaxed">System runtime parameters, compute topologies, and security.</p>
          </div>

          <nav className="space-y-1">
            <a href="#general" className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium text-on-surface-variant hover:bg-surface-container-lowest hover:text-on-surface transition-all">
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px]">tune</span>
                <span>General & Workspace</span>
              </div>
            </a>
            
            <a href="#llm-engine" className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-semibold bg-surface-container-lowest text-primary shadow-sm border border-outline-variant/50">
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-primary">neurology</span>
                <span>LLM & Model Engine</span>
              </div>
              <span className="w-2 h-2 rounded-full bg-primary"></span>
            </a>

            <a href="#multi-agent" className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium text-on-surface-variant hover:bg-surface-container-lowest hover:text-on-surface transition-all">
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px]">hub</span>
                <span>Multi-Agent Orchestration</span>
              </div>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-tertiary-fixed text-on-tertiary-fixed font-semibold">
                {Object.values(config.agents).filter(Boolean).length} active
              </span>
            </a>

            <a href="#execution" className="w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium text-on-surface-variant hover:bg-surface-container-lowest hover:text-on-surface transition-all">
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px]">terminal</span>
                <span>Analytical & Execution</span>
              </div>
            </a>
          </nav>
        </div>

        {/* Diagnostics Mini Card */}
        <div className="mt-6 p-3.5 bg-surface-container-lowest rounded-xl border border-outline-variant/50 shadow-sm space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-mono font-bold tracking-wider text-outline uppercase">Cluster Health</span>
            <span className="text-xs font-semibold text-tertiary flex items-center gap-1 font-mono">
              <span className="w-1.5 h-1.5 rounded-full bg-tertiary animate-pulse"></span> 99.98%
            </span>
          </div>
          <div className="space-y-1">
            <div className="flex justify-between text-xs text-on-surface-variant">
              <span>Inference Quota</span>
              <span className="font-mono font-medium text-on-surface">1.2M / 5M</span>
            </div>
            <div className="w-full h-1.5 bg-surface-container rounded-full overflow-hidden">
              <div className="h-full bg-primary rounded-full w-[24%]"></div>
            </div>
          </div>
        </div>
      </aside>

      {/* SETTINGS MAIN CONTENT AREA */}
      <main className="flex-1 p-5 md:p-8 space-y-8 overflow-y-auto custom-scrollbar">
        
        {/* SECTION TITLE & TOP SAVE CONTROLS */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-outline-variant/40">
          <div className="space-y-1">
            <div className="flex items-center gap-2 text-xs font-mono text-outline">
              <span className="font-bold text-primary uppercase">Inference Engine v2.4</span>
              <span>/</span>
              <span>Orchestration Parameters</span>
            </div>
            <h1 className="font-headline-lg text-2xl font-semibold text-on-surface tracking-tight">LLM & Agent Engine Configuration</h1>
            <p className="text-xs sm:text-sm text-on-surface-variant">Configure underlying intelligence models, inference parameters, and multi-agent coordination pipelines.</p>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            {saveStatus && <span className="text-xs font-semibold text-tertiary">{saveStatus}</span>}
            <button 
              onClick={handleSave}
              disabled={isSaving}
              className="px-4 py-1.5 rounded-lg bg-primary text-white hover:bg-primary-dark text-xs font-semibold transition-all shadow-sm flex items-center gap-1.5 disabled:opacity-50"
            >
              <span className="material-symbols-outlined text-[17px]">{isSaving ? 'sync' : 'done'}</span>
              <span>{isSaving ? 'Saving...' : 'Save Changes'}</span>
            </button>
          </div>
        </div>

        {/* 3-COLUMN METRICS OVERVIEW CARDS */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm flex flex-col justify-between space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold tracking-wider text-outline uppercase">Active Engine</span>
              <span className="material-symbols-outlined text-[19px] text-tertiary">bolt</span>
            </div>
            <div>
              <div className="font-headline-sm text-xl font-bold text-on-surface tracking-tight truncate" title={config.llm.model_name}>
                {config.llm.model_name}
              </div>
              <div className="text-xs text-on-surface-variant mt-0.5">Configured inference endpoint</div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm flex flex-col justify-between space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold tracking-wider text-outline uppercase">Latency / Responsiveness</span>
              <span className="material-symbols-outlined text-[19px] text-primary">speed</span>
            </div>
            <div>
              <div className="font-headline-sm text-xl font-bold text-on-surface tracking-tight">142ms</div>
              <div className="text-xs text-on-surface-variant mt-0.5">Global p50 time-to-first-token</div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm flex flex-col justify-between space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono font-bold tracking-wider text-outline uppercase">Context Pipeline</span>
              <span className="material-symbols-outlined text-[19px] text-on-surface-variant">memory</span>
            </div>
            <div>
              <div className="font-headline-sm text-xl font-bold text-on-surface tracking-tight">64k / 200k Tokens</div>
              <div className="text-xs text-on-surface-variant mt-0.5">Sliding conversational memory</div>
            </div>
          </div>
        </div>

        {/* SECTION 01: Model Provider */}
        <section className="space-y-4" id="section-models">
          <div className="flex items-center gap-2.5">
            <span className="w-7 h-7 rounded-lg bg-primary/10 text-primary flex items-center justify-center font-mono text-xs font-bold">01</span>
            <h2 className="font-headline-sm text-lg font-semibold text-on-surface">Model Provider & Inference Mode</h2>
          </div>
          <div className="p-6 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm space-y-6">
            
            <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-start">
              <div className="md:col-span-4 space-y-1">
                <label className="block text-sm font-semibold text-on-surface">Primary Analytic Model</label>
                <p className="text-xs text-on-surface-variant leading-relaxed">Used for complex mathematical derivation, code generation, and multi-step synthesis.</p>
              </div>
              <div className="md:col-span-8 space-y-2">
                <div className="relative">
                  <select 
                    value={config.llm.model_name}
                    onChange={(e) => updateLlm('model_name', e.target.value)}
                    className="w-full appearance-none px-3.5 py-2.5 rounded-lg bg-surface border border-outline-variant/50 text-on-surface text-xs sm:text-sm font-medium focus:bg-surface-container-lowest focus:outline-none focus:ring-2 focus:ring-primary/30 transition-all cursor-pointer"
                  >
                    <option value="openai/gpt-oss-120b">Groq: openai/gpt-oss-120b (Recommended)</option>
                    <option value="openai/gpt-oss-20b">Groq: openai/gpt-oss-20b</option>
                    <option value="llama-3.1-8b-instant">Groq: Llama 3.1 8B Instant</option>
                    <option value="llama3-70b-8192">Groq: Llama 3 70B</option>
                    <option value="qwen/qwen3.8-27b">Groq: Qwen 3.8 27B</option>
                  </select>
                  <span className="material-symbols-outlined text-[20px] text-on-surface-variant absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">expand_more</span>
                </div>
              </div>
            </div>

            {/* Hyperparameters */}
            <div className="pt-4 border-t border-surface-container space-y-3">
              <span className="text-[10px] font-mono font-bold tracking-wider text-outline uppercase">Runtime Inference Hyperparameters</span>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5 p-4 rounded-xl bg-surface-container-low/50 border border-outline-variant/30">
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <label className="font-semibold text-on-surface">Temperature</label>
                    <span className="font-mono font-bold text-primary px-2 py-0.5 rounded bg-surface-container-lowest border border-outline-variant/50">{config.llm.temperature.toFixed(2)}</span>
                  </div>
                  <input 
                    type="range" 
                    min="0" 
                    max="1" 
                    step="0.05" 
                    value={config.llm.temperature}
                    onChange={(e) => updateLlm('temperature', parseFloat(e.target.value))}
                    className="w-full accent-primary h-1.5 bg-outline-variant/50 rounded-lg cursor-pointer" 
                  />
                </div>
                
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <label className="font-semibold text-on-surface">Max Completion Tokens</label>
                  </div>
                  <input 
                    type="number" 
                    value={config.llm.max_tokens}
                    onChange={(e) => updateLlm('max_tokens', parseInt(e.target.value))}
                    className="w-full px-3 py-1.5 rounded-lg bg-surface-container-lowest border border-outline-variant/50 font-mono text-xs text-on-surface focus:outline-none focus:ring-2 focus:ring-primary/30" 
                  />
                </div>
              </div>
            </div>

          </div>
        </section>

        {/* SECTION 02: Agents */}
        <section className="space-y-4" id="section-agents">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="w-7 h-7 rounded-lg bg-primary/10 text-primary flex items-center justify-center font-mono text-xs font-bold">02</span>
              <h2 className="font-headline-sm text-lg font-semibold text-on-surface">Multi-Agent Pipeline Orchestration</h2>
            </div>
          </div>
          <div className="p-6 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm space-y-4">
            
            <div className="space-y-2.5">
              {/* Agent 1 */}
              <div className="p-3.5 rounded-lg bg-surface-container-low/30 border border-outline-variant/40 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="w-9 h-9 rounded-lg bg-surface-container-lowest border border-outline-variant/50 flex items-center justify-center shrink-0 text-primary shadow-xs">
                    <span className="material-symbols-outlined text-[20px]">record_voice_over</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-on-surface">Interaction & Intent Agent</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-surface-container text-on-surface-variant">Root Listener</span>
                    </div>
                    <p className="text-xs text-on-surface-variant mt-0.5">Disambiguates conversational prompts.</p>
                  </div>
                </div>
                <div className="flex items-center gap-4 shrink-0 pl-12 md:pl-0">
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input type="checkbox" className="sr-only peer" checked={config.agents.interaction_agent} onChange={(e) => updateAgent('interaction_agent', e.target.checked)} />
                    <div className="w-10 h-5 bg-outline-variant peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-primary"></div>
                  </label>
                </div>
              </div>
              
              {/* Agent 2 */}
              <div className="p-3.5 rounded-lg bg-surface-container-low/30 border border-outline-variant/40 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="w-9 h-9 rounded-lg bg-surface-container-lowest border border-outline-variant/50 flex items-center justify-center shrink-0 text-tertiary shadow-xs">
                    <span className="material-symbols-outlined text-[20px]">schema</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-on-surface">Data Strategist</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-surface-container text-on-surface-variant">Data Pipeline</span>
                    </div>
                    <p className="text-xs text-on-surface-variant mt-0.5">Validates schema, builds SQL plans.</p>
                  </div>
                </div>
                <div className="flex items-center gap-4 shrink-0 pl-12 md:pl-0">
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input type="checkbox" className="sr-only peer" checked={config.agents.data_strategist} onChange={(e) => updateAgent('data_strategist', e.target.checked)} />
                    <div className="w-10 h-5 bg-outline-variant peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-primary"></div>
                  </label>
                </div>
              </div>

              {/* Agent 3 */}
              <div className="p-3.5 rounded-lg bg-surface-container-low/30 border border-outline-variant/40 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="w-9 h-9 rounded-lg bg-surface-container-lowest border border-outline-variant/50 flex items-center justify-center shrink-0 text-secondary shadow-xs">
                    <span className="material-symbols-outlined text-[20px]">memory</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-on-surface">Memory Manager</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-surface-container text-on-surface-variant">Global Memory</span>
                    </div>
                    <p className="text-xs text-on-surface-variant mt-0.5">Learns user preferences and rules over time.</p>
                  </div>
                </div>
                <div className="flex items-center gap-4 shrink-0 pl-12 md:pl-0">
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input type="checkbox" className="sr-only peer" checked={config.agents.memory_manager} onChange={(e) => updateAgent('memory_manager', e.target.checked)} />
                    <div className="w-10 h-5 bg-outline-variant peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-primary"></div>
                  </label>
                </div>
              </div>

              {/* Agent 4 */}
              <div className="p-3.5 rounded-lg bg-surface-container-low/30 border border-outline-variant/40 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="w-9 h-9 rounded-lg bg-surface-container-lowest border border-outline-variant/50 flex items-center justify-center shrink-0 text-error shadow-xs">
                    <span className="material-symbols-outlined text-[20px]">manage_search</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-on-surface">Semantic Retriever</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-surface-container text-on-surface-variant">RAG Search</span>
                    </div>
                    <p className="text-xs text-on-surface-variant mt-0.5">Searches unstructured text and documents.</p>
                  </div>
                </div>
                <div className="flex items-center gap-4 shrink-0 pl-12 md:pl-0">
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input type="checkbox" className="sr-only peer" checked={config.agents.semantic_retriever} onChange={(e) => updateAgent('semantic_retriever', e.target.checked)} />
                    <div className="w-10 h-5 bg-outline-variant peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-primary"></div>
                  </label>
                </div>
              </div>
            </div>

          </div>
        </section>

      </main>
    </div>
  );
};

export default Settings;
