'use client';

import React, { useMemo, useCallback, useEffect } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  Node,
  Edge,
  NodeMouseHandler,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import SecurityNode from './SecurityNode';
import { GraphNodeData, GraphEdgeData } from '@/types/visual_explorer';

interface SecurityGraphViewProps {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  onSelectNode: (node: GraphNodeData) => void;
  selectedNodeId?: string;
  activeFilter?: string;
}

const nodeTypes = {
  securityNode: SecurityNode,
};

export default function SecurityGraphView({
  nodes: inputNodes,
  edges: inputEdges,
  onSelectNode,
  selectedNodeId,
  activeFilter,
}: SecurityGraphViewProps) {
  // Transform domain nodes to ReactFlow nodes with layout positions
  const initialNodes: Node[] = useMemo(() => {
    // Group nodes by type for structured layered layout
    const contracts = inputNodes.filter((n) => n.type === 'contract');
    const modifiers = inputNodes.filter((n) => n.type === 'modifier');
    const functions = inputNodes.filter((n) => n.type === 'function');
    const variables = inputNodes.filter((n) => n.type === 'variable');
    const vulns = inputNodes.filter((n) => n.type === 'vulnerability');
    const others = inputNodes.filter(
      (n) => !['contract', 'modifier', 'function', 'variable', 'vulnerability'].includes(n.type)
    );

    const layoutNodes: Node[] = [];

    // Contracts in top row (y = 50)
    contracts.forEach((n, idx) => {
      layoutNodes.push({
        id: n.id,
        type: 'securityNode',
        position: { x: 50 + idx * 280, y: 50 },
        data: { ...n, isSelected: n.id === selectedNodeId },
      });
    });

    // Modifiers row (y = 180)
    modifiers.forEach((n, idx) => {
      layoutNodes.push({
        id: n.id,
        type: 'securityNode',
        position: { x: 60 + idx * 230, y: 180 },
        data: { ...n, isSelected: n.id === selectedNodeId },
      });
    });

    // Functions in middle row (y = 300)
    functions.forEach((n, idx) => {
      layoutNodes.push({
        id: n.id,
        type: 'securityNode',
        position: { x: 50 + (idx % 5) * 240, y: 300 + Math.floor(idx / 5) * 110 },
        data: { ...n, isSelected: n.id === selectedNodeId },
      });
    });

    // Variables row (y = 500)
    variables.forEach((n, idx) => {
      layoutNodes.push({
        id: n.id,
        type: 'securityNode',
        position: { x: 50 + idx * 220, y: 500 },
        data: { ...n, isSelected: n.id === selectedNodeId },
      });
    });

    // Vulnerabilities row (y = 650)
    vulns.forEach((n, idx) => {
      layoutNodes.push({
        id: n.id,
        type: 'securityNode',
        position: { x: 80 + idx * 280, y: 650 },
        data: { ...n, isSelected: n.id === selectedNodeId },
      });
    });

    // Other/fallback nodes (y = 800)
    others.forEach((n, idx) => {
      layoutNodes.push({
        id: n.id,
        type: 'securityNode',
        position: { x: 50 + idx * 240, y: 800 },
        data: { ...n, isSelected: n.id === selectedNodeId },
      });
    });

    // Filter if active
    if (!activeFilter || activeFilter === 'all') return layoutNodes;
    return layoutNodes.filter((n) => {
      if (activeFilter === 'vulnerabilities') return n.data.type === 'vulnerability';
      if (activeFilter === 'contracts') return n.data.type === 'contract';
      if (activeFilter === 'critical') return n.data.severity === 'critical';
      return true;
    });
  }, [inputNodes, selectedNodeId, activeFilter]);

  const initialEdges: Edge[] = useMemo(() => {
    return inputEdges.map((e) => ({
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label,
      animated: e.is_vulnerable || e.type === 'EXTERNAL_CALL',
      style: {
        stroke: e.is_vulnerable ? '#E5483F' : '#22251F',
        strokeWidth: e.is_vulnerable ? 2 : 1.5,
      },
    }));
  }, [inputEdges]);

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  // Synchronize ReactFlow state whenever layout or selection updates
  useEffect(() => {
    setNodes(initialNodes);
  }, [initialNodes, setNodes]);

  useEffect(() => {
    setEdges(initialEdges);
  }, [initialEdges, setEdges]);

  const handleNodeClick: NodeMouseHandler = useCallback(
    (_event, node) => {
      const orig = inputNodes.find((n) => n.id === node.id);
      if (orig) onSelectNode(orig);
    },
    [inputNodes, onSelectNode]
  );

  return (
    <div className="w-full h-full min-h-[550px] bg-[#FAF8F1] relative">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={handleNodeClick}
        nodeTypes={nodeTypes}
        fitView
      >
        <Background color="#E9E6DC" gap={20} size={1} />
        <Controls className="!bg-[#FAF8F1] !border-[#22251F] !rounded-md" />
        <MiniMap
          nodeColor={(n: Node) => {
            if (n.data?.severity === 'critical') return '#E5483F';
            if (n.data?.severity === 'high') return '#F08A35';
            if (n.data?.type === 'contract') return '#171A17';
            return '#E9E6DC';
          }}
          className="!bg-[#FAF8F1] !border-[#22251F] !rounded-md"
        />
      </ReactFlow>
    </div>
  );
}
