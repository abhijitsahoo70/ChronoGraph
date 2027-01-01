import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';

export default function ContradictionsView({ onSelectCitation }) {
  const [report, setReport] = useState(null);
  const [statusFilter, setStatusFilter] = useState('ALL');

  useEffect(() => {
    chronographClient
      .getContradictions()
      .then((res) => setReport(res))
      .catch(() => setReport({ total_contradictions: 0, open_conflicts: 0, resolved_conflicts: 0, contradictions: [] }));
  }, []);

  const items = (report?.contradictions || []).filter((c) =>
    statusFilter === 'ALL' ? true : c.status === statusFilter
  );

  return (
    <div className="space-y-6 animate-fade-in">
      <section className="enterprise-panel p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-rose-400" />
            <span>Contradiction Detection Engine</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Automatically surfaces cross-engineer disagreements and temporal stance reversals, verifying whether later commits resolved the blocker.
          </p>
        </div>

        <div className="flex gap-1.5 text-xs">
          {[
            { id: 'ALL', label: `All (${report?.total_contradictions || 0})` },
            { id: 'open_conflict', label: `Open (${report?.open_conflicts || 0})` },
            { id: 'resolved', label: `Resolved (${report?.resolved_conflicts || 0})` },
          ].map((btn) => (
            <button
              key={btn.id}
              type="button"
              onClick={() => setStatusFilter(btn.id)}
              className={`px-3 py-1.5 rounded-xl font-semibold border transition ${
                statusFilter === btn.id
                  ? 'bg-rose-500/20 border-rose-400 text-rose-200'
                  : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
            >
              {btn.label}
            </button>
          ))}
        </div>
      </section>

      <div className="space-y-4">
        {items.map((item) => (
          <article key={item.id} className="enterprise-panel p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-xs px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-cyan-300">
                  {item.id}
                </span>
                <span className="text-xs font-bold text-white">{item.technology}</span>
                <span className="text-[11px] font-mono text-slate-400">
                  ({item.kind.replace(/_/g, ' ')})
                </span>
              </div>
              <span
                className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold border ${
                  item.status === 'resolved'
                    ? 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                    : 'bg-rose-500/15 border-rose-500/30 text-rose-300'
                }`}
              >
                {item.status === 'resolved' ? (
                  <CheckCircle2 className="w-3.5 h-3.5" />
                ) : (
                  <ShieldAlert className="w-3.5 h-3.5" />
                )}
                <span>{item.status === 'resolved' ? 'Resolved Later' : 'Open Conflict'}</span>
              </span>
            </div>

            <p className="text-xs text-slate-200">{item.summary}</p>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              {[item.statement_a, item.statement_b].map((st, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() =>
                    onSelectCitation &&
                    onSelectCitation({
                      source_id: st.source_id,
                      source_kind: 'graph_evidence',
                      author: st.author,
                      timestamp: st.timestamp,
                      location: item.technology,
                      content: st.quote,
                    })
                  }
                  className="text-left p-3 rounded-xl bg-[#060b19] hover:bg-slate-900 border border-slate-800 space-y-1 transition"
                >
                  <div className="flex items-center justify-between font-mono text-[10px]">
                    <span className={st.relation === 'ARGUED_AGAINST' ? 'text-rose-400' : 'text-emerald-400'}>
                      {st.author} • {st.relation}
                    </span>
                    <span className="text-indigo-300">
                      {st.source_id} ({st.timestamp.slice(0, 10)})
                    </span>
                  </div>
                  <p className="text-slate-300">&ldquo;{st.quote}&rdquo;</p>
                </button>
              ))}
            </div>

            {item.resolution_evidence?.length > 0 && (
              <div className="p-2.5 rounded-xl bg-emerald-950/20 border border-emerald-500/25 text-[11px] text-emerald-200">
                <span className="font-semibold">Mitigation / Resolution Evidence: </span>
                {item.resolution_evidence
                  .map((ev) => `${ev.author} [${ev.source_id}, ${ev.timestamp.slice(0, 10)}]`)
                  .join(' • ')}
              </div>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
