"use client";

import { useMemo, useState } from "react";
import {
  Background,
  BackgroundVariant,
  BaseEdge,
  Controls,
  EdgeLabelRenderer,
  Handle,
  Position,
  ReactFlow,
  type Edge,
  type EdgeProps,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import {
  AlertTriangle,
  CheckCircle2,
  FileWarning,
  HelpCircle,
  Scale,
  ShieldAlert,
} from "lucide-react";
import { formatFieldName, formatSourceName, formatVerdict } from "@/lib/format";
import type { GraphEdgeData, GraphNodeData, Verdict } from "@/lib/types";

interface EvidenceGraphProps {
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  verdict?: Verdict;
  confidenceScore?: number;
}

const STATUS_ACCENT: Record<GraphNodeData["status_color"], string> = {
  verified: "#34D399",
  conflict: "#F87171",
  warning: "#FBBF24",
  missing: "#94A3B8",
  neutral: "#3F4454",
};

function EvidenceCustomNode({ data, selected }: NodeProps<Node<{ item: GraphNodeData }>>) {
  const item = data.item;
  const accent = STATUS_ACCENT[item.status_color] || "#3F4454";
  const isVerified = item.verification_status === "VERIFIED";
  const sourceLabel = formatSourceName(item.source_id, item.source_display_name);
  const trustPct =
    typeof item.source_trust_weight === "number"
      ? `${Math.round(item.source_trust_weight * 100)}% trust`
      : "";

  return (
    <div
      className="w-[276px] rounded-[8px] bg-[#181A1F] border text-left overflow-hidden"
      style={{
        borderColor: selected ? "#F3F4F6" : "#2B2E38",
        borderLeftWidth: "3px",
        borderLeftColor: accent,
      }}
    >
      {/* Left handles used for clean non-overlapping CONTRADICTS bridge arcs */}
      <Handle
        id="conflict-out"
        type="source"
        position={Position.Left}
        className="!bg-[#F87171] !border-0 !w-1.5 !h-1.5 !opacity-0"
      />
      <Handle
        id="conflict-in"
        type="target"
        position={Position.Left}
        className="!bg-[#F87171] !border-0 !w-1.5 !h-1.5 !opacity-0"
      />
      {/* Right handle connects directly to Final Decision */}
      <Handle
        id="to-decision"
        type="source"
        position={Position.Right}
        className="!bg-[#3F4454] !border-0 !w-2 !h-2"
      />

      <div className="px-3 py-2.5 space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-medium text-[#A1A7B3] truncate">{sourceLabel}</span>
          {trustPct && (
            <span className="font-mono-tech tabular-nums text-[11px] text-[#D4AF37] shrink-0">
              {trustPct}
            </span>
          )}
        </div>

        <div className="text-[13px] font-medium text-[#F3F4F6] leading-snug break-words">
          {item.label}
        </div>

        <div className="flex items-center justify-between pt-0.5">
          {isVerified ? (
            <span className="inline-flex items-center gap-1 text-[11px] text-[#34D399]">
              <CheckCircle2 className="w-3 h-3" strokeWidth={1.5} />
              Verified in document
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 text-[11px] text-[#FBBF24]">
              <AlertTriangle className="w-3 h-3" strokeWidth={1.5} />
              Quote not found
            </span>
          )}
          {item.status_color === "conflict" && (
            <span className="font-mono-tech text-[10px] uppercase tracking-[0.06em] px-1.5 py-0.5 rounded-[4px] bg-[rgba(248,113,113,0.12)] text-[#F87171]">
              CONFLICT
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

function MissingCustomNode({ data, selected }: NodeProps<Node<{ item: GraphNodeData }>>) {
  const item = data.item;
  const fieldTitle = formatFieldName(item.field_name);
  return (
    <div
      className="w-[276px] rounded-[8px] bg-transparent border border-dashed px-3 py-2.5 text-left"
      style={{
        borderColor: selected ? "#F3F4F6" : "#94A3B8",
      }}
    >
      <Handle
        id="to-decision"
        type="source"
        position={Position.Right}
        className="!bg-[#94A3B8] !border-0 !w-2 !h-2"
      />
      <div className="flex items-center gap-2">
        <FileWarning className="w-4 h-4 text-[#94A3B8] shrink-0" strokeWidth={1.5} />
        <span className="text-[13px] font-medium text-[#F3F4F6] truncate">
          Missing: {fieldTitle}
        </span>
      </div>
      <p className="mt-1 text-[11px] text-[#94A3B8] leading-snug">
        Required document was not provided
      </p>
    </div>
  );
}

function DecisionCustomNode({
  data,
  selected,
}: NodeProps<Node<{ item: GraphNodeData; displayTitle: string; displaySub: string }>>) {
  const item = data.item;
  const accent = STATUS_ACCENT[item.status_color] || "#3F4454";
  return (
    <div
      className="w-[244px] rounded-[8px] bg-[#181A1F] border px-4 py-3.5 text-left"
      style={{
        borderColor: selected ? "#F3F4F6" : accent,
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!bg-[#D4AF37] !border-0 !w-2.5 !h-2.5"
      />
      <div className="flex items-center gap-1.5 font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
        <Scale className="w-3 h-3 text-[#D4AF37]" strokeWidth={1.5} />
        FINAL DECISION
      </div>
      <div className="mt-1 text-[15px] font-medium" style={{ color: accent }}>
        {data.displayTitle}
      </div>
      <div className="mt-1 font-mono-tech tabular-nums text-[12px] text-[#A1A7B3]">
        {data.displaySub}
      </div>
    </div>
  );
}

function ConflictCustomEdge(props: EdgeProps<Edge<{ explanation?: string | null }>>) {
  const { id, sourceX, sourceY, targetX, targetY } = props;
  // Clean left-side C-arc connecting two conflicting claims in the left column without overlapping cards
  const arcX = Math.min(sourceX, targetX) - 64;
  const midY = (sourceY + targetY) / 2;
  const edgePath = `M ${sourceX} ${sourceY} C ${arcX} ${sourceY}, ${arcX} ${targetY}, ${targetX} ${targetY}`;
  const labelX = arcX + 10;

  return (
    <>
      <BaseEdge
        id={id}
        path={edgePath}
        style={{
          stroke: "#F87171",
          strokeWidth: 2,
        }}
      />
      <EdgeLabelRenderer>
        <div
          style={{
            position: "absolute",
            transform: `translate(-50%, -50%) translate(${labelX}px,${midY}px)`,
            pointerEvents: "all",
          }}
          className="px-1.5 py-0.5 rounded-[4px] bg-[#111215] border border-[#F87171] font-mono-tech text-[10px] font-medium tracking-[0.06em] text-[#F87171]"
        >
          CONFLICT
        </div>
      </EdgeLabelRenderer>
    </>
  );
}

const NODE_TYPES = {
  evidence: EvidenceCustomNode,
  missing: MissingCustomNode,
  decision: DecisionCustomNode,
};

const EDGE_TYPES = {
  conflict: ConflictCustomEdge,
};

export function EvidenceGraph({
  nodes: rawNodes,
  edges: rawEdges,
  verdict,
  confidenceScore,
}: EvidenceGraphProps) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [filterMode, setFilterMode] = useState<"all" | "issues">("all");

  // Direct 2-column visual projection: Evidence & Missing -> Final Decision (hides filler Criterion nodes)
  const { rfNodes, rfEdges, claimCount, issueCount } = useMemo(() => {
    const leftRaw = rawNodes.filter(
      (n) => n.node_type === "evidence" || n.node_type === "missing"
    );
    const decisionRaw = rawNodes.find((n) => n.node_type === "decision");

    // Sort issues (conflict, warning, missing) to top so they are immediately adjacent & scannable
    const priority: Record<GraphNodeData["status_color"], number> = {
      conflict: 0,
      missing: 1,
      warning: 2,
      verified: 3,
      neutral: 4,
    };
    const sortedLeft = [...leftRaw].sort((a, b) => priority[a.status_color] - priority[b.status_color]);

    const issuesOnlyList = sortedLeft.filter((n) => n.status_color !== "verified");
    const visibleLeft =
      filterMode === "issues" && issuesOnlyList.length > 0 ? issuesOnlyList : sortedLeft;
    const visibleIds = new Set(visibleLeft.map((n) => n.id));

    const yStep = 114;
    const leftNodes: Node[] = visibleLeft.map((n, idx) => ({
      id: n.id,
      type: n.node_type === "missing" ? "missing" : "evidence",
      position: { x: 100, y: 36 + idx * yStep },
      data: { item: n },
    }));

    const finalNodes: Node[] = [...leftNodes];
    const finalEdges: Edge[] = [];

    if (decisionRaw) {
      const decY = Math.max(80, ((Math.max(visibleLeft.length, 1) - 1) * yStep) / 2 + 36);
      const displayTitle = verdict ? formatVerdict(verdict) : decisionRaw.label;
      const displaySub =
        typeof confidenceScore === "number"
          ? `Trust Score: ${(confidenceScore * 100).toFixed(1)}%`
          : decisionRaw.claim || "";

      finalNodes.push({
        id: decisionRaw.id,
        type: "decision",
        position: { x: 500, y: decY },
        data: { item: decisionRaw, displayTitle, displaySub },
      });

      // Connect every visible left node directly into Final Decision
      visibleLeft.forEach((n, idx) => {
        const isMissing = n.node_type === "missing";
        const isConflict = n.status_color === "conflict";
        const isUnverified = n.status_color === "warning";

        finalEdges.push({
          id: `proj_${n.id}_${idx}`,
          source: n.id,
          sourceHandle: "to-decision",
          target: decisionRaw.id,
          style: {
            stroke: isConflict
              ? "#F87171"
              : isMissing
                ? "#64748B"
                : isUnverified
                  ? "#FBBF24"
                  : "#2E5B4B",
            strokeWidth: isConflict ? 1.75 : 1.5,
            strokeDasharray: isMissing || isUnverified ? "4 4" : undefined,
          },
        });
      });
    }

    // Preserve all CONTRADICTS edges between visible conflicting claims
    rawEdges
      .filter((e) => e.edge_type === "CONTRADICTS")
      .forEach((e) => {
        if (visibleIds.has(e.source) && visibleIds.has(e.target)) {
          finalEdges.push({
            id: e.id,
            source: e.source,
            sourceHandle: "conflict-out",
            target: e.target,
            targetHandle: "conflict-in",
            type: "conflict",
            data: { explanation: e.explanation },
          });
        }
      });

    return {
      rfNodes: finalNodes,
      rfEdges: finalEdges,
      claimCount: leftRaw.filter((n) => n.node_type === "evidence").length,
      issueCount: issuesOnlyList.length,
    };
  }, [rawNodes, rawEdges, filterMode, verdict, confidenceScore]);

  const selectedNode = useMemo(
    () => rawNodes.find((n) => n.id === selectedNodeId) || null,
    [rawNodes, selectedNodeId]
  );

  return (
    <div className="flex flex-col h-full min-h-[480px] bg-[#090A0C]">
      {/* Compact Header Strip with All Claims / Issues Only Toggle */}
      <div className="px-4 py-2 bg-[#111215] border-b border-[#1E2028] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-mono-tech text-[11px] uppercase tracking-[0.08em] text-[#A1A7B3]">
            EVIDENCE MAP
          </span>
          <span className="text-[11px] text-[#6B7280] tabular-nums">
            {claimCount} verified claims · direct 2-column view
          </span>
        </div>

        <div className="flex items-center gap-3">
          {issueCount > 0 && (
            <div className="flex items-center rounded-[6px] bg-[#090A0C] border border-[#2B2E38] p-0.5">
              <button
                type="button"
                onClick={() => setFilterMode("all")}
                className={`h-6 px-2.5 rounded-[4px] text-[11px] font-medium cursor-pointer ${
                  filterMode === "all"
                    ? "bg-[#EDEDEF] text-[#090A0C]"
                    : "text-[#A1A7B3] hover:text-[#F3F4F6]"
                }`}
              >
                All Claims
              </button>
              <button
                type="button"
                onClick={() => setFilterMode("issues")}
                className={`h-6 px-2.5 rounded-[4px] text-[11px] font-medium cursor-pointer ${
                  filterMode === "issues"
                    ? "bg-[#EDEDEF] text-[#090A0C]"
                    : "text-[#F87171] hover:text-[#F3F4F6]"
                }`}
              >
                Issues Only ({issueCount})
              </button>
            </div>
          )}

          <div className="hidden xl:flex items-center gap-2.5 text-[11px] text-[#6B7280]">
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-[2px] bg-[#34D399]" /> Verified
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-[2px] bg-[#F87171]" /> Conflict
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="w-2 h-2 rounded-[2px] border border-dashed border-[#94A3B8]" /> Missing
            </span>
          </div>
        </div>
      </div>

      {/* React Flow Canvas */}
      <div className="flex-1 min-h-[380px] relative">
        <ReactFlow
          key={`${filterMode}-${rfNodes.length}`}
          nodes={rfNodes}
          edges={rfEdges}
          nodeTypes={NODE_TYPES}
          edgeTypes={EDGE_TYPES}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          minZoom={0.4}
          maxZoom={1.5}
          onNodeClick={(_, node) => setSelectedNodeId(node.id)}
          onPaneClick={() => setSelectedNodeId(null)}
        >
          <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#1C1E26" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>

      {/* Plain-English Selected Node Provenance Strip */}
      <div className="border-t border-[#1E2028] bg-[#111215] px-4 py-3 min-h-[82px]">
        {selectedNode ? (
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                {selectedNode.status_color === "conflict" ? (
                  <ShieldAlert className="w-3.5 h-3.5 text-[#F87171]" strokeWidth={1.5} />
                ) : (
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#34D399]" strokeWidth={1.5} />
                )}
                <span className="text-[12px] font-medium text-[#F3F4F6]">
                  {selectedNode.node_type === "missing"
                    ? `Missing Required Document: ${formatFieldName(selectedNode.field_name)}`
                    : selectedNode.node_type === "decision"
                      ? "Final Audited Decision"
                      : `Exact quote from ${formatSourceName(
                          selectedNode.source_id,
                          selectedNode.source_display_name
                        )}`}
                </span>
              </div>

              <div className="flex items-center gap-3 font-mono-tech tabular-nums text-[11px]">
                {typeof selectedNode.source_trust_weight === "number" && (
                  <span className="text-[#D4AF37]">
                    Source Reliability: {Math.round(selectedNode.source_trust_weight * 100)}% (
                    {selectedNode.source_trust_weight.toFixed(2)})
                  </span>
                )}
                {selectedNode.verification_status && (
                  <span className="text-[#A1A7B3]">
                    {selectedNode.verification_status === "VERIFIED"
                      ? "Verified in original text"
                      : "Quote unverified"}
                  </span>
                )}
              </div>
            </div>

            {selectedNode.verbatim_quote ? (
              <div className="font-mono-tech text-[12px] text-[#A1A7B3] bg-[#090A0C] border border-[#1E2028] rounded-[6px] px-2.5 py-1.5 break-words">
                &ldquo;{selectedNode.verbatim_quote}&rdquo;
              </div>
            ) : (
              <p className="text-[12px] text-[#A1A7B3]">
                {selectedNode.claim || selectedNode.label}
              </p>
            )}
          </div>
        ) : (
          <div className="flex items-center gap-2 text-[12px] text-[#6B7280] py-2">
            <HelpCircle className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} />
            <span>
              Click any card on the map to read the exact verbatim quote from the source document
              and its reliability score.
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
