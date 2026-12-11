import { useCallback, useEffect, useState } from 'react';

interface SlidingWindowMessage {
  role: string;
  content: string;
  timestamp?: string;
  agent?: string;
}

interface SlidingWindowDoc {
  session_id: string;
  messages: SlidingWindowMessage[];
}

interface RollingSummaryDoc {
  session_id: string;
  user_id?: string;
  summary: string;
  messages_summarized_count?: number;
  last_summarized_message_id?: string | null;
  key_entities?: {
    active_datasets?: string[];
    referenced_columns?: string[];
  };
  last_updated?: string;
}

interface GlobalMemoryDoc {
  user_id: string;
  category: string;
  memory_key: string;
  memory_value: string;
  last_updated?: string;
}

interface MemoryResponse {
  user_id: string;
  session_id: string | null;
  sliding_window: SlidingWindowDoc[];
  rolling_summary: RollingSummaryDoc[];
  global_memory: GlobalMemoryDoc[];
}

interface MemoryModalProps {
  isOpen: boolean;
  onClose: () => void;
  sessionId?: string;
  userId?: string;
}

const CATEGORY_LABELS: Record<string, string> = {
  demographic: 'Demographic',
  formatting_preference: 'Formatting Preference',
  analytical_constraint: 'Analytical Constraint',
  domain_knowledge: 'Domain Knowledge',
};

function formatDate(value?: string | null): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

