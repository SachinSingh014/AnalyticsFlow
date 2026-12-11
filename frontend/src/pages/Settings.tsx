import React, { useState, useEffect } from 'react';

const AGENT_DESCRIPTIONS: Record<string, { title: string, desc: string }> = {
  supervisor: { title: "Supervisor", desc: "Task planning and orchestration." },
  interaction: { title: "Interaction Agent", desc: "Disambiguates conversational prompts." },
  data_strategist: { title: "Data Strategist", desc: "Validates schema and builds plans." },
  code_executor: { title: "Code Executor (SQL/Python)", desc: "Executes analytical computations." },
  semantic_retriever: { title: "Semantic Retriever", desc: "RAG search for unstructured data." },
  memory_manager: { title: "Memory Manager", desc: "Learns preferences over time." },
  validator: { title: "Verification Agent", desc: "Checks output quality and logic." },
  formatter: { title: "Response Formatter", desc: "Generates final human-readable answers." },
  report_agent: { title: "Report Generator", desc: "Generates long-form markdown/docx reports." }
};

const Settings = () => {
  const [config, setConfig] = useState<any>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState("");
  const [activeSection, setActiveSection] = useState("provider");
  const [apiKeyPlaceholder, setApiKeyPlaceholder] = useState("");
  const [showApiKey, setShowApiKey] = useState(false);

  const fetchConfig = () => {
    fetch('http://localhost:8000/api/config')
      .then(res => res.json())
      .then(data => setConfig(data))
      .catch(err => console.error("Failed to fetch config:", err));
  };

  useEffect(() => {
    fetchConfig();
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

  const updateProvider = (key: string, value: string) => {
    setConfig((prev: any) => ({
      ...prev,
      provider: { ...prev.provider, [key]: value }
    }));
  };

  const updateAgent = (agentKey: string, field: string, value: any) => {
    setConfig((prev: any) => ({
      ...prev,
      agents: {
        ...prev.agents,
        [agentKey]: {
          ...prev.agents[agentKey],
          [field]: value
        }
      }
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
              <h2 className="font-headline-sm text-lg font-semibold text-on-surface tracking-tight">AI Configuration</h2>
            </div>
            <p className="text-xs text-on-surface-variant leading-relaxed">Manage runtimes and agent orchestration.</p>
          </div>

          <nav className="space-y-1">
            <a 
              href="#provider" 
              onClick={() => setActiveSection("provider")}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all ${activeSection === 'provider' ? 'bg-surface-container-lowest text-primary shadow-sm border border-outline-variant/50' : 'text-on-surface-variant hover:bg-surface-container-lowest hover:text-on-surface'}`}
            >
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px]">dns</span>
                <span>AI Provider / Runtime</span>
              </div>
            </a>
            
            <a 
              href="#agents" 
              onClick={() => setActiveSection("agents")}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all ${activeSection === 'agents' ? 'bg-surface-container-lowest text-primary shadow-sm border border-outline-variant/50' : 'text-on-surface-variant hover:bg-surface-container-lowest hover:text-on-surface'}`}
            >
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px]">hub</span>
                <span>Agent Configuration</span>
              </div>
            </a>

            <a 
              href="#local" 
              onClick={() => setActiveSection("local")}
              className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all ${activeSection === 'local' ? 'bg-surface-container-lowest text-primary shadow-sm border border-outline-variant/50' : 'text-on-surface-variant hover:bg-surface-container-lowest hover:text-on-surface'}`}
            >
              <div className="flex items-center gap-2.5">
                <span className="material-symbols-outlined text-[18px]">public</span>
                <span>Local Mode Settings</span>
              </div>
            </a>
          </nav>
        </div>
      </aside>

      {/* SETTINGS MAIN CONTENT AREA */}
      <main className="flex-1 p-5 md:p-8 space-y-8 overflow-y-auto custom-scrollbar scroll-smooth">
        
        {/* HEADER CONTROLS */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-outline-variant/40 sticky top-0 bg-surface z-10">
          <div className="space-y-1">
            <h1 className="font-headline-lg text-2xl font-semibold text-on-surface tracking-tight">System Configuration</h1>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            {saveStatus && <span className="text-xs font-semibold text-tertiary">{saveStatus}</span>}
            <button 
              onClick={fetchConfig}
              className="px-4 py-1.5 rounded-lg bg-surface-container text-on-surface text-xs font-semibold transition-all hover:bg-surface-container-high border border-outline-variant/50 flex items-center gap-1.5"
            >
              <span className="material-symbols-outlined text-[17px]">restart_alt</span>
              <span>Reset to Defaults</span>
            </button>
            <button 
              onClick={handleSave}
              disabled={isSaving}
              className="px-4 py-1.5 rounded-lg bg-primary text-white hover:bg-primary-dark text-xs font-semibold transition-all shadow-sm flex items-center gap-1.5 disabled:opacity-50"
            >
              <span className="material-symbols-outlined text-[17px]">{isSaving ? 'sync' : 'done'}</span>
              <span>{isSaving ? 'Saving...' : 'Save'}</span>
            </button>
          </div>
        </div>

        {/* SECTION 1: AI Provider / Runtime */}
        <section className="space-y-4 pt-4" id="provider">
          <h2 className="font-headline-sm text-lg font-semibold text-on-surface uppercase tracking-wider text-outline text-[12px]">AI Provider / Runtime</h2>
          
          <div className="p-6 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              
              <div className="space-y-2">
                <label className="block text-xs font-semibold text-on-surface">Provider</label>
                <div className="relative">
                  <select 
                    value={config.provider.type}
                    onChange={(e) => updateProvider('type', e.target.value)}
                    className="w-full appearance-none px-3.5 py-2.5 rounded-lg bg-surface border border-outline-variant/50 text-on-surface text-sm font-medium focus:ring-2 focus:ring-primary/30"
                  >
                    <option value="local">Local LLM</option>
                    <option value="api">Cloud API</option>
                  </select>
                  <span className="material-symbols-outlined text-[20px] text-on-surface-variant absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">expand_more</span>
                </div>
              </div>

              <div className="space-y-2">
                <label className="block text-xs font-semibold text-on-surface">Runtime</label>
                <div className="relative">
                  <select 
                    value={config.provider.runtime}
                    onChange={(e) => updateProvider('runtime', e.target.value)}
                    className="w-full appearance-none px-3.5 py-2.5 rounded-lg bg-surface border border-outline-variant/50 text-on-surface text-sm font-medium focus:ring-2 focus:ring-primary/30"
                  >
                    <option value="ollama">Ollama (Auto Detect)</option>
                    <option value="groq">Groq (API)</option>
                    <option value="openai">OpenAI</option>
                  </select>
                  <span className="material-symbols-outlined text-[20px] text-on-surface-variant absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">expand_more</span>
                </div>
              </div>
            </div>

            <div className="space-y-2">
              <label className="block text-xs font-semibold text-on-surface">API Key</label>
              <div className="relative">
                <input
                  type={showApiKey ? "text" : "password"}
                  value={apiKeyPlaceholder}
                  onChange={(e) => setApiKeyPlaceholder(e.target.value)}
                  placeholder="Enter API key (e.g., gsk_... or sk-...)"
                  autoComplete="off"
                  className="w-full px-3.5 py-2.5 pr-10 rounded-lg bg-surface border border-outline-variant/50 text-on-surface text-sm font-mono focus:ring-2 focus:ring-primary/30 placeholder:font-sans placeholder:text-on-surface-variant/60"
                />
                <button
                  type="button"
                  onClick={() => setShowApiKey((prev) => !prev)}
                  aria-label={showApiKey ? "Hide API key" : "Show API key"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-variant hover:text-on-surface transition-colors"
                >
                  <span className="material-symbols-outlined text-[19px]">
                    {showApiKey ? "visibility_off" : "visibility"}
                  </span>
                </button>
              </div>
            </div>

            <div className="flex items-center gap-4 pt-4 border-t border-surface-container">
              <span className="text-sm font-semibold text-tertiary flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-tertiary animate-pulse"></span> Status: Connected
              </span>
              <div className="flex-1"></div>
              <button className="px-3 py-1.5 rounded bg-surface-container text-xs font-medium text-on-surface hover:bg-surface-container-high transition-colors">Refresh Models</button>
              <button className="px-3 py-1.5 rounded bg-surface-container text-xs font-medium text-on-surface hover:bg-surface-container-high transition-colors">Test Connection</button>
            </div>
          </div>
        </section>

        {/* SECTION 2: Agent Configuration */}
        <section className="space-y-4 pt-4" id="agents">
          <div className="flex items-center justify-between">
            <h2 className="font-headline-sm text-lg font-semibold text-on-surface uppercase tracking-wider text-outline text-[12px]">Agent Configuration</h2>
            <select className="px-3 py-1.5 rounded-lg bg-surface-container-lowest border border-outline-variant/50 text-xs font-medium focus:ring-2 focus:ring-primary/30">
              <option>Production Default</option>
              <option>Cost Optimized</option>
              <option>Custom Configuration</option>
            </select>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            {Object.keys(config.agents).map((agentKey) => (
              <div key={agentKey} className="p-5 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm space-y-4">
                <div>
                  <h3 className="font-semibold text-on-surface text-sm">{AGENT_DESCRIPTIONS[agentKey]?.title || agentKey}</h3>
                  <p className="text-xs text-on-surface-variant mt-0.5">{AGENT_DESCRIPTIONS[agentKey]?.desc || "Predefined system agent."}</p>
                </div>
                
                <div className="space-y-3 pt-2">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-medium text-on-surface w-1/3">Model</label>
                    <div className="relative w-2/3">
                      <select 
                        value={config.agents[agentKey].model}
                        onChange={(e) => updateAgent(agentKey, 'model', e.target.value)}
                        className="w-full appearance-none px-2.5 py-1.5 rounded bg-surface-container border border-outline-variant/30 text-xs font-medium focus:ring-1 focus:ring-primary/30"
                      >
                        <option value="openai/gpt-oss-120b">Groq: openai/gpt-oss-120b</option>
                        <option value="openai/gpt-oss-20b">Groq: openai/gpt-oss-20b</option>
                        <option value="qwen/qwen3.8-27b">Groq: Qwen 3.8 27B</option>
                        <option value="canopylabs/orpheus-v1-english">Groq: Orpheus V1 English</option>
                        <option value="canopylabs/orpheus-arabic-saudi">Groq: Orpheus Arabic Saudi</option>
                        <option value="allam-2-7b">Groq: Allam 2 7B</option>
                      </select>
                      <span className="material-symbols-outlined text-[16px] absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <label className="text-xs font-medium text-on-surface w-1/3">Temperature: {config.agents[agentKey].temperature}</label>
                    <input 
                      type="range" min="0" max="1" step="0.05" 
                      value={config.agents[agentKey].temperature}
                      onChange={(e) => updateAgent(agentKey, 'temperature', parseFloat(e.target.value))}
                      className="w-2/3 accent-primary h-1 bg-outline-variant/50 rounded-lg cursor-pointer" 
                    />
                  </div>

                  <div className="flex items-center justify-between">
                    <label className="text-xs font-medium text-on-surface w-1/3">Max Tokens</label>
                    <input 
                      type="number" 
                      value={config.agents[agentKey].max_tokens}
                      onChange={(e) => updateAgent(agentKey, 'max_tokens', parseInt(e.target.value))}
                      className="w-2/3 px-2.5 py-1.5 rounded bg-surface-container border border-outline-variant/30 text-xs font-mono focus:ring-1 focus:ring-primary/30" 
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* SECTION 3: Local Mode Settings */}
        <section className="space-y-4 pt-4 pb-8" id="local">
          <h2 className="font-headline-sm text-lg font-semibold text-on-surface uppercase tracking-wider text-outline text-[12px]">Local Mode Settings</h2>
          
          <div className="p-5 rounded-xl bg-surface-container-lowest border border-outline-variant/50 shadow-sm flex items-center justify-between">
            <div>
              <div className="text-sm font-semibold text-on-surface">Web Search</div>
              <div className="text-xs text-on-surface-variant mt-0.5">Allow agents to access web search when required.</div>
            </div>
            
            <label className="relative inline-flex items-center cursor-pointer">
              <input 
                type="checkbox" 
                className="sr-only peer" 
                checked={config.web_search_enabled} 
                onChange={(e) => setConfig((prev: any) => ({ ...prev, web_search_enabled: e.target.checked }))} 
              />
              <div className="w-10 h-5 bg-outline-variant peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-primary"></div>
            </label>
          </div>
        </section>

      </main>
    </div>
  );
};

export default Settings;
