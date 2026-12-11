import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import ActiveContextPanel from '../components/context/ActiveContextPanel';
import ChatComposer from '../components/chat/ChatComposer';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

class ErrorBoundary extends React.Component<{children: React.ReactNode}, {hasError: boolean, error: any}> {
  constructor(props: {children: React.ReactNode}) {
    super(props);
    this.state = { hasError: false, error: null };
  }
  static getDerivedStateFromError(error: any) {
    return { hasError: true, error };
  }
  render() {
    if (this.state.hasError) {
      return <div className="p-4 text-error bg-error-container rounded-lg">Render Error: {this.state.error?.message}</div>;
    }
    return this.props.children;
  }
}

const Workspace = () => {
  const { sessionId: routeSessionId } = useParams<{ sessionId: string }>();
  const navigate = useNavigate();

  const [isContextOpen, setIsContextOpen] = useState(true);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [loadingStatus, setLoadingStatus] = useState<string>("");
  const [sessionId, setSessionId] = useState<string | null>(routeSessionId || null);
  const [whiteboard, setWhiteboard] = useState<any>(null);
  const [datasetNameMap, setDatasetNameMap] = useState<Record<string, string>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch('http://localhost:8000/api/datasets')
      .then(res => (res.ok ? res.json() : null))
      .then(data => {
        if (!data?.datasets) return;
        const map: Record<string, string> = {};
        for (const ds of data.datasets) {
          if (ds.dataset_id && ds.filename) {
            map[ds.dataset_id] = ds.filename;
          }
        }
        setDatasetNameMap(map);
      })
      .catch(err => console.error("Failed to fetch dataset names:", err));
  }, []);

  const resolveDatasetName = (datasetId: string) =>
    whiteboard?.dataset_id_to_filename?.[datasetId] ||
    whiteboard?.active_dataset_metadata?.[datasetId]?.filename ||
    datasetNameMap[datasetId] ||
    datasetId;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading, loadingStatus]);

  // Fetch history when URL parameter changes
  useEffect(() => {
    if (routeSessionId) {
      setSessionId(routeSessionId);
      const fetchHistory = async () => {
        setIsLoading(true);
        try {
          const res = await fetch(`http://localhost:8000/api/chat/${routeSessionId}`);
          if (res.ok) {
            const data = await res.json();
            setMessages(data.messages || []);
            setWhiteboard(data.whiteboard || null);
          }
        } catch (e) {
          console.error("Failed to load chat history:", e);
        } finally {
          setIsLoading(false);
        }
      };
      fetchHistory();
    } else {
      setSessionId(null);
      setMessages([]);
      setWhiteboard(null);
    }
  }, [routeSessionId]);

  const handleSubmit = async (text: string) => {
    const newMessage: Message = { role: 'user', content: text };
    setMessages(prev => [...prev, newMessage]);
    setIsLoading(true);
    setLoadingStatus("Connecting to agent...");

    try {
      const res = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: 'user_sachin_7749',
          message: text,
          session_id: sessionId
        })
      });
      
      if (!res.body) throw new Error("ReadableStream not supported in this browser.");

      const reader = res.body.getReader();
      const decoder = new TextDecoder("utf-8");
      
      let done = false;
      let buffer = "";
      
      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          buffer += decoder.decode(value, { stream: true });
          const parts = buffer.split("\n\n");
          buffer = parts.pop() || "";
          
          for (const part of parts) {
            const lines = part.split("\n");
            let eventType = "message";
            let dataStr = "";
            for (const line of lines) {
              if (line.startsWith("event: ")) eventType = line.substring(7).trim();
              else if (line.startsWith("event:")) eventType = line.substring(6).trim();
              else if (line.startsWith("data: ")) dataStr = line.substring(6).trim();
              else if (line.startsWith("data:")) dataStr = line.substring(5).trim();
            }
            if (eventType === "status") {
              setLoadingStatus(dataStr);
            } else if (eventType === "context_update") {
              const data = JSON.parse(dataStr);
              setWhiteboard((prev: any) => ({
                ...prev,
                ...data,
                dataset_id_to_filename: {
                  ...(prev?.dataset_id_to_filename || {}),
                  ...(data.dataset_id_to_filename || {})
                }
              }));
            } else if (eventType === "result") {
              const data = JSON.parse(dataStr);
              if (data.session_id && !sessionId) {
                setSessionId(data.session_id);
                navigate(`/workspace/${data.session_id}`, { replace: true });
              }
              if (data.whiteboard) {
                setWhiteboard(data.whiteboard);
              }
              setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
            } else if (eventType === "error") {
              console.error(dataStr);
              setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${JSON.parse(dataStr).detail}` }]);
            }
          }
        }
      }
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, { role: 'assistant', content: "Error connecting to backend API." }]);
    } finally {
      setIsLoading(false);
      setLoadingStatus("");
    }
  };

  return (
    <>
      {/* WORKSPACE SECONDARY BANNER / STATUS STRIP */}
      <div className="px-6 py-2.5 bg-surface-container-low/70 border-b border-outline-variant/40 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <h1 className="font-headline-sm text-sm sm:text-base font-bold text-on-surface truncate max-w-[400px]">
            {whiteboard?.current_goal || "New Analytical Session"}
          </h1>
          <span className="font-label-sm text-[10px] px-2 py-0.5 rounded bg-surface-container-high text-on-surface-variant font-mono font-medium">
            {sessionId ? sessionId.split('_')[1]?.toUpperCase() || sessionId : "NO SESSION"}
          </span>
          
          {whiteboard?.active_datasets?.length > 0 && (
            <div className="hidden md:flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-surface-container-lowest border border-outline-variant/50 text-[11px] font-label-sm text-on-surface-variant">
              <span className="material-symbols-outlined text-[14px] text-tertiary">table_chart</span>
              <span className="font-semibold text-on-surface">{whiteboard.active_datasets.length} Datasets loaded</span>
            </div>
          )}
        </div>
        
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-tertiary-fixed text-on-tertiary-fixed text-xs font-label-sm font-semibold">
            {isLoading && <span className="w-1.5 h-1.5 rounded-full bg-tertiary animate-ping"></span>}
            {!isLoading && <span className="w-1.5 h-1.5 rounded-full bg-tertiary"></span>}
            <span>{isLoading ? "Analyzing..." : "Kernel Ready"}</span>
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
      <div className="flex-1 flex overflow-hidden h-[calc(100vh-105px)]">
        
        {/* CHAT FEED WRAPPER */}
        <div className="flex-1 flex flex-col relative min-w-0">
          {/* SCROLLABLE CHAT & SYNTHESIS FEED */}
          <div className="flex-1 overflow-y-auto custom-scrollbar px-4 sm:px-8 py-6 space-y-6 pb-52">
            <div className="max-w-[880px] mx-auto space-y-6">
              {messages.length === 0 && (
                <div className="flex flex-col items-center justify-center h-full pt-20 text-on-surface-variant/50">
                  <span className="material-symbols-outlined text-[48px] mb-4">forum</span>
                  <p>Send a message to start the analysis.</p>
                </div>
              )}
              
              {messages.map((msg, idx) => (
                msg.role === 'user' ? (
                  <div key={idx} className="flex justify-end w-full">
                    <div className="max-w-[90%] sm:max-w-[78%] rounded-2xl p-4 bg-surface-container-lowest border border-outline-variant/60 shadow-xs flex flex-col gap-2.5">
                      <div className="flex items-center justify-between text-xs pb-1 border-b border-surface-container">
                        <div className="flex items-center gap-2">
                          <span className="w-2 h-2 rounded-full bg-primary"></span>
                          <span className="font-semibold text-primary">Sachin Singh</span>
                        </div>
                      </div>
                      <p className="text-xs sm:text-sm text-on-surface leading-relaxed whitespace-pre-wrap">
                        {msg.content}
                      </p>
                    </div>
                  </div>
                ) : (
                  <div key={idx} className="w-full space-y-5">
                    <div className="w-full rounded-xl bg-surface-container-low border border-outline-variant/50 p-4 shadow-xs">
                      <div className="flex items-center gap-2.5 mb-2 pb-2 border-b border-outline-variant/30">
                        <div className="relative flex h-2.5 w-2.5">
                          <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-primary"></span>
                        </div>
                        <span className="font-headline-sm text-xs font-bold text-on-surface tracking-wide uppercase">AnalyticsFlow</span>
                      </div>
                      <div className="text-xs sm:text-sm text-on-surface leading-relaxed overflow-hidden">
                        <ErrorBoundary>
                          <div className="prose prose-sm max-w-none prose-p:leading-relaxed prose-pre:bg-surface-container prose-pre:text-on-surface prose-headings:font-headline-sm prose-a:text-primary">
                            <ReactMarkdown>
                              {String(msg.content || "").split('\n').map((line) => {
                                if (line.includes('scratch\\charts\\') || line.includes('scratch/charts/')) {
                                  const match = line.match(/chart_[a-zA-Z0-9_-]+\.png/);
                                  if (match) {
                                    const filename = match[0];
                                    const url = `http://localhost:8000/charts/${filename}`;
                                    return `![Generated Chart](${url})\n\n*source: ${filename}*`;
                                  }
                                }
                                return line;
                              }).join('\n')}
                            </ReactMarkdown>
                          </div>
                        </ErrorBoundary>
                      </div>
                    </div>
                  </div>
                )
              ))}

              {isLoading && (
                <div className="w-full space-y-2">
                  <div className="w-max rounded-2xl px-4 py-3 bg-surface-container-low border border-outline-variant/50 shadow-xs flex items-center gap-3">
                    <div className="flex gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse"></span>
                    </div>
                    <span className="text-xs font-medium text-on-surface-variant">
                      {loadingStatus || "Initializing..."}
                    </span>
                  </div>
                  
                  {/* LIVE ACTIVE CONTEXT FEEDBACK */}
                  {whiteboard?.active_datasets?.length > 0 && (
                    <div className="w-max max-w-[400px] rounded-xl px-4 py-2.5 bg-surface-container-lowest border border-primary/20 shadow-xs">
                      <div className="text-[10px] font-bold uppercase tracking-wider text-primary mb-1">Active Context</div>
                      <div className="flex flex-wrap gap-1.5">
                        {whiteboard.active_datasets.map((ds: string, i: number) => {
                          const displayName = resolveDatasetName(ds);
                          return (
                            <div key={i} className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-primary-container text-on-primary-container text-[11px] font-medium border border-primary/10">
                              <span className="material-symbols-outlined text-[13px]">dataset</span>
                              <span className="truncate max-w-[150px]" title={displayName}>{displayName}</span>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}
                </div>
              )}
              
              <div ref={messagesEndRef} />
            </div>
          </div>

          {/* MODERN CHAT INPUT COMPOSER */}
          <ChatComposer onSubmit={handleSubmit} isLoading={isLoading} userId="user_sachin_7749" />
        </div>

        {/* RIGHT SIDE ANALYTICAL CONTEXT INSPECTOR */}
        <ActiveContextPanel
          isOpen={isContextOpen}
          onClose={() => setIsContextOpen(false)}
          whiteboard={whiteboard}
          datasetNameMap={datasetNameMap}
        />
      </div>
    </>
  );
};

export default Workspace;
