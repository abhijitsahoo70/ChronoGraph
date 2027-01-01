import React, { useEffect, useMemo, useState } from 'react';
import {
  Background,
  Controls,
  Handle,
  MarkerType,
  MiniMap,
  Position,
  ReactFlow,
  useEdgesState,
  useNodesState,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

const RELATION_COLORS = {
  ADVOCATED_FOR: '#10b981',
  ARGUED_AGAINST: '#f43f5e',
  COMMITTED_CODE: '#22d3ee',
  RESOLVED: '#a78bfa',
  MIGRATED_TO: '#f59e0b',
};

const EMPTY_ARRAY = [];

function ChronoEntityNode({ data, selected }) {
  const typeStyles =
    data.nodeType === 'Engineer'
      ? 'border-emerald-400/60 bg-emerald-950/80 text-emerald-100'
      : data.nodeType === 'Decision'
      ? 'border-amber-400/60 bg-amber-950/80 text-amber-100'
      : 'border-indigo-400/60 bg-indigo-950/80 text-indigo-100';

  const badgeStyles =
    data.nodeType === 'Engineer'
      ? 'bg-emerald-500/20 text-emerald-300'
      : data.nodeType === 'Decision'
      ? 'bg-amber-500/20 text-amber-300'
      : 'bg-indigo-500/20 text-indigo-300';

  const diffRing =
    data.diffStatus === 'added'
      ? 'ring-2 ring-emerald-400'
      : data.diffStatus === 'removed'
      ? 'ring-2 ring-rose-500 opacity-75'
      : '';

  return (
    <div
      className={`px-3 py-2 rounded-xl border backdrop-blur-md shadow-lg min-w-[140px] max-w-[190px] transition ${typeStyles} ${diffRing} ${
        selected ? 'ring-2 ring-cyan-400' : ''
      }`}
    >
      <Handle type="target" position={Position.Left} className="!bg-cyan-400 !w-2 !h-2 !border-0" />
      <div className="flex items-center justify-between gap-1.5 mb-0.5">
        <span className={`text-[9px] font-mono uppercase px-1.5 py-0.5 rounded ${badgeStyles}`}>
          {data.nodeType}
        </span>
        <span className="text-[10px] font-mono text-slate-400">deg {data.degree || 1}</span>
      </div>
      <div className="text-xs font-bold leading-tight truncate">{data.label}</div>
      <Handle type="source" position={Position.Right} className="!bg-cyan-400 !w-2 !h-2 !border-0" />
    </div>
  );
}

const nodeTypes = { chronoEntity: ChronoEntityNode };

function buildFlowElements(graphNodes = [], graphEdges = [], addedIds = new Set(), removedIds = new Set()) {
  const engineers = graphNodes.filter((n) => n.type === 'Engineer');
  const others = graphNodes.filter((n) => n.type !== 'Engineer');

  const flowNodes = [];
  engineers.forEach((node, idx) => {
    flowNodes.push({
      id: node.id,
      type: 'chronoEntity',
      position: { x: 40, y: 40 + idx * 92 },
      data: {
        label: node.label,
        nodeType: node.type,
        degree: node.degree,
        firstSeen: node.first_seen,
        lastSeen: node.last_seen,
        diffStatus: addedIds.has(node.id) ? 'added' : removedIds.has(node.id) ? 'removed' : 'unchanged',
      },
    });
  });

  others.forEach((node, idx) => {
    const col = idx % 2;
    const row = Math.floor(idx / 2);
    flowNodes.push({
      id: node.id,
      type: 'chronoEntity',
      position: { x: 380 + col * 240, y: 30 + row * 95 },
      data: {
        label: node.label,
        nodeType: node.type,
        degree: node.degree,
        firstSeen: node.first_seen,
        lastSeen: node.last_seen,
        diffStatus: addedIds.has(node.id) ? 'added' : removedIds.has(node.id) ? 'removed' : 'unchanged',
      },
    });
  });

  const flowEdges = graphEdges.map((edge) => {
    const color = RELATION_COLORS[edge.relation] || '#38bdf8';
    return {
      id: edge.id,
      source: edge.source,
      target: edge.target,
      label: `${edge.relation} (${edge.timestamp.slice(0, 7)})`,
      animated: edge.relation === 'MIGRATED_TO' || edge.relation === 'ARGUED_AGAINST',
      style: { stroke: color, strokeWidth: 1.8 },
      labelStyle: { fill: '#cbd5e1', fontSize: 9, fontFamily: 'JetBrains Mono, monospace' },
      labelBgStyle: { fill: '#0b1224', fillOpacity: 0.88 },
      markerEnd: { type: MarkerType.ArrowClosed, color },
      data: edge,
    };
  });

  return { flowNodes, flowEdges };
}

export default function TemporalGraphFlow({
  nodes: rawNodes = EMPTY_ARRAY,
  edges: rawEdges = EMPTY_ARRAY,
  cypher = '',
  heightClass = 'h-[420px]',
  addedNodeIds = EMPTY_ARRAY,
  removedNodeIds = EMPTY_ARRAY,
  onSelectEdge,
}) {
  const [selectedNode, setSelectedNode] = useState(null);
  const addedKey = addedNodeIds.join('|');
  const removedKey = removedNodeIds.join('|');

  const { flowNodes, flowEdges } = useMemo(() => {
    const addedSet = new Set(addedNodeIds);
    const removedSet = new Set(removedNodeIds);
    return buildFlowElements(rawNodes, rawEdges, addedSet, removedSet);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [rawNodes, rawEdges, addedKey, removedKey]);

  const [nodes, setNodes, onNodesChange] = useNodesState(flowNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(flowEdges);

  useEffect(() => {
    setNodes(flowNodes);
    setEdges(flowEdges);
  }, [flowNodes, flowEdges, setNodes, setEdges]);

  return (
    <div className="space-y-2.5">
      <div className={`relative rounded-2xl border border-slate-800 bg-[#060b19] overflow-hidden ${heightClass}`}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: 0.22 }}
          onNodeClick={(_, node) => setSelectedNode(node)}
          onEdgeClick={(_, edge) => onSelectEdge && onSelectEdge(edge.data)}
        >
          <Background color="#1e293b" gap={20} size={1} />
          <Controls />
          <MiniMap
            style={{ backgroundColor: '#0b1224', border: '1px solid #1e293b' }}
            nodeColor={(n) => (n.data?.nodeType === 'Engineer' ? '#10b981' : '#6366f1')}
          />
        </ReactFlow>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400 px-1">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-emerald-400">● Advocated</span>
          <span className="text-rose-400">● Opposed / Concern</span>
          <span className="text-cyan-400">● Committed Code</span>
          <span className="text-violet-400">● Resolved</span>
          <span className="text-amber-400">● Migrated</span>
        </div>
        {selectedNode && (
          <span className="font-mono text-cyan-300">
            Selected: {selectedNode.data.label} ({selectedNode.data.nodeType}, seen {selectedNode.data.firstSeen?.slice(0, 10)} → {selectedNode.data.lastSeen?.slice(0, 10)})
          </span>
        )}
      </div>

      {cypher && (
        <div className="p-2.5 rounded-xl bg-[#070d1d] border border-slate-800/90 font-mono text-[11px] text-cyan-300 overflow-x-auto">
          <span className="text-slate-500 block text-[10px] mb-0.5">Cypher Temporal Traversal:</span>
          {cypher}
        </div>
      )}
    </div>
  );
}
