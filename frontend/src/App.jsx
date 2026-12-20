import React, { useEffect, useState } from 'react';

const API_BASE = import.meta.env.VITE_CHRONOGRAPH_API || 'http://127.0.0.1:8000';

const SAMPLE_QUESTIONS = [
  'Why did we switch from AWS to GCP in 2023, and what were the main engineering concerns?',
  'What SOC2 security risks did Neha raise before the GCP cutover?',
  'How did Ananya resolve PostgreSQL connection exhaustion?',
  'Who led the stateless JWT and Redis auth redesign?',
];

export default function App() {
  const [health, setHealth] = useState(null);
  const [triples, setTriples] = useState([]);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Welcome to ChronoGraph (Temporal GraphRAG). Ask any timeline or engineering decision question across Slack, GitHub PRs, and Jira history.',
      citations: [],
    },
  ]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    async function loadGraphStats() {
      try {
        const [healthRes, triplesRes] = await Promise.all([
          fetch(`${API_BASE}/api/health`),
          fetch(`${API_BASE}/api/triples`),
        ]);
        if (healthRes.ok) {
          setHealth(await healthRes.json());
        }
        if (triplesRes.ok) {
          const data = await triplesRes.json();
          setTriples(data.triples || []);
        }
      } catch {
        setHealth({ status: 'offline' });
      }
    }
    loadGraphStats();
  }, []);

  async function handleAsk(customQuery) {
    const prompt = (customQuery ?? question).trim();
    if (!prompt || isLoading) return;

    setMessages((prev) => [...prev, { role: 'user', text: prompt }]);
    if (!customQuery) setQuestion('');
    setIsLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: prompt }),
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
        <div className="max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-3">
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
              Week 1 Ingestion &amp; Extraction Explorer • Slack + GitHub PRs + Jira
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
                ? `API Live • ${health.records} sources / ${health.triples} triples`
                : 'Backend Offline'}
            </span>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Forensics Chat Panel */}
        <section className="lg:col-span-7 flex flex-col rounded-2xl border border-slate-800 bg-slate-900/60 overflow-hidden">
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

          <div className="flex-1 p-4 space-y-4 overflow-y-auto max-h-[520px]">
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
                      <span
                        key={cit.source_id}
                        title={cit.content}
                        className="px-2 py-0.5 rounded bg-indigo-500/15 border border-indigo-500/30 text-[11px] font-mono text-indigo-300"
                      >
                        {cit.source_id} ({cit.timestamp.slice(0, 10)})
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {isLoading && <p className="text-xs text-cyan-300">Querying temporal graph...</p>}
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

        {/* Temporal Triples Stream */}
        <aside className="lg:col-span-5 rounded-2xl border border-slate-800 bg-slate-900/60 p-4 flex flex-col">
          <h2 className="text-sm font-bold text-slate-200 mb-1">
            Extracted Temporal Triples ({triples.length})
          </h2>
          <p className="text-xs text-slate-400 mb-3">
            Chronologically sorted (Entity)-[RELATION &#123;timestamp&#125;]-&gt;(Entity) stream
          </p>
          <div className="space-y-2 overflow-y-auto max-h-[540px] pr-1">
            {triples.slice(0, 25).map((t, i) => (
              <div
                key={`${t.source_id}-${i}`}
                className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800 text-xs space-y-1"
              >
                <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
                  <span>{t.timestamp.slice(0, 10)}</span>
                  <span className="text-cyan-400">{t.source_id}</span>
                </div>
                <div className="font-medium text-slate-200">
                  <span className="text-emerald-300">{t.source}</span>{' '}
                  <span className="text-amber-300 font-mono text-[11px]">-[{t.relation}]-&gt;</span>{' '}
                  <span className="text-indigo-300">{t.target}</span>
                </div>
              </div>
            ))}
          </div>
        </aside>
      </main>
    </div>
  );
}