const MemoryModal = ({
  isOpen,
  onClose,
  sessionId,
  userId = 'user_sachin_7749',
}: MemoryModalProps) => {
  const [memoryData, setMemoryData] = useState<MemoryResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchMemory = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ user_id: userId });
      if (sessionId) params.set('session_id', sessionId);
      const res = await fetch(`http://localhost:8000/api/memory?${params.toString()}`);
      if (!res.ok) throw new Error('Failed to fetch memory data');
      const data: MemoryResponse = await res.json();
      setMemoryData(data);
    } catch (err: any) {
      setError(err.message || 'An error occurred');
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, userId]);

  useEffect(() => {
    if (isOpen) {
      fetchMemory();
    }
  }, [isOpen, fetchMemory]);

  if (!isOpen) return null;

  const slidingDocs = memoryData?.sliding_window || [];
  const rollingDocs = memoryData?.rolling_summary || [];
  const globalDocs = memoryData?.global_memory || [];

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 sm:p-6 bg-surface-container-lowest/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="w-full max-w-4xl max-h-[85vh] bg-surface-container-low rounded-2xl shadow-2xl border border-outline-variant/50 flex flex-col overflow-hidden animate-in zoom-in-95 duration-200">

        {/* Header */}
        <div className="px-6 py-5 border-b border-outline-variant/30 flex items-center justify-between bg-surface-container-lowest shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary-container text-primary flex items-center justify-center shadow-sm">
              <span className="material-symbols-outlined text-[22px]">psychology</span>
            </div>
            <div>
              <h2 className="text-lg font-headline-sm font-bold text-on-surface">Agent Memory</h2>
              <p className="text-xs font-label-sm text-on-surface-variant">
                {sessionId
                  ? `Showing memory for active session (${sessionId}) & global user profile`
                  : 'Showing recent session memories & global user profile'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={fetchMemory}
              title="Refresh Memory"
              className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-surface-container-high text-on-surface-variant transition-colors"
            >
              <span className={`material-symbols-outlined text-[19px] ${isLoading ? 'animate-spin' : ''}`}>refresh</span>
            </button>
            <button
              onClick={onClose}
              className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-surface-container-high text-on-surface-variant transition-colors"
            >
              <span className="material-symbols-outlined text-[20px]">close</span>
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto custom-scrollbar p-6 bg-surface-container-low space-y-6">
          {isLoading ? (
            <div className="flex flex-col items-center justify-center h-40 gap-3 text-on-surface-variant">
              <span className="material-symbols-outlined animate-spin text-[32px]">progress_activity</span>
              <span className="text-sm">Loading memory layers...</span>
            </div>
          ) : error ? (
            <div className="flex flex-col items-center justify-center h-40 gap-3 text-error">
              <span className="material-symbols-outlined text-[32px]">error</span>
              <span className="text-sm">{error}</span>
              <button onClick={fetchMemory} className="text-xs font-semibold underline mt-2">Retry</button>
            </div>
          ) : (
            <>
              {/* Section 1: Sliding Window Memory */}
              <section className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-[18px] text-primary">view_stream</span>
                    <h3 className="text-sm font-bold text-on-surface">1. Sliding Window Memory</h3>
                    <span className="text-[10px] font-label-sm px-2 py-0.5 rounded-full bg-surface-container-high text-on-surface-variant">
                      Short-Term (Last 6 Turns)
                    </span>
                  </div>
                  <span className="text-[11px] text-on-surface-variant">
                    {slidingDocs.reduce((acc, doc) => acc + (doc.messages?.length || 0), 0)} messages
                  </span>
                </div>

                {slidingDocs.length === 0 ? (
                  <div className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/40 text-xs text-on-surface-variant italic">
                    No messages currently in the sliding window.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {slidingDocs.map((doc) => (
                      <div key={doc.session_id} className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 space-y-2.5 shadow-xs">
                        <div className="flex items-center justify-between border-b border-outline-variant/30 pb-2">
                          <span className="text-[11px] font-mono font-semibold text-primary">{doc.session_id}</span>
                          <span className="text-[11px] text-on-surface-variant">{doc.messages?.length || 0} active messages</span>
                        </div>
                        {(!doc.messages || doc.messages.length === 0) ? (
                          <p className="text-xs text-on-surface-variant italic">Empty window.</p>
                        ) : (
                          <div className="space-y-2">
                            {doc.messages.map((msg, idx) => (
                              <div key={idx} className="p-2.5 rounded-lg bg-surface-container-low border border-outline-variant/30 text-xs space-y-1">
                                <div className="flex items-center justify-between gap-2">
                                  <span className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded ${msg.role === 'user' ? 'bg-primary-container text-primary' : 'bg-tertiary-fixed text-on-tertiary-fixed'}`}>
                                    {msg.role}{msg.agent ? ` · ${msg.agent}` : ''}
                                  </span>
                                  {msg.timestamp && (
                                    <span className="text-[10px] text-on-surface-variant">{formatDate(msg.timestamp)}</span>
                                  )}
                                </div>
                                <p className="text-on-surface whitespace-pre-wrap line-clamp-3 leading-relaxed">{msg.content}</p>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {/* Section 2: Rolling Summary (Chat Memory) */}
              <section className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-[18px] text-tertiary">summarize</span>
                    <h3 className="text-sm font-bold text-on-surface">2. Rolling Summary (Chat Memory)</h3>
                    <span className="text-[10px] font-label-sm px-2 py-0.5 rounded-full bg-surface-container-high text-on-surface-variant">
                      Session Compressed Context
                    </span>
                  </div>
                  <span className="text-[11px] text-on-surface-variant">
                    {rollingDocs.length} {rollingDocs.length === 1 ? 'record' : 'records'}
                  </span>
                </div>

                {rollingDocs.length === 0 ? (
                  <div className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/40 text-xs text-on-surface-variant italic">
                    No rolling summaries generated yet (triggered automatically once more than 6 messages accumulate in a session).
                  </div>
                ) : (
                  <div className="space-y-3">
                    {rollingDocs.map((doc) => (
                      <div key={doc.session_id} className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 space-y-3 shadow-xs">
                        <div className="flex items-center justify-between border-b border-outline-variant/30 pb-2">
                          <span className="text-[11px] font-mono font-semibold text-primary">{doc.session_id}</span>
                          <div className="flex items-center gap-3 text-[11px] text-on-surface-variant">
                            <span>Summarized: {doc.messages_summarized_count ?? 0} msgs</span>
                            {doc.last_updated && <span>{formatDate(doc.last_updated)}</span>}
                          </div>
                        </div>

                        <p className="text-xs text-on-surface leading-relaxed">
                          {doc.summary || <span className="italic text-on-surface-variant">No summary narrative yet.</span>}
                        </p>

                        {(doc.key_entities?.active_datasets?.length || doc.key_entities?.referenced_columns?.length) ? (
                          <div className="flex flex-wrap gap-2 pt-1">
                            {doc.key_entities?.active_datasets?.map((ds, i) => (
                              <span key={`ds-${i}`} className="text-[10px] px-2 py-0.5 rounded-md bg-primary-container text-primary font-medium">
                                Dataset: {ds}
                              </span>
                            ))}
                            {doc.key_entities?.referenced_columns?.map((col, i) => (
                              <span key={`col-${i}`} className="text-[10px] px-2 py-0.5 rounded-md bg-surface-container-high text-on-surface-variant font-mono">
                                {col}
                              </span>
                            ))}
                          </div>
                        ) : null}
                      </div>
                    ))}
                  </div>
                )}
              </section>

              {/* Section 3: Global Memory */}
              <section className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-[18px] text-primary">public</span>
                    <h3 className="text-sm font-bold text-on-surface">3. Global Memory</h3>
                    <span className="text-[10px] font-label-sm px-2 py-0.5 rounded-full bg-surface-container-high text-on-surface-variant">
                      Long-Term User Profile
                    </span>
                  </div>
                  <span className="text-[11px] text-on-surface-variant">
                    {globalDocs.length} {globalDocs.length === 1 ? 'entry' : 'entries'}
                  </span>
                </div>

                {globalDocs.length === 0 ? (
                  <div className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/40 text-xs text-on-surface-variant italic">
                    No global user preferences or facts stored yet.
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {globalDocs.map((item, idx) => (
                      <div key={`${item.category}-${item.memory_key}-${idx}`} className="p-4 rounded-xl bg-surface-container-lowest border border-outline-variant/50 space-y-2 shadow-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[10px] font-label-sm px-2 py-0.5 rounded-md bg-primary-container text-primary uppercase font-semibold">
                            {CATEGORY_LABELS[item.category] || item.category}
                          </span>
                          {item.last_updated && (
                            <span className="text-[10px] text-on-surface-variant truncate">{formatDate(item.last_updated)}</span>
                          )}
                        </div>
                        <div className="text-xs font-mono font-semibold text-on-surface">{item.memory_key}</div>
                        <p className="text-xs text-on-surface-variant leading-relaxed">{item.memory_value}</p>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default MemoryModal;
