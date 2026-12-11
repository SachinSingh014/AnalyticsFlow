import React, { useState, useEffect } from 'react';
import { NavLink, useNavigate, useParams } from 'react-router-dom';
import clsx from 'clsx';
import DataLibraryModal from './DataLibraryModal';
import MemoryModal from './MemoryModal';

interface Session {
  session_id: string;
  last_active: string;
  preview: string;
}

const Sidebar = () => {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [isLibraryOpen, setIsLibraryOpen] = useState(false);
  const [isMemoryOpen, setIsMemoryOpen] = useState(false);
  const navigate = useNavigate();
  const { sessionId } = useParams<{ sessionId: string }>();

  const fetchSessions = async () => {
    try {
      const res = await fetch('http://localhost:8000/api/chat/sessions/user_sachin_7749');
      if (res.ok) {
        const data = await res.json();
        setSessions(data.sessions || []);
      }
    } catch (err) {
      console.error('Failed to fetch sessions', err);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  return (
    <aside className="w-[260px] h-full bg-surface-container-low border-r border-outline-variant/60 flex flex-col justify-between shrink-0 select-none z-30">
      <div className="flex flex-col h-full overflow-hidden">
        {/* App Header & Logo */}
        <div className="h-16 px-4 flex items-center justify-between border-b border-outline-variant/50 shrink-0">
          <div className="flex items-center gap-2.5 cursor-pointer">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center text-white shadow-sm">
              <span className="material-symbols-outlined text-[20px]">insights</span>
            </div>
            <span className="font-headline-sm text-base font-bold text-on-surface tracking-tight">AnalyticsFlow</span>
          </div>
        </div>

        {/* Action Button */}
        <div className="p-3.5 shrink-0">
          <button onClick={() => navigate('/workspace')} className="w-full flex items-center justify-center gap-2 px-3.5 py-2.5 rounded-lg bg-surface-container-lowest border border-outline-variant text-on-surface hover:border-primary hover:text-primary font-label-md text-xs font-semibold shadow-xs transition-all group">
            <span className="material-symbols-outlined text-[18px] text-primary group-hover:scale-110 transition-transform">add</span>
            <span>New Chat</span>
          </button>
        </div>

        {/* Chat History Lists */}
        <div className="flex-1 overflow-y-auto px-3 pb-3 space-y-4 custom-scrollbar">
          <div className="space-y-1">
            <div className="px-2.5 py-1 text-[11px] font-label-sm text-on-surface-variant/80 uppercase tracking-wider font-semibold">Recent Sessions</div>
            <nav className="space-y-0.5">
              {sessions.map(session => (
                <NavLink
                  key={session.session_id}
                  to={`/workspace/${session.session_id}`}
                  className={({ isActive }) => clsx("flex items-center gap-2 px-2.5 py-2 rounded-lg text-xs font-medium truncate transition-colors", isActive ? "bg-surface-container-lowest border-l-[3px] border-primary shadow-xs text-on-surface" : "text-on-surface-variant hover:bg-surface-container hover:text-on-surface")}
                >
                  <span className={clsx("material-symbols-outlined text-[16px] shrink-0", "text-outline")}>chat_bubble</span>
                  <span className="truncate">{session.preview || "Empty Session"}</span>
                </NavLink>
              ))}
              {sessions.length === 0 && (
                <div className="px-2.5 py-2 text-xs text-on-surface-variant italic">No previous sessions found.</div>
              )}
            </nav>
          </div>
        </div>

        {/* Bottom Profile & Utilities */}
        <div className="p-3 border-t border-outline-variant/50 bg-surface-container-low shrink-0 space-y-2">
          <nav className="space-y-0.5">
            <button
              onClick={() => setIsLibraryOpen(true)}
              className="w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container hover:text-on-surface text-xs font-medium transition-colors"
            >
              <span className="material-symbols-outlined text-[17px]">database</span>
              <span>Data Library</span>
            </button>
            <button
              onClick={() => setIsMemoryOpen(true)}
              className="w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container hover:text-on-surface text-xs font-medium transition-colors"
            >
              <span className="material-symbols-outlined text-[17px]">psychology</span>
              <span>Memory</span>
            </button>
            {/* removed the help and docs button
            <button className="w-full flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container hover:text-on-surface text-xs font-medium transition-colors">
              <span className="material-symbols-outlined text-[17px]">menu_book</span>
              <span>Help & Docs</span>
            </button>*/}
            <NavLink to="/settings" className={({ isActive }) => clsx("flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors", isActive ? "text-primary bg-surface-container" : "text-on-surface-variant hover:bg-surface-container hover:text-on-surface")}>
              <span className="material-symbols-outlined text-[17px]">settings</span>
              <span>Settings</span>
            </NavLink>
          </nav>

          <div className="flex items-center gap-2.5 p-2 rounded-xl bg-surface-container-lowest border border-outline-variant/60 shadow-xs cursor-pointer hover:bg-surface-container-low transition-colors">
            <img src="https://ui-avatars.com/api/?name=Sachin+Singh&background=d95d39&color=fff" alt="Sachin Singh" className="w-8 h-8 rounded-full object-cover shrink-0 ring-1 ring-outline-variant" />
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold text-on-surface truncate">Sachin Singh</div>
            </div>
            <span className="material-symbols-outlined text-[16px] text-outline shrink-0">unfold_more</span>
          </div>
        </div>
      </div>

      {/* Modals */}
      <DataLibraryModal isOpen={isLibraryOpen} onClose={() => setIsLibraryOpen(false)} />
      <MemoryModal isOpen={isMemoryOpen} onClose={() => setIsMemoryOpen(false)} sessionId={sessionId} />
    </aside>
  );
};

export default Sidebar;
