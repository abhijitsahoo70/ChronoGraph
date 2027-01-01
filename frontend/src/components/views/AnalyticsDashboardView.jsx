import React, { useEffect, useState } from 'react';
import { BarChart3, ShieldCheck, Users } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';

export default function AnalyticsDashboardView() {
  const [analytics, setAnalytics] = useState(null);
  const [audit, setAudit] = useState(null);
  const [communities, setCommunities] = useState([]);

  useEffect(() => {
    Promise.all([
      chronographClient.getAnalytics(),
      chronographClient.getAudit(),
      chronographClient.getCommunities(),
    ])
      .then(([a, au, comm]) => {
        setAnalytics(a);
        setAudit(au);
        setCommunities(comm.communities || []);
      })
      .catch(() => {});
  }, []);

  if (!analytics) {
    return (
      <div className="enterprise-panel p-8 text-center text-xs text-slate-400">
        Computing historical graph analytics...
      </div>
    );
  }

  const maxEdges = Math.max(1, ...(analytics.monthly_velocity || []).map((m) => m.edges));
  const maxContention = Math.max(1, ...(analytics.technology_contention || []).map((t) => t.contention_score));

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="enterprise-panel p-4">
          <p className="text-[11px] text-slate-400">Total Indexed Artifacts</p>
          <p className="text-2xl font-extrabold text-white mt-1">{analytics.overview.total_records}</p>
          <p className="text-[10px] font-mono text-slate-400 mt-1">
            Demo: {analytics.overview.demo_records} • Live: {analytics.overview.live_records}
          </p>
        </div>
        <div className="enterprise-panel p-4">
          <p className="text-[11px] text-slate-400">Knowledge Graph Topology</p>
          <p className="text-2xl font-extrabold text-cyan-300 mt-1">
            {analytics.overview.total_nodes}N / {analytics.overview.total_edges}E
          </p>
          <p className="text-[10px] font-mono text-slate-400 mt-1">
            {analytics.overview.date_range?.start} → {analytics.overview.date_range?.end}
          </p>
        </div>
        <div className="enterprise-panel p-4 border-emerald-500/30">
          <p className="text-[11px] text-slate-400">Extraction Grounding</p>
          <p className="text-2xl font-extrabold text-emerald-300 mt-1">
            {audit?.grounding?.grounding_precision_pct ?? 100}%
          </p>
          <p className="text-[10px] font-mono text-slate-400 mt-1">
            Hallucinated edges: {audit?.grounding?.hallucinated_triples ?? 0}
          </p>
        </div>
        <div className="enterprise-panel p-4">
          <p className="text-[11px] text-slate-400">Monthly Debate Clusters</p>
          <p className="text-2xl font-extrabold text-indigo-300 mt-1">{communities.length}</p>
          <p className="text-[10px] font-mono text-slate-400 mt-1">Community summaries ready</p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Monthly Temporal Velocity */}
        <section className="xl:col-span-6 enterprise-panel p-5 space-y-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-cyan-400" />
            <span>Chronological Graph Velocity (Monthly Edges &amp; Concerns)</span>
          </h3>
          <div className="space-y-2.5">
            {analytics.monthly_velocity.map((m) => (
              <div key={m.month} className="space-y-1 text-xs">
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span className="text-slate-300">{m.month}</span>
                  <span className="text-slate-400">
                    {m.edges} edges • {m.concerns} concerns (S:{m.slack} PR:{m.github_pr} J:{m.jira})
                  </span>
                </div>
                <div className="w-full h-2.5 rounded-full bg-slate-900 overflow-hidden flex">
                  <div
                    className="h-full bg-gradient-to-r from-cyan-500 to-indigo-500"
                    style={{ width: `${Math.round((m.edges / maxEdges) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Technology Contention Scores */}
        <section className="xl:col-span-6 enterprise-panel p-5 space-y-4">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-rose-400" />
            <span>Technology Contention &amp; Debate Intensity</span>
          </h3>
          <div className="space-y-2.5">
            {analytics.technology_contention.slice(0, 7).map((tech) => (
              <div key={tech.technology} className="space-y-1 text-xs">
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span className="text-slate-200 font-semibold">{tech.technology}</span>
                  <span className="text-slate-400">
                    Score {tech.contention_score} (+{tech.advocated} / -{tech.concerns} / {tech.commits} PR)
                  </span>
                </div>
                <div className="w-full h-2.5 rounded-full bg-slate-900 overflow-hidden">
                  <div
                    className={`h-full ${
                      tech.concerns > 0
                        ? 'bg-gradient-to-r from-amber-500 to-rose-500'
                        : 'bg-gradient-to-r from-emerald-500 to-cyan-500'
                    }`}
                    style={{ width: `${Math.round((tech.contention_score / maxContention) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      {/* Engineer Graph Participation Table & Monthly Community Summaries */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <section className="xl:col-span-6 enterprise-panel p-5 space-y-3 overflow-x-auto">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Users className="w-4 h-4 text-emerald-400" />
            <span>Engineer Participation Matrix</span>
          </h3>
          <table className="w-full text-left text-xs">
            <thead className="text-[11px] font-mono text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Engineer</th>
                <th className="py-2">Edges</th>
                <th className="py-2">Advocated</th>
                <th className="py-2">Concerns</th>
                <th className="py-2">Commits</th>
                <th className="py-2">Resolved</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              {analytics.engineer_metrics.map((eng) => (
                <tr key={eng.engineer}>
                  <td className="py-2 font-semibold text-white">{eng.engineer}</td>
                  <td className="py-2 font-mono text-cyan-300">{eng.total_edges}</td>
                  <td className="py-2 font-mono text-emerald-300">{eng.advocated}</td>
                  <td className="py-2 font-mono text-rose-300">{eng.concerns}</td>
                  <td className="py-2 font-mono text-indigo-300">{eng.commits}</td>
                  <td className="py-2 font-mono text-violet-300">{eng.resolved}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <section className="xl:col-span-6 enterprise-panel p-5 space-y-3 max-h-80 overflow-y-auto">
          <h3 className="text-sm font-bold text-white">Monthly Community Summaries</h3>
          {communities.map((comm) => (
            <div key={comm.month} className="p-3 rounded-xl bg-[#060b19] border border-slate-800 space-y-1">
              <div className="flex items-center justify-between text-xs font-mono text-cyan-300">
                <span>{comm.label}</span>
                <span>{comm.event_count} events</span>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{comm.summary}</p>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
