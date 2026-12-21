import React, { useMemo, useState } from 'react';

const RELATION_COLORS = {
  ADVOCATED_FOR: '#10b981',
  ARGUED_AGAINST: '#f43f5e',
  COMMITTED_CODE: '#06b6d4',
  RESOLVED: '#8b5cf6',
  MIGRATED_TO: '#f59e0b',
};

export default function SubgraphCanvas({ nodes = [], edges = [], cypher = '' }) {
  const [selectedNode, setSelectedNode] = useState(null);

  const layout = useMemo(() => {
    const width = 520;
    const height = 290;
    const cx = width / 2;
    const cy = height / 2;
    const radius = Math.min(cx, cy) - 52;

    const positioned = {};
    const displayNodes = nodes.slice(0, 14);
    displayNodes.forEach((node, index) => {
      const angle = (2 * Math.PI * index) / Math.max(1, displayNodes.length) - Math.PI / 2;
      positioned[node.id] = {
        ...node,
        x: cx + radius * Math.cos(angle),
        y: cy + radius * Math.sin(angle),
      };
    });
    return { width, height, positioned, displayNodes };
  }, [nodes]);

  const visibleEdges = useMemo(
    () =>
      edges
        .filter((e) => layout.positioned[e.source] && layout.positioned[e.target])
        .slice(0, 24),
    [edges, layout.positioned]
  );

  return (
    <div className="space-y-3">
      <div className="relative rounded-xl border border-slate-800 bg-slate-950/80 overflow-hidden">
        <svg viewBox={`0 0 ${layout.width} ${layout.height}`} className="w-full h-64 select-none">
          <defs>
            <marker id="arrow" markerWidth="8" markerHeight="8" refX="16" refY="3" orient="auto">
              <path d="M0,0 L0,6 L6,3 z" fill="#64748b" />
            </marker>
          </defs>

          {visibleEdges.map((edge) => {
            const from = layout.positioned[edge.source];
            const to = layout.positioned[edge.target];
            const stroke = RELATION_COLORS[edge.relation] || '#38bdf8';
            const highlighted =
              !selectedNode ||
              edge.source === selectedNode ||
              edge.target === selectedNode;
            return (
              <g key={edge.id} opacity={highlighted ? 0.9 : 0.2}>
                <line
                  x1={from.x}
                  y1={from.y}
                  x2={to.x}
                  y2={to.y}
                  stroke={stroke}
                  strokeWidth={1.6}
                  markerEnd="url(#arrow)"
                />
              </g>
            );
          })}

          {layout.displayNodes.map((node) => {
            const pos = layout.positioned[node.id];
            const isEngineer = node.type === 'Engineer';
            const isSelected = selectedNode === node.id;
            return (
              <g
                key={node.id}
                onClick={() => setSelectedNode(isSelected ? null : node.id)}
                className="cursor-pointer"
              >
                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r={isSelected ? 17 : 13}
                  fill={isEngineer ? '#0f766e' : '#312e81'}
                  stroke={isSelected ? '#22d3ee' : isEngineer ? '#34d399' : '#818cf8'}
                  strokeWidth={isSelected ? 2.5 : 1.5}
                />
                <text
                  x={pos.x}
                  y={pos.y + 24}
                  textAnchor="middle"
                  fill="#cbd5e1"
                  fontSize="9.5"
                  fontWeight="600"
                >
                  {node.label.length > 16 ? `${node.label.slice(0, 15)}…` : node.label}
                </text>
              </g>
            );
          })}
        </svg>

        <div className="px-3 py-2 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-emerald-300">● Engineer / Advocated</span>
            <span className="text-rose-400">● Concern / Blocked</span>
            <span className="text-indigo-300">● Technology / System</span>
          </div>
          <span>{selectedNode ? `Focus: ${selectedNode} (click to clear)` : 'Click any node to filter edges'}</span>
        </div>
      </div>

      {cypher && (
        <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 font-mono text-[11px] text-cyan-300 overflow-x-auto">
          <span className="text-slate-500 block text-[10px] mb-0.5">Cypher Temporal Query:</span>
          {cypher}
        </div>
      )}
    </div>
  );
}
