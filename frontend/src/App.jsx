import React, { useEffect, useState } from 'react';
import SubgraphCanvas from './components/SubgraphCanvas.jsx';

const API_BASE = import.meta.env.VITE_CHRONOGRAPH_API || 'http://127.0.0.1:8000';

const SAMPLE_QUESTIONS = [
  'Why did we switch from AWS to GCP in 2023, and what were the main engineering concerns?',
  'What SOC2 security risks did Neha raise before the GCP cutover?',
  'How did Ananya resolve PostgreSQL connection exhaustion?',
  'Who led the stateless JWT and Redis auth redesign?',
];

export default function App() {
  const [health, setHealth] = useState(null);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [], timeline_buckets: [], cypher: '' });
  const [selectedMonth, setSelectedMonth] = useState('ALL');
  const [selectedCitation, setSelectedCitation] = useState(null);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Welcome to ChronoGraph (Temporal GraphRAG). Ask any timeline or engineering decision question across Slack, GitHub PRs, and Jira history.',
      citations: [],
    },
  ]);
  const [isLoading, setIsLoading] = useState(false);

  async function fetchGraphWindow(monthFilter = 'ALL', query = '') {
    const params = new URLSearchParams();
    if (query) params.set('q', query);
    if (monthFilter !== 'ALL') {
      params.set('from', `${monthFilter}-01`);
      params.set('to', `${monthFilter}-31`);
    }
    const res = await fetch(`${API_BASE}/api/graph?${params.toString()}`);
    if (res.ok) {
      setGraphData(await res.json());
    }
  }

  useEffect(() => {
    async function loadInitialState() {
      try {
        const [healthRes] = await Promise.all([
          fetch(`${API_BASE}/api/health`),
          fetchGraphWindow('ALL'),
        ]);
        if (healthRes.ok) {
          setHealth(await healthRes.json());
        }
      } catch {
        setHealth({ status: 'offline' });
      }
    }
    loadInitialState();
  }, []);

  async function handleMonthSelect(month) {
    setSelectedMonth(month);
    try {
      await fetchGraphWindow(month);
    } catch {
      // ignore transient network errors
    }
  }

  async function handleAsk(customQuery) {
    const prompt = (customQuery ?? question).trim();
    if (!prompt || isLoading) return;

    setMessages((prev) => [...prev, { role: 'user', text: prompt }]);
    if (!customQuery) setQuestion('');
    setIsLoading(true);

    try {
      const payload = { question: prompt };
      if (selectedMonth !== 'ALL') {
        payload.start_date = `${selectedMonth}-01`;
        payload.end_date = `${selectedMonth}-31`;
      }

      const res = await fetch(`${API_BASE}/api/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: data.answer || data.error || 'Unable to retrieve forensic graph.',
          citations: data.citations || [],
          cypher: data.cypher_preview || '',
        },
      ]);

      if (data.subgraph) {
        setGraphData((prev) => ({
          ...prev,
          nodes: data.subgraph.nodes || prev.nodes,
          edges: data.subgraph.edges || prev.edges,
          cypher: data.cypher_preview || prev.cypher,
        }));
      }
      if (data.citations && data.citations.length > 0) {
        setSelectedCitation(data.citations[0]);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: 'Could not reach ChronoGraph API on http://127.0.0.1:8000. Start backend/main.py and retry.',
          citations: [],
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/70 backdrop-blur px-6 py-4">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2.5">
              <span className="px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 font-mono text-xs font-bold">
                ChronoGraph
              </span>
              <h1 className="text-base font-bold tracking-tight">
                Temporal GraphRAG for Enterprise Forensics
              </h1>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Week 1–2 Temporal Graph Store, Neo4j Cypher Engine &amp; Subgraph Timeline • Slack + GitHub PRs + Jira
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span
              className={`px-3 py-1 rounded-full border font-medium ${
                health?.status === 'healthy'
                  ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                  : 'bg-amber-500/15 border-amber-500/30 text-amber-300'
              }`}
            >
              {health?.status === 'healthy'
                ? `Graph Live • ${health.nodes || 0} nodes / ${health.triples} edges`
                : 'Backend Offline'}
            </span>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Forensics Chat Panel */}
        <section className="lg:col-span-6 flex flex-col rounded-2xl border border-slate-800 bg-slate-900/60 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-800 flex flex-wrap gap-2">
            {SAMPLE_QUESTIONS.map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => handleAsk(item)}
                className="text-[11px] text-left px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-200 border border-slate-700 transition"
              >
                {item.slice(0, 48)}...
              </button>
            ))}
          </div>

          <div className="flex-1 p-4 space-y-4 overflow-y-auto max-h-[480px]">
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`p-3.5 rounded-xl text-sm ${
                  msg.role === 'user'
                    ? 'bg-cyan-950/60 border border-cyan-800/60 ml-8 text-cyan-100'
                    : 'bg-slate-950/80 border border-slate-800 mr-4 text-slate-200'
                }`}
              >
                <pre className="whitespace-pre-wrap font-sans leading-relaxed">{msg.text}</pre>
                {msg.citations && msg.citations.length > 0 && (
                  <div className="mt-3 pt-2 border-t border-slate-800 flex flex-wrap gap-1.5">
                    {msg.citations.map((cit) => (
                      <button
                        key={cit.source_id}
                        type="button"
                        onClick={() => setSelectedCitation(cit)}
                        className="px-2 py-0.5 rounded bg-indigo-500/15 hover:bg-indigo-500/30 border border-indigo-500/30 text-[11px] font-mono text-indigo-300 transition"
                      >
                        {cit.source_id} ({cit.timestamp.slice(0, 10)})
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {isLoading && <p className="text-xs text-cyan-300">Traversing temporal knowledge graph...</p>}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk();
            }}
            className="p-3 border-t border-slate-800 flex gap-2"
          >
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask why an engineering decision happened and when..."
              className="flex-1 rounded-xl bg-slate-950 border border-slate-700 px-3.5 py-2 text-sm text-slate-100 focus:outline-none focus:border-cyan-400"
            />
            <button
              type="submit"
              disabled={isLoading}
              className="px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-sm font-semibold transition"
            >
              Ask
            </button>
          </form>
        </section>

        {/* Interactive Subgraph & Timeline Panel */}
        <aside className="lg:col-span-6 rounded-2xl border border-slate-800 bg-slate-900/60 p-4 flex flex-col space-y-4">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <h2 className="text-sm font-bold text-slate-200">
                Subgraph &amp; Chronological Timeline ({graphData.nodes?.length || 0} nodes, {graphData.edges?.length || 0} edges)
              </h2>
            </div>
            <div className="flex flex-wrap gap-1.5 mb-3">
              <button
                type="button"
                onClick={() => handleMonthSelect('ALL')}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-mono border transition ${
                  selectedMonth === 'ALL'
                    ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                    : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-slate-200'
                }`}
              >
                All 2023
              </button>
              {(graphData.timeline_buckets || []).map((bucket) => (
                <button
                  key={bucket.month}
                  type="button"
                  onClick={() => handleMonthSelect(bucket.month)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-mono border transition ${
                    selectedMonth === bucket.month
                      ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                      : 'bg-slate-950 border-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {bucket.month} ({bucket.edge_count})
                </button>
              ))}
            </div>

            <SubgraphCanvas
              nodes={graphData.nodes}
              edges={graphData.edges}
              cypher={graphData.cypher}
            />
          </div>

          {selectedCitation && (
            <div className="p-3 rounded-xl bg-indigo-950/30 border border-indigo-500/30 text-xs space-y-1">
              <div className="flex items-center justify-between font-mono text-[11px] text-indigo-300">
                <span>Cited Evidence: {selectedCitation.source_id}</span>
                <span>{selectedCitation.timestamp.slice(0, 10)}</span>
              </div>
              <p className="text-slate-200 font-medium">
                {selectedCitation.author} ({selectedCitation.source_kind}) — {selectedCitation.location}
              </p>
              <p className="text-slate-300 leading-relaxed">&ldquo;{selectedCitation.content}&rdquo;</p>
            </div>
          )}
        </aside>
      </main>
    </div>
  );
}
