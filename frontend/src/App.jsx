import React, { useEffect, useState } from 'react';
import { chronographClient } from './api/chronographClient';
import Sidebar from './components/layout/Sidebar.jsx';
import AnalyticsDashboardView from './components/views/AnalyticsDashboardView.jsx';
import ContradictionsView from './components/views/ContradictionsView.jsx';
import DecisionTrackerView from './components/views/DecisionTrackerView.jsx';
import EvidenceVaultView from './components/views/EvidenceVaultView.jsx';
import GraphExplorerView from './components/views/GraphExplorerView.jsx';
import IntelligenceHubView from './components/views/IntelligenceHubView.jsx';
import TimeTravelView from './components/views/TimeTravelView.jsx';

export default function App() {
  const [activeView, setActiveView] = useState('intelligence');
  const [health, setHealth] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [], timeline_buckets: [], cypher: '' });
  const [selectedCitation, setSelectedCitation] = useState(null);

  async function refreshAll() {
    try {
      const [h, s, g] = await Promise.all([
        chronographClient.getHealth(),
        chronographClient.getSystemStatus(),
        chronographClient.getGraph(),
      ]);
      setHealth(h);
      setSystemStatus(s);
      setGraphData(g);
    } catch {
      setHealth({ status: 'offline' });
    }
  }

  async function handleRefreshGraph(filters) {
    try {
      const g = await chronographClient.getGraph(filters);
      setGraphData(g);
    } catch {
      // ignore transient network errors
    }
  }

  useEffect(() => {
    refreshAll();
  }, []);

  return (
    <div className="min-h-screen flex flex-col lg:flex-row text-slate-100">
      <Sidebar
        activeView={activeView}
        onSelectView={setActiveView}
        systemStatus={systemStatus}
        health={health}
      />

      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 space-y-6 overflow-y-auto">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
          <div>
            <h2 className="text-lg font-extrabold tracking-tight text-white">
              Enterprise Historical Intelligence Platform
            </h2>
            <p className="text-xs text-slate-400">
              Temporal GraphRAG Forensics • Neo4j Cypher &amp; React Flow Graph Architecture
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span
              className={`px-3 py-1 rounded-full border font-mono ${
                health?.status === 'healthy'
                  ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                  : 'bg-rose-500/15 border-rose-500/30 text-rose-300'
              }`}
            >
              {health?.status === 'healthy'
                ? `API Online • ${health.nodes} Nodes / ${health.triples} Edges`
                : 'Backend Offline'}
            </span>
          </div>
        </header>

        {activeView === 'intelligence' && (
          <IntelligenceHubView
            initialGraph={graphData}
            onSelectCitation={(cit) => setSelectedCitation(cit)}
            onOpenEvidenceVault={() => setActiveView('evidence')}
          />
        )}

        {activeView === 'explorer' && (
          <GraphExplorerView graphData={graphData} onRefreshGraph={handleRefreshGraph} />
        )}

        {activeView === 'timetravel' && (
          <TimeTravelView onSelectCitation={(cit) => setSelectedCitation(cit)} />
        )}

        {activeView === 'decisions' && (
          <DecisionTrackerView onSelectCitation={(cit) => setSelectedCitation(cit)} />
        )}

        {activeView === 'contradictions' && (
          <ContradictionsView onSelectCitation={(cit) => setSelectedCitation(cit)} />
        )}

        {activeView === 'evidence' && (
          <EvidenceVaultView
            onDataMutated={refreshAll}
            onSelectCitation={(cit) => setSelectedCitation(cit)}
          />
        )}

        {activeView === 'analytics' && <AnalyticsDashboardView />}

        {selectedCitation && (
          <div className="enterprise-panel p-4 border-indigo-500/30 space-y-1">
            <div className="flex items-center justify-between text-[11px] font-mono text-indigo-300">
              <span>
                Active Evidence Reference: {selectedCitation.source_id} ({selectedCitation.source_kind})
              </span>
              <div className="flex items-center gap-3">
                <span>
                  {selectedCitation.timestamp} • Origin: {selectedCitation.data_origin || 'demo'}
                </span>
                <button
                  type="button"
                  onClick={() => setSelectedCitation(null)}
                  className="text-slate-400 hover:text-white"
                >
                  ✕
                </button>
              </div>
            </div>
            <p className="text-xs text-slate-200 font-semibold">
              {selectedCitation.author} — {selectedCitation.location}
            </p>
            <p className="text-xs text-slate-300">&ldquo;{selectedCitation.content}&rdquo;</p>
          </div>
        )}
      </main>
    </div>
  );
}
