import '@xyflow/react/dist/style.css';
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react';
import { useMemo } from 'react';
import type { GraphEdge, GraphNode } from '../../types/graph';
import { getEntityColor } from '../../utils/formatters';

interface GraphCanvasProps {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId?: string | null;
  selectedEdgeId?: string | null;
  onSelectNode?: (node: GraphNode) => void;
  onSelectEdge?: (edge: GraphEdge) => void;
}

const LANE_ORDER = [
  'Employee',
  'Department',
  'Project',
  'System',
  'Organization',
  'Location',
];

export function GraphCanvas({
  nodes,
  edges,
  selectedNodeId,
  selectedEdgeId,
  onSelectNode,
  onSelectEdge,
}: GraphCanvasProps) {
  const { flowNodes, flowEdges } = useMemo(() => {
    const grouped: Record<string, GraphNode[]> = {};
    for (const node of nodes) {
      const bucket = grouped[node.entity_type] ?? [];
      bucket.push(node);
      grouped[node.entity_type] = bucket;
    }

    const laneKeys = [
      ...LANE_ORDER.filter((t) => grouped[t]?.length),
      ...Object.keys(grouped).filter((t) => !LANE_ORDER.includes(t)),
    ];

    const positionedNodes: Node[] = [];
    laneKeys.forEach((lane, laneIdx) => {
      const group = grouped[lane] ?? [];
      group.forEach((item, rowIdx) => {
        const colors = getEntityColor(item.entity_type);
        const isSelected = selectedNodeId === item.id;
        positionedNodes.push({
          id: item.id,
          position: {
            x: 60 + laneIdx * 280,
            y: 40 + rowIdx * 110,
          },
          data: {
            label: (
              <div className="text-left">
                <div className="text-[10px] font-semibold uppercase tracking-wider opacity-80">
                  {item.entity_type}
                </div>
                <div className="text-xs font-semibold text-slate-100">
                  {item.name}
                </div>
              </div>
            ),
          },
          style: {
            background: isSelected ? '#10182b' : '#0b1120',
            color: '#f1f5f9',
            border: `${isSelected ? '2px' : '1.5px'} solid ${colors.hex}`,
            borderRadius: '10px',
            padding: '8px 12px',
            minWidth: 185,
            boxShadow: isSelected
              ? `0 0 18px rgba(6, 182, 212, 0.35)`
              : `0 0 0 1px rgba(15, 23, 42, 0.4)`,
          },
        });
      });
    });

    const mappedEdges: Edge[] = edges.map((edge) => {
      const active = !edge.valid_to;
      const isSelected = selectedEdgeId === edge.rel_id;
      return {
        id: edge.rel_id,
        source: edge.source,
        target: edge.target,
        label: edge.role ? `${edge.rel_type} (${edge.role})` : edge.rel_type,
        animated: active || isSelected,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: isSelected ? '#a78bfa' : active ? '#06b6d4' : '#64748b',
        },
        style: {
          stroke: isSelected ? '#a78bfa' : active ? '#06b6d4' : '#64748b',
          strokeWidth: isSelected ? 2.8 : active ? 2 : 1.4,
          strokeDasharray: active ? undefined : '5 4',
        },
        labelStyle: {
          fill: isSelected ? '#f8fafc' : '#cbd5e1',
          fontSize: 10,
          fontWeight: isSelected ? 700 : 500,
        },
        labelBgStyle: {
          fill: '#060a14',
          fillOpacity: 0.9,
        },
      };
    });

    return { flowNodes: positionedNodes, flowEdges: mappedEdges };
  }, [nodes, edges, selectedNodeId, selectedEdgeId]);

  return (
    <div className="h-[540px] w-full overflow-hidden rounded-xl border border-slate-800/90 bg-obsidian-950">
      <ReactFlow
        nodes={flowNodes}
        edges={flowEdges}
        fitView
        onNodeClick={(_evt, node) => {
          const found = nodes.find((n) => n.id === node.id);
          if (found) onSelectNode?.(found);
        }}
        onEdgeClick={(_evt, edge) => {
          const found = edges.find((e) => e.rel_id === edge.id);
          if (found) onSelectEdge?.(found);
        }}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#1f2d4d" gap={20} />
        <Controls />
        <MiniMap
          nodeColor={(n) => {
            const found = nodes.find((item) => item.id === n.id);
            return getEntityColor(found?.entity_type ?? '').hex;
          }}
          style={{ background: '#0b1120', border: '1px solid #1f2d4d' }}
        />
      </ReactFlow>
    </div>
  );
}
