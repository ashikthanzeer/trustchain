"use client";

import { useState } from "react";
import {
  ArrowRight,
  Check,
  ChevronDown,
  Copy,
  Download,
  FlaskConical,
} from "lucide-react";
import { getBundleExportUrl, truncateHash } from "@/lib/api";
import {
  formatPlainTakeaway,
  formatVerdict,
  verdictBg,
  verdictColor,
} from "@/lib/format";
import type { ProofBundle } from "@/lib/types";

interface VerifiedProofBadgeProps {
  bundle: ProofBundle;
  expanded: boolean;
  isAct3Baseline?: boolean;
  onToggleExpand: () => void;
  onOpenOutcomeSimulator: () => void;
}

export function VerifiedProofBadge({
  bundle,
  expanded,
  isAct3Baseline = false,
  onToggleExpand,
  onOpenOutcomeSimulator,
}: VerifiedProofBadgeProps) {
  const [copied, setCopied] = useState(false);

  const color = verdictColor(bundle.verdict);
  const bg = verdictBg(bundle.verdict);
  const conflictCount = bundle.audit_report.conflicts.length;
  const missingCount = bundle.audit_report.missing_fields.length;
  const confidencePct = (bundle.confidence.composite_score * 100).toFixed(1);
  const takeaway = formatPlainTakeaway(bundle);

  const handleCopyHash = async () => {
    try {
      await navigator.clipboard.writeText(bundle.bundle_hash);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <div className="w-full px-4 py-3 bg-[#090A0C] border-b border-[#1E2028] flex flex-wrap items-center justify-between gap-3">
      {/* Left: Plain-English Verdict + Case Title + 1-line Takeaway */}
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2.5">
          <div
            className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded-[6px] border shrink-0"
            style={{ backgroundColor: bg, borderColor: `${color}44` }}
          >
            <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
            <span className="text-[12px] font-medium" style={{ color }}>
              {formatVerdict(bundle.verdict)}
            </span>
          </div>

          <h1 className="text-[16px] font-medium tracking-[-0.015em] text-[#F3F4F6] truncate">
            {bundle.scenario_label || `Decision ${bundle.decision_id}`}
          </h1>

          {/* Compact Trust Score + Hash metadata when collapsed (avoids repeating ConfidenceMeter when expanded) */}
          {!expanded && (
            <div className="hidden md:flex items-center gap-2.5 text-[12px] pl-1">
              <span className="font-mono-tech tabular-nums text-[#F3F4F6] font-medium">
                {confidencePct}% Trust
              </span>
              <span className="text-[#2B2E38]">·</span>
              <span
                className="font-mono-tech tabular-nums"
                style={{ color: conflictCount > 0 ? "#F87171" : "#A1A7B3" }}
              >
                {conflictCount} {conflictCount === 1 ? "Conflict" : "Conflicts"}
              </span>
              {missingCount > 0 && (
                <>
                  <span className="text-[#2B2E38]">·</span>
                  <span className="font-mono-tech tabular-nums text-[#94A3B8]">
                    {missingCount} Missing
                  </span>
                </>
              )}
              <span className="text-[#2B2E38]">·</span>
              <button
                type="button"
                onClick={handleCopyHash}
                title={`Copy SHA-256 Proof Hash: ${bundle.bundle_hash}`}
                className="inline-flex items-center gap-1 font-mono-tech text-[11px] text-[#D4AF37] hover:opacity-85 cursor-pointer"
              >
                <span>{truncateHash(bundle.bundle_hash)}</span>
                {copied ? (
                  <Check className="w-3 h-3 text-[#34D399]" strokeWidth={1.5} />
                ) : (
                  <Copy className="w-3 h-3 text-[#6B7280]" strokeWidth={1.5} />
                )}
              </button>
            </div>
          )}
        </div>

        <p className="text-[13px] text-[#A1A7B3] leading-snug">{takeaway}</p>
      </div>

      {/* Right: Contextual Primary/Secondary Actions */}
      <div className="flex items-center gap-2 shrink-0">
        {!expanded && (
          <a
            href={getBundleExportUrl(bundle.decision_id)}
            download={`trustchain_proof_${bundle.decision_id}.json`}
            title="Download SHA-256 Proof Bundle JSON"
            className="h-8 px-2.5 rounded-[6px] border border-[#2B2E38] bg-[#181A1F] hover:bg-[#22252C] text-[12px] text-[#A1A7B3] hover:text-[#F3F4F6] inline-flex items-center gap-1.5 tc-interactive"
          >
            <Download className="w-3.5 h-3.5" strokeWidth={1.5} />
            <span className="hidden sm:inline">Download Proof</span>
          </a>
        )}

        <button
          type="button"
          onClick={onOpenOutcomeSimulator}
          className={`h-8 px-3 rounded-[6px] border text-[12px] font-medium inline-flex items-center gap-1.5 cursor-pointer tc-interactive ${
            isAct3Baseline
              ? "bg-[rgba(212,175,55,0.12)] border-[#D4AF37] text-[#F3F4F6] hover:bg-[rgba(212,175,55,0.2)]"
              : "bg-[#181A1F] border-[#2B2E38] text-[#A1A7B3] hover:text-[#F3F4F6] hover:bg-[#22252C]"
          }`}
        >
          <FlaskConical className="w-3.5 h-3.5 text-[#D4AF37]" strokeWidth={1.5} />
          <span>{isAct3Baseline ? "Next: Simulate Default →" : "Simulate Outcome"}</span>
        </button>

        <button
          type="button"
          onClick={onToggleExpand}
          className="h-8 px-3 rounded-[6px] border border-[#2B2E38] hover:border-[#3F4454] bg-[#111215] hover:bg-[#181A1F] text-[12px] text-[#F3F4F6] inline-flex items-center gap-1.5 cursor-pointer tc-interactive"
        >
          <span>{expanded ? "Hide Details" : "Inspect Details"}</span>
          {expanded ? (
            <ChevronDown className="w-3.5 h-3.5 text-[#A1A7B3]" strokeWidth={1.5} />
          ) : (
            <ArrowRight className="w-3.5 h-3.5 text-[#A1A7B3]" strokeWidth={1.5} />
          )}
        </button>
      </div>
    </div>
  );
}
