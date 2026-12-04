"use client";

import { FilePlus2, RefreshCw, ShieldAlert, ShieldCheck } from "lucide-react";
import { formatVerdictShort, verdictColor } from "@/lib/format";
import type { ChainVerificationResult, ProofBundleSummary } from "@/lib/types";

interface NavigationSidebarProps {
  open: boolean;
  activeDecisionId: string | null;
  bundles: ProofBundleSummary[];
  chainStatus: ChainVerificationResult | null;
  busy: boolean;
  onSelectBundle: (decisionId: string) => void;
  onOpenNewEvaluation: () => void;
  onVerifyChain: () => void;
}

export function NavigationSidebar({
  open,
  activeDecisionId,
  bundles,
  chainStatus,
  busy,
  onSelectBundle,
  onOpenNewEvaluation,
  onVerifyChain,
}: NavigationSidebarProps) {
  if (!open) return null;

  return (
    <aside className="w-[256px] shrink-0 bg-[#111215] border-r border-[#1E2028] flex flex-col min-h-0">
      {/* Primary Action Strip */}
      <div className="p-3 border-b border-[#1E2028]">
        <button
          type="button"
          onClick={onOpenNewEvaluation}
          disabled={busy}
          className="w-full h-8 px-3 rounded-[6px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] hover:border-[#3F4454] text-[12px] font-medium text-[#F3F4F6] flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50 tc-interactive"
        >
          <FilePlus2 className="w-3.5 h-3.5 text-[#D4AF37]" strokeWidth={1.5} />
          <span>New Evaluation</span>
        </button>
      </div>

      {/* Persistent Decision Ledger */}
      <div className="flex-1 flex flex-col min-h-0">
        <div className="px-4 pt-3 pb-2 flex items-center justify-between shrink-0">
          <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
            DECISION LEDGER ({bundles.length})
          </span>
          <span className="font-mono-tech text-[10px] text-[#6B7280]">↑ / ↓</span>
        </div>

        <div className="flex-1 overflow-y-auto px-2 pb-3 space-y-1">
          {bundles.length === 0 ? (
            <div className="px-2.5 py-6 text-[12px] text-[#6B7280] leading-relaxed">
              No decisions recorded yet. Click <span className="text-[#A1A7B3]">New Evaluation</span>{" "}
              to ingest documents and generate your first SHA-256 Proof Bundle.
            </div>
          ) : (
            bundles.map((item) => {
              const isSelected = item.decision_id === activeDecisionId;
              const dotColor = verdictColor(item.verdict);
              return (
                <button
                  key={item.decision_id}
                  type="button"
                  onClick={() => onSelectBundle(item.decision_id)}
                  className={`w-full text-left px-2.5 py-2 rounded-[6px] border cursor-pointer tc-interactive ${
                    isSelected
                      ? "bg-[#181A1F] border-[#2B2E38]"
                      : "bg-transparent border-transparent hover:bg-[#181A1F]/60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <span
                        className="w-2 h-2 rounded-full shrink-0"
                        style={{ backgroundColor: dotColor }}
                      />
                      <span className="text-[12px] font-medium text-[#F3F4F6] truncate">
                        {item.scenario_label || item.decision_id}
                      </span>
                    </div>
                    <span className="font-mono-tech tabular-nums text-[11px] text-[#A1A7B3] shrink-0">
                      {(item.confidence_score * 100).toFixed(0)}%
                    </span>
                  </div>

                  <div className="mt-1 pl-4 flex items-center justify-between gap-2 text-[11px]">
                    <span style={{ color: dotColor }}>{formatVerdictShort(item.verdict)}</span>
                    {item.conflict_count > 0 ? (
                      <span className="font-mono-tech tabular-nums text-[10px] text-[#F87171]">
                        {item.conflict_count} conflict{item.conflict_count === 1 ? "" : "s"}
                      </span>
                    ) : (
                      <span className="text-[10px] text-[#6B7280] truncate">{item.domain_name}</span>
                    )}
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Footer: Chain Integrity Pill */}
      <div className="p-3 border-t border-[#1E2028] shrink-0">
        <div className="rounded-[6px] bg-[#090A0C] border border-[#1E2028] px-2.5 py-2 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0">
            {chainStatus?.valid !== false ? (
              <ShieldCheck className="w-3.5 h-3.5 text-[#34D399] shrink-0" strokeWidth={1.5} />
            ) : (
              <ShieldAlert className="w-3.5 h-3.5 text-[#F87171] shrink-0" strokeWidth={1.5} />
            )}
            <div className="min-w-0">
              <div className="text-[11px] font-medium text-[#F3F4F6] truncate">
                {chainStatus?.valid !== false ? "Audit Chain Verified" : "Chain Tampered"}
              </div>
              <div className="font-mono-tech tabular-nums text-[10px] text-[#6B7280]">
                {chainStatus ? `${chainStatus.checked_count} proofs linked` : "Checking..."}
              </div>
            </div>
          </div>

          <button
            type="button"
            onClick={onVerifyChain}
            title="Re-verify SHA-256 hash chain"
            aria-label="Verify SHA-256 chain"
            className="h-6 w-6 rounded-[4px] hover:bg-[#181A1F] text-[#6B7280] hover:text-[#F3F4F6] flex items-center justify-center cursor-pointer tc-interactive shrink-0"
          >
            <RefreshCw className="w-3 h-3" strokeWidth={1.5} />
          </button>
        </div>
      </div>
    </aside>
  );
}
