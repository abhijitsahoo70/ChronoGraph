import React from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Clock,
  Database,
  GitBranch,
  Network,
  SearchCode,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'intelligence', label: 'Temporal GraphRAG', icon: SearchCode, hint: 'Cypher Reasoning & Q&A' },
  { id: 'explorer', label: 'Graph Explorer', icon: Network, hint: 'Interactive React Flow' },
  { id: 'timetravel', label: 'Time Travel Diff', icon: Clock, hint: 'Snapshot Comparison' },
  { id: 'decisions', label: 'Decision Tracker', icon: GitBranch, hint: 'Proposal → Outcome' },
  { id: 'contradictions', label: 'Contradictions', icon: AlertTriangle, hint: 'Stance Conflicts' },
  { id: 'evidence', label: 'Evidence Vault', icon: Database, hint: 'Citations & Live Ingest' },
  { id: 'analytics', label: 'Analytics', icon: BarChart3, hint: 'Velocity & Contention' },
];

export default function Sidebar({ activeView, onSelectView, systemStatus, health }) {
  const origins = health?.data_origins || systemStatus?.data_origins || { demo_records: 0, live_records: 0 };

  return (
    <aside className="w-full lg:w-64 shrink-0 border-b lg:border-b-0 lg:border-r border-slate-800/80 bg-[#070d1d]/95 flex flex-col justify-between">
      <div className="p-4 space-y-5">
        <div className="flex items-center gap-3 px-1">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <Activity className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white">ChronoGraph</h1>
            <p className="text-[11px] text-cyan-400/90 font-mono">Enterprise Forensics</p>
          </div>
        </div>

        <nav className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-1 gap-1.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeView === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onSelectView(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-left transition-all border ${
                  active
                    ? 'bg-cyan-500/15 border-cyan-500/40 text-cyan-100 shadow-sm'
                    : 'bg-transparent border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-800/40'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-cyan-400' : 'text-slate-500'}`} />
                <div className="min-w-0">
                  <div className="text-xs font-semibold truncate">{item.label}</div>
                  <div className="hidden lg:block text-[10px] text-slate-500 truncate">{item.hint}</div>
                </div>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Honest Data Governance & Engine Telemetry Card */}
      <div className="p-4 border-t border-slate-800/70 space-y-2 text-[11px]">
        <div className="p-3 rounded-xl bg-slate-900/70 border border-slate-800 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Graph Backend</span>
            <span className="font-mono text-cyan-300">
              {health?.neo4j_mode === 'neo4j' ? 'Neo4j Live' : 'Embedded Cypher'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Reasoning</span>
            <span className="font-mono text-indigo-300">
              {systemStatus?.reasoning_mode === 'langchain_llm' ? 'LangChain LLM' : 'Deterministic'}
            </span>
          </div>
          <div className="flex items-center justify-between pt-1 border-t border-slate-800/80">
            <span className="text-amber-300/90">Demo: {origins.demo_records}</span>
            <span className="text-emerald-300/90">Live: {origins.live_records}</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
