import React, { useMemo, useState } from 'react';
import { Filter, Network, Search } from 'lucide-react';
import { chronographClient } from '../../api/chronographClient';
import TemporalGraphFlow from '../graph/TemporalGraphFlow.jsx';

const RELATION_OPTIONS = [
  'ALL',
  'ADVOCATED_FOR',
  'ARGUED_AGAINST',
  'COMMITTED_CODE',
  'RESOLVED',
  'MIGRATED_TO',
];

export default function GraphExplorerView({ graphData, onRefreshGraph }) {
  const [searchQuery, setSearchQuery] = useState('');
  const [relationFilter, setRelationFilter] = useState('ALL');
  const [selectedMonth, setSelectedMonth] = useState('ALL');
  const [inspectedEdge, setInspectedEdge] = useState(null);

  async function handleMonthChange(month) {
    setSelectedMonth(month);
    if (!onRefreshGraph) return;
    if (month === 'ALL') {
      await onRefreshGraph({ q: searchQuery });
    } else {
      await onRefreshGraph({ q: searchQuery, from: `${month}-01`, to: `${month}-31` });
    }
  }

  async function handleSearchSubmit(e) {
    e.preventDefault();
    if (!onRefreshGraph) return;
    await onRefreshGraph({
      q: searchQuery,
      from: selectedMonth === 'ALL' ? '' : `${selectedMonth}-01`,
      to: selectedMonth === 'ALL' ? '' : `${selectedMonth}-31`,
    });
  }

  const filteredEdges = useMemo(() => {
    const edges = graphData?.edges || [];
    if (relationFilter === 'ALL') return edges;
    return edges.filter((e) => e.relation === relationFilter);
  }, [graphData, relationFilter]);

  const filteredNodes = useMemo(() => {
    if (relationFilter === 'ALL') return graphData?.nodes || [];
    const activeIds = new Set();
    filteredEdges.forEach((e) => {
      activeIds.add(e.source);
      activeIds.add(e.target);
    });
    return (graphData?.nodes || []).filter((n) => activeIds.has(n.id));
  }, [graphData, filteredEdges, relationFilter]);

  return (
    <div className="space-y-5 animate-fade-in">
      <section className="enterprise-panel p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <Network className="w-4 h-4 text-cyan-400" />
              <span>Interactive Temporal Knowledge Graph Explorer</span>
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Drag nodes, zoom/pan with React Flow controls, filter by month or relation stance, and click edges for citations.
            </p>
          </div>
          <div className="text-xs font-mono text-cyan-300 bg-cyan-500/10 border border-cyan-500/30 px-3 py-1 rounded-full">
            Showing {filteredNodes.length} nodes • {filteredEdges.length} edges
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 flex-1 min-w-[240px]">
            <div className="relative flex-1">
              <Search className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter graph by entity, technology, or keyword (e.g. KMS, GKE, JWT)..."
                className="w-full pl-9 pr-3 py-2 rounded-xl bg-[#060b19] border border-slate-700/80 text-xs text-slate-100 focus:outline-none focus:border-cyan-400"
              />
            </div>
            <button
              type="submit"
              className="px-3.5 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-xs font-semibold text-white transition"
            >
              Filter
            </button>
          </form>

          <div className="flex items-center gap-2">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={relationFilter}
              onChange={(e) => setRelationFilter(e.target.value)}
              className="rounded-xl bg-[#060b19] border border-slate-700/80 px-3 py-2 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-400"
            >
              {RELATION_OPTIONS.map((rel) => (
                <option key={rel} value={rel}>
                  {rel}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => handleMonthChange('ALL')}
            className={`px-2.5 py-1 rounded-lg text-[11px] font-mono border transition ${
              selectedMonth === 'ALL'
                ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                : 'bg-[#060b19] border-slate-800 text-slate-400 hover:text-slate-200'
            }`}
          >
            All Timeline
          </button>
          {(graphData?.timeline_buckets || []).map((bucket) => (
            <button
              key={bucket.month}
              type="button"
              onClick={() => handleMonthChange(bucket.month)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-mono border transition ${
                selectedMonth === bucket.month
                  ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                  : 'bg-[#060b19] border-slate-800 text-slate-400 hover:text-slate-200'
              }`}
            >
              {bucket.month} ({bucket.edge_count})
            </button>
          ))}
        </div>

        <TemporalGraphFlow
          nodes={filteredNodes}
          edges={filteredEdges}
          cypher={graphData?.cypher}
          heightClass="h-[520px]"
          onSelectEdge={(edge) => setInspectedEdge(edge)}
        />

        {inspectedEdge && (
          <div className="p-3.5 rounded-xl bg-indigo-950/30 border border-indigo-500/30 text-xs space-y-1">
            <div className="flex items-center justify-between font-mono text-[11px] text-indigo-300">
              <span>
                Edge: {inspectedEdge.source} -[{inspectedEdge.relation}]-&gt; {inspectedEdge.target}
              </span>
              <span>
                {inspectedEdge.source_id} • {inspectedEdge.timestamp}
              </span>
            </div>
            <p className="text-slate-200">&ldquo;{inspectedEdge.quote}&rdquo;</p>
          </div>
        )}
      </section>
    </div>
  );
}
