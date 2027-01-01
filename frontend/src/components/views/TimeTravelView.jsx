import React, { useEffect, useState } from 'react';
import { ArrowRightLeft, Clock, GitCompare } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';
import TemporalGraphFlow from '../graph/TemporalGraphFlow.jsx';

export default function TimeTravelView({ onSelectCitation }) {
  const [dateA, setDateA] = useState('2023-03-31');
  const [dateB, setDateB] = useState('2023-06-30');
  const [comparison, setComparison] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  async function loadComparison(a = dateA, b = dateB) {
    setIsLoading(true);
    setError('');
    try {
      const data = await chronographClient.getTimeTravel(a, b);
      setComparison(data);
    } catch (err) {
      setError(err.message || 'Failed to compare graph snapshots');
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    loadComparison('2023-03-31', '2023-06-30');
  }, []);

  const diff = comparison?.diff || {};
  const addedNodeIds = (diff.added_nodes || []).map((n) => n.id);
  const removedNodeIds = (diff.removed_nodes || []).map((n) => n.id);

  return (
    <div className="space-y-6 animate-fade-in">
      <section className="enterprise-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Clock className="w-4 h-4 text-cyan-400" />
              <span>Time Travel Investigation — Snapshot Comparison</span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Select two historical dates to compute exact structural graph changes, new entities, and stance shifts.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setDateA('2023-02-28');
                setDateB('2023-05-31');
                loadComparison('2023-02-28', '2023-05-31');
              }}
              className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] font-mono text-cyan-300 hover:bg-slate-800"
            >
              Feb vs May (SOC2 Fix)
            </button>
            <button
              type="button"
              onClick={() => {
                setDateA('2023-03-31');
                setDateB('2023-06-30');
                loadComparison('2023-03-31', '2023-06-30');
              }}
              className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] font-mono text-cyan-300 hover:bg-slate-800"
            >
              Q1 vs Q2 (Cutover)
            </button>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadComparison();
          }}
          className="grid grid-cols-1 sm:grid-cols-12 gap-3 items-end"
        >
          <div className="sm:col-span-5">
            <label className="block text-[11px] font-mono text-slate-400 mb-1">Baseline Snapshot (Date A)</label>
            <input
              type="date"
              value={dateA}
              onChange={(e) => setDateA(e.target.value)}
              className="w-full rounded-xl bg-[#060b19] border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-400"
            />
          </div>
          <div className="sm:col-span-5">
            <label className="block text-[11px] font-mono text-slate-400 mb-1">Target Snapshot (Date B)</label>
            <input
              type="date"
              value={dateB}
              onChange={(e) => setDateB(e.target.value)}
              className="w-full rounded-xl bg-[#060b19] border border-slate-700 px-3 py-2 text-xs font-mono text-slate-100 focus:outline-none focus:border-cyan-400"
            />
          </div>
          <div className="sm:col-span-2">
            <button
              type="submit"
              disabled={isLoading}
              className="w-full inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 px-4 py-2 text-xs font-bold text-white transition"
            >
              <GitCompare className="w-3.5 h-3.5" />
              <span>{isLoading ? '...' : 'Compare'}</span>
            </button>
          </div>
        </form>

        {error && <p className="text-xs text-rose-400 font-mono">{error}</p>}
      </section>

      {comparison && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="enterprise-panel p-4">
              <p className="text-[11px] text-slate-400">Baseline ({comparison.date_a})</p>
              <p className="text-xl font-bold text-slate-100 font-mono mt-1">
                {comparison.snapshot_a.node_count}N / {comparison.snapshot_a.edge_count}E
              </p>
            </div>
            <div className="enterprise-panel p-4">
              <p className="text-[11px] text-slate-400">Target ({comparison.date_b})</p>
              <p className="text-xl font-bold text-cyan-300 font-mono mt-1">
                {comparison.snapshot_b.node_count}N / {comparison.snapshot_b.edge_count}E
              </p>
            </div>
            <div className="enterprise-panel p-4 border-emerald-500/30">
              <p className="text-[11px] text-slate-400">Graph Growth Delta</p>
              <p className="text-xl font-bold text-emerald-300 font-mono mt-1">
                +{diff.added_nodes?.length || 0} Nodes / +{diff.added_edges?.length || 0} Edges
              </p>
            </div>
            <div className="enterprise-panel p-4 border-amber-500/30">
              <p className="text-[11px] text-slate-400">Temporal Stance Shifts</p>
              <p className="text-xl font-bold text-amber-300 font-mono mt-1">
                {diff.stance_shifts?.length || 0} Detected
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
            <section className="xl:col-span-7 enterprise-panel p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">
                  Target Graph Overlay (Green Ring = New Entities Since {comparison.date_a})
                </h3>
              </div>
              <TemporalGraphFlow
                nodes={comparison.snapshot_b.nodes}
                edges={comparison.snapshot_b.edges}
                addedNodeIds={addedNodeIds}
                removedNodeIds={removedNodeIds}
                cypher={comparison.cypher_comparison}
                heightClass="h-[430px]"
              />
            </section>

            <section className="xl:col-span-5 enterprise-panel p-5 space-y-4 overflow-y-auto max-h-[540px]">
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-2 mb-2">
                  <ArrowRightLeft className="w-4 h-4 text-amber-400" />
                  <span>Stance Shifts &amp; Newly Introduced Edges</span>
                </h3>
                {diff.stance_shifts?.length > 0 ? (
                  <div className="space-y-2 mb-4">
                    {diff.stance_shifts.slice(0, 6).map((shift, idx) => (
                      <div key={idx} className="p-3 rounded-xl bg-amber-950/20 border border-amber-500/30 text-xs space-y-1">
                        <div className="font-semibold text-amber-200">
                          {shift.engineer_or_entity} on {shift.technology}
                        </div>
                        <div className="font-mono text-[11px] text-slate-300">
                          {shift.from_relation} ({shift.from_date}) → <span className="text-emerald-300">{shift.to_relation}</span> ({shift.to_date})
                        </div>
                        <p className="text-[11px] text-slate-400">&ldquo;{shift.evidence_quote}&rdquo;</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 mb-4">No stance reversals between these two dates.</p>
                )}
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold text-slate-300">
                  Edges Added in Window ({diff.added_edges?.length || 0})
                </p>
                {(diff.added_edges || []).map((edge) => (
                  <button
                    key={edge.id}
                    type="button"
                    onClick={() =>
                      onSelectCitation &&
                      onSelectCitation({
                        source_id: edge.source_id,
                        source_kind: edge.source_kind,
                        author: edge.source,
                        timestamp: edge.timestamp,
                        location: edge.target,
                        content: edge.quote,
                        data_origin: edge.data_origin,
                      })
                    }
                    className="w-full text-left p-2.5 rounded-xl bg-[#060b19] hover:bg-slate-900 border border-slate-800 text-xs space-y-0.5 transition"
                  >
                    <div className="flex items-center justify-between font-mono text-[10px] text-cyan-400">
                      <span>{edge.timestamp.slice(0, 10)}</span>
                      <span>{edge.source_id}</span>
                    </div>
                    <div className="text-slate-200 font-medium">
                      {edge.source} -[{edge.relation}]-&gt; {edge.target}
                    </div>
                  </button>
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
