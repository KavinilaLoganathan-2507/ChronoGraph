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
            background: '#0b1120',
            color: '#f1f5f9',
            border: `1.5px solid ${colors.hex}`,
            borderRadius: '10px',
            padding: '8px 12px',
            minWidth: 185,
            boxShadow: `0 0 0 1px rgba(15, 23, 42, 0.4)`,
          },
        });
      });
    });

    const mappedEdges: Edge[] = edges.map((edge) => {
      const active = !edge.valid_to;
      return {
        id: edge.rel_id,
        source: edge.source,
        target: edge.target,
        label: edge.role ? `${edge.rel_type} (${edge.role})` : edge.rel_type,
        animated: active,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: active ? '#06b6d4' : '#64748b',
        },
        style: {
          stroke: active ? '#06b6d4' : '#64748b',
          strokeWidth: active ? 2 : 1.4,
          strokeDasharray: active ? undefined : '5 4',
        },
        labelStyle: {
          fill: '#cbd5e1',
          fontSize: 10,
          fontWeight: 500,
        },
        labelBgStyle: {
          fill: '#060a14',
          fillOpacity: 0.85,
        },
      };
    });

    return { flowNodes: positionedNodes, flowEdges: mappedEdges };
  }, [nodes, edges]);

  return (
    <div className="h-[540px] w-full overflow-hidden rounded-xl border border-slate-800/80 bg-obsidian-950">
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
