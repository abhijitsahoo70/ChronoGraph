import React from 'react';
import TemporalGraphFlow from './graph/TemporalGraphFlow.jsx';

export default function SubgraphCanvas({ nodes = [], edges = [], cypher = '' }) {
  return <TemporalGraphFlow nodes={nodes} edges={edges} cypher={cypher} heightClass="h-[340px]" />;
}
