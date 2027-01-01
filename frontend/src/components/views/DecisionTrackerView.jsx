import React, { useEffect, useState } from 'react';
import { CheckCircle2, GitBranch, MessageSquareWarning, ThumbsUp, Wrench } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';

function StageColumn({ title, icon: Icon, accent, items, onSelectCitation }) {
  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#060b19]/90 p-3.5 space-y-2.5">
      <div className={`flex items-center justify-between text-xs font-bold ${accent}`}>
        <span className="flex items-center gap-1.5">
          <Icon className="w-3.5 h-3.5" />
          <span>{title}</span>
        </span>
        <span className="font-mono text-[11px] bg-slate-900 px-2 py-0.5 rounded">{items.length}</span>
      </div>
      {items.length === 0 ? (
        <p className="text-[11px] text-slate-500 italic">No entries recorded.</p>
      ) : (
        <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
          {items.map((item, idx) => (
            <button
              key={`${item.edge_id}-${idx}`}
              type="button"
              onClick={() =>
                onSelectCitation &&
                onSelectCitation({
                  source_id: item.source_id,
                  source_kind: item.source_kind,
                  author: item.author,
                  timestamp: item.timestamp,
                  location: item.location || item.technology,
                  content: item.quote,
                  data_origin: item.data_origin,
                })
              }
              className="w-full text-left p-2.5 rounded-lg bg-slate-900/80 hover:bg-slate-800 border border-slate-800 space-y-1 transition"
            >
              <div className="flex items-center justify-between text-[10px] font-mono text-slate-400">
                <span>{item.timestamp.slice(0, 10)}</span>
                <span className="text-indigo-300">{item.source_id}</span>
              </div>
              <div className="text-xs font-semibold text-slate-200">
                {item.author} → <span className="text-cyan-300">{item.technology}</span>
              </div>
              <p className="text-[11px] text-slate-400 line-clamp-2">&ldquo;{item.quote}&rdquo;</p>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export default function DecisionTrackerView({ onSelectCitation }) {
  const [decisions, setDecisions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    chronographClient
      .getDecisions()
      .then((res) => setDecisions(res.decisions || []))
      .catch(() => setDecisions([]))
      .finally(() => setIsLoading(false));
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      <section className="enterprise-panel p-5">
        <h2 className="text-base font-bold text-white flex items-center gap-2">
          <GitBranch className="w-4 h-4 text-cyan-400" />
          <span>Decision Evolution Tracker (Proposal → Outcome)</span>
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Traces each architectural initiative across initial proposals, supporting rationale, engineering concerns, implementation commits, and final outcome.
        </p>
      </section>

      {isLoading ? (
        <div className="enterprise-panel p-8 text-center text-xs text-slate-400">Loading decision lifecycles...</div>
      ) : (
        decisions.map((dec) => (
          <section key={dec.decision_id} className="enterprise-panel p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800/80 pb-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-cyan-500/15 border border-cyan-500/30 font-mono text-[11px] text-cyan-300">
                    {dec.decision_id}
                  </span>
                  <h3 className="text-sm font-bold text-white">{dec.title}</h3>
                </div>
                <p className="text-xs text-slate-400 mt-1">{dec.outcome_summary}</p>
              </div>
              <div className="text-right space-y-1">
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-xs font-semibold text-emerald-300">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>{dec.outcome_status}</span>
                </span>
                <div className="text-[11px] font-mono text-slate-400">
                  {dec.started_at.slice(0, 10)} → {dec.last_updated.slice(0, 10)} ({dec.event_count} events)
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-1.5 text-[11px]">
              {dec.participants.map((eng) => (
                <span key={eng} className="px-2.5 py-0.5 rounded-full bg-slate-900 border border-slate-800 text-slate-300">
                  {eng}
                </span>
              ))}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
              <StageColumn
                title="1. Initial Proposals"
                icon={GitBranch}
                accent="text-cyan-300"
                items={dec.stages.proposals}
                onSelectCitation={onSelectCitation}
              />
              <StageColumn
                title="2. Supporting Arguments"
                icon={ThumbsUp}
                accent="text-emerald-300"
                items={dec.stages.supporting_arguments}
                onSelectCitation={onSelectCitation}
              />
              <StageColumn
                title="3. Opposing Concerns"
                icon={MessageSquareWarning}
                accent="text-rose-300"
                items={dec.stages.opposing_arguments}
                onSelectCitation={onSelectCitation}
              />
              <StageColumn
                title="4. Implementation & Resolution"
                icon={Wrench}
                accent="text-violet-300"
                items={dec.stages.executions}
                onSelectCitation={onSelectCitation}
              />
            </div>
          </section>
        ))
      )}
    </div>
  );
}
