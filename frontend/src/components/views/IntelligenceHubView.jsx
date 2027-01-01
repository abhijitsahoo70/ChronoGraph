import React, { useRef, useState } from 'react';
import { AlertTriangle, Cpu, FileSearch, Play, RotateCcw, Sparkles } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';
import TemporalGraphFlow from '../graph/TemporalGraphFlow.jsx';

const FORENSIC_INVESTIGATIONS = [
  'Why did we switch from AWS to GCP in 2023, and what were the main engineering concerns?',
  'What concerns did Neha raise about that?',
  'What happened in May 2023 before the production cutover?',
  'How did Ananya resolve PostgreSQL connection exhaustion?',
];

export default function IntelligenceHubView({
  initialGraph,
  onSelectCitation,
  onOpenEvidenceVault,
}) {
  const sessionIdRef = useRef(`cg-intel-${Math.random().toString(36).slice(2, 9)}`);
  const [question, setQuestion] = useState('');
  const [windowStart, setWindowStart] = useState('');
  const [windowEnd, setWindowEnd] = useState('');
  const [investigation, setInvestigation] = useState(null);
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  async function runInvestigation(promptOverride) {
    const prompt = (promptOverride ?? question).trim();
    if (!prompt || isLoading) return;
    if (!promptOverride) setQuestion('');
    setIsLoading(true);
    setError('');

    try {
      const payload = {
        question: prompt,
        session_id: sessionIdRef.current,
      };
      if (windowStart) payload.start_date = windowStart;
      if (windowEnd) payload.end_date = windowEnd;

      const result = await chronographClient.askQuestion(payload);
      setInvestigation(result);
      setHistory((prev) => [{ question: prompt, result }, ...prev]);
      if (result.citations?.length > 0 && onSelectCitation) {
        onSelectCitation(result.citations[0]);
      }
    } catch (err) {
      setError(err.message || 'Failed to query Temporal GraphRAG API');
    } finally {
      setIsLoading(false);
    }
  }

  async function handleResetSession() {
    setInvestigation(null);
    setHistory([]);
    try {
      await chronographClient.resetChat(sessionIdRef.current);
    } catch {
      // ignore offline reset error
    }
  }

  const activeGraph = investigation?.subgraph || initialGraph || { nodes: [], edges: [] };
  const activeCypher = investigation?.cypher_preview || initialGraph?.cypher || '';

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Query Bar Panel */}
      <section className="enterprise-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-400" />
              <span>Temporal GraphRAG Forensic Investigation</span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Ask chronological or follow-up questions grounded in extracted Slack, GitHub PR, and Jira evidence.
            </p>
          </div>
          <button
            type="button"
            onClick={handleResetSession}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-700 bg-slate-900 text-xs text-slate-300 hover:text-white transition"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset Memory</span>
          </button>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            runInvestigation();
          }}
          className="grid grid-cols-1 lg:grid-cols-12 gap-3"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Investigate architecture shifts, blockers, or follow up ('What concerns did Neha raise about that?')..."
            className="lg:col-span-7 rounded-xl bg-[#060b19] border border-slate-700/80 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-cyan-400"
          />
          <input
            type="date"
            value={windowStart}
            onChange={(e) => setWindowStart(e.target.value)}
            aria-label="Start date"
            className="lg:col-span-2 rounded-xl bg-[#060b19] border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-400"
          />
          <input
            type="date"
            value={windowEnd}
            onChange={(e) => setWindowEnd(e.target.value)}
            aria-label="End date"
            className="lg:col-span-2 rounded-xl bg-[#060b19] border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-400"
          />
          <button
            type="submit"
            disabled={isLoading}
            className="lg:col-span-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 px-4 py-2.5 text-xs font-bold text-white transition"
          >
            <Play className="w-3.5 h-3.5" />
            <span>{isLoading ? '...' : 'Run'}</span>
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {FORENSIC_INVESTIGATIONS.map((sample) => (
            <button
              key={sample}
              type="button"
              onClick={() => runInvestigation(sample)}
              className="text-[11px] px-3 py-1.5 rounded-xl bg-slate-900/90 hover:bg-slate-800 border border-slate-800 text-cyan-200 transition text-left"
            >
              {sample}
            </button>
          ))}
        </div>

        {error && <p className="text-xs text-rose-400 font-mono">{error}</p>}
      </section>

      {/* Main Split Workspace: Synthesis + Reasoning Trace on Left, Live Subgraph on Right */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <section className="xl:col-span-6 enterprise-panel p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <FileSearch className="w-4 h-4 text-cyan-400" />
              <span>Chronological Forensic Synthesis</span>
            </h3>
            {investigation && (
              <div className="flex flex-wrap gap-1.5 text-[10px] font-mono">
                <span className="px-2 py-0.5 rounded bg-indigo-500/15 border border-indigo-500/30 text-indigo-300">
                  Mode: {investigation.reasoning_mode}
                </span>
                <span className="px-2 py-0.5 rounded bg-cyan-500/15 border border-cyan-500/30 text-cyan-300">
                  Intent: {investigation.route_plan?.intent}
                </span>
              </div>
            )}
          </div>

          {!investigation ? (
            <div className="py-10 text-center space-y-2 text-slate-400 text-xs">
              <p>Select a preset forensic query above or run your own historical investigation.</p>
              <p className="text-slate-500">
                Follow-up questions preserve prior graph entities automatically across turns.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {investigation.followup_context && (
                <div className="px-3 py-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200">
                  Follow-up Context Active: carrying entities{' '}
                  <span className="font-mono font-semibold">
                    {investigation.followup_context.carried_entities?.join(', ')}
                  </span>
                </div>
              )}

              <div className="p-4 rounded-xl bg-[#060b19] border border-slate-800 text-xs text-slate-200 leading-relaxed whitespace-pre-wrap">
                {investigation.answer}
              </div>

              {/* Reasoning Pipeline Trace */}
              {investigation.reasoning_steps?.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-[11px] font-semibold text-slate-400 flex items-center gap-1.5">
                    <Cpu className="w-3.5 h-3.5 text-indigo-400" />
                    <span>GraphRAG Execution Trace</span>
                  </div>
                  <div className="space-y-1">
                    {investigation.reasoning_steps.map((step, idx) => (
                      <div
                        key={idx}
                        className="text-[11px] font-mono text-slate-300 px-3 py-1.5 rounded-lg bg-slate-900/70 border border-slate-800/80"
                      >
                        {idx + 1}. {step}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Contradictions Surfaced */}
              {investigation.contradictions?.length > 0 && (
                <div className="p-3 rounded-xl bg-rose-950/20 border border-rose-500/30 space-y-1.5">
                  <div className="text-xs font-semibold text-rose-300 flex items-center gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>Contradictions Detected in Subgraph ({investigation.contradictions.length})</span>
                  </div>
                  {investigation.contradictions.slice(0, 3).map((c) => (
                    <p key={c.id} className="text-[11px] text-slate-300">
                      <span className="font-mono text-rose-300">[{c.id}]</span> {c.summary}
                    </p>
                  ))}
                </div>
              )}

              {/* Evidence Citations */}
              {investigation.citations?.length > 0 && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span>Primary Evidence Citations ({investigation.citations.length})</span>
                    {onOpenEvidenceVault && (
                      <button
                        type="button"
                        onClick={onOpenEvidenceVault}
                        className="text-cyan-400 hover:text-cyan-300 font-semibold"
                      >
                        Open Evidence Vault →
                      </button>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {investigation.citations.map((cit) => (
                      <button
                        key={cit.source_id}
                        type="button"
                        onClick={() => onSelectCitation && onSelectCitation(cit)}
                        className="px-2.5 py-1 rounded-lg bg-indigo-500/15 hover:bg-indigo-500/30 border border-indigo-500/30 text-[11px] font-mono text-indigo-200 transition"
                      >
                        {cit.source_id} • {cit.timestamp.slice(0, 10)} ({cit.data_origin === 'live_ingested' ? 'LIVE' : 'DEMO'})
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {history.length > 1 && (
            <div className="pt-3 border-t border-slate-800/80 space-y-1.5">
              <p className="text-[11px] font-semibold text-slate-400">Prior Investigation Turns</p>
              {history.slice(1, 4).map((item, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => setInvestigation(item.result)}
                  className="w-full text-left px-3 py-1.5 rounded-lg bg-slate-900/60 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 truncate"
                >
                  ↺ {item.question}
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="xl:col-span-6 enterprise-panel p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white">
              Retrieved Subgraph ({activeGraph.nodes?.length || 0} nodes, {activeGraph.edges?.length || 0} edges)
            </h3>
            <span className="text-[11px] font-mono text-slate-400">React Flow Canvas</span>
          </div>
          <TemporalGraphFlow
            nodes={activeGraph.nodes || []}
            edges={activeGraph.edges || []}
            cypher={activeCypher}
            heightClass="h-[440px]"
          />
        </section>
      </div>
    </div>
  );
}
