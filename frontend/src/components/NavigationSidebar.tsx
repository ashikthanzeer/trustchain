"use client";

import { RefreshCw, ShieldAlert, ShieldCheck } from "lucide-react";
import { formatVerdictShort, verdictColor } from "@/lib/format";
import type { ChainVerificationResult, ProofBundleSummary } from "@/lib/types";

interface NavigationSidebarProps {
  open: boolean;
  selectedDomainId: string;
  activeAct: string | null;
  activeDecisionId: string | null;
  bundles: ProofBundleSummary[];
  chainStatus: ChainVerificationResult | null;
  busy: boolean;
  onRunAct: (act: "act1" | "act2" | "act3") => void;
  onSelectBundle: (decisionId: string) => void;
  onVerifyChain: () => void;
}

export function NavigationSidebar({
  open,
  selectedDomainId,
  activeAct,
  activeDecisionId,
  bundles,
  chainStatus,
  busy,
  onRunAct,
  onSelectBundle,
  onVerifyChain,
}: NavigationSidebarProps) {
  if (!open) return null;

  const isVendor = selectedDomainId === "vendor_risk_v1.0";

  const scenarios: Array<{
    id: "act1" | "act2" | "act3";
    keyHint: string;
    title: string;
    subtitle: string;
  }> = isVendor
    ? [
        {
          id: "act1",
          keyHint: "1",
          title: "1. Clean Vendor Approval",
          subtitle: "SOC 2 valid, zero security breaches",
        },
        {
          id: "act2",
          keyHint: "2",
          title: "2. Breach Contradiction",
          subtitle: "Threat feed contradicts questionnaire",
        },
        {
          id: "act3",
          keyHint: "3",
          title: "3. Loan Outcome Loop",
          subtitle: "Simulate default & trust re-scoring",
        },
      ]
    : [
        {
          id: "act1",
          keyHint: "1",
          title: "1. Clean Approval",
          subtitle: "All documents verified, 0 conflicts",
        },
        {
          id: "act2",
          keyHint: "2",
          title: "2. Conflict & Missing Info",
          subtitle: "Salary mismatch + missing KYC ID",
        },
        {
          id: "act3",
          keyHint: "3",
          title: "3. Learn From Outcome",
          subtitle: "Simulate default & re-score trust",
        },
      ];

  return (
    <aside className="w-[248px] shrink-0 bg-[#111215] border-r border-[#1E2028] flex flex-col min-h-0">
      {/* Guided Walkthrough Section */}
      <div className="p-3 border-b border-[#1E2028] space-y-2">
        <div className="flex items-center justify-between px-1">
          <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
            GUIDED WALKTHROUGH
          </span>
          <span className="font-mono-tech text-[10px] text-[#6B7280]">Keys 1–3</span>
        </div>

        <div className="space-y-1.5">
          {scenarios.map((item) => {
            const isActive = activeAct === item.id;
            return (
              <button
                key={item.id}
                type="button"
                disabled={busy}
                onClick={() => onRunAct(item.id)}
                className={`w-full text-left px-2.5 py-2 rounded-[6px] border cursor-pointer disabled:opacity-50 tc-interactive ${
                  isActive
                    ? "bg-[#181A1F] border-[#3F4454] text-[#F3F4F6]"
                    : "bg-transparent border-transparent hover:bg-[#181A1F]/70 hover:border-[#1E2028] text-[#A1A7B3]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`text-[13px] font-medium truncate ${
                      isActive ? "text-[#F3F4F6]" : "text-[#F3F4F6]/90"
                    }`}
                  >
                    {item.title}
                  </span>
                  <kbd className="font-mono-tech text-[10px] px-1.5 py-0.5 rounded-[4px] bg-[#090A0C] border border-[#2B2E38] text-[#6B7280] shrink-0">
                    {item.keyHint}
                  </kbd>
                </div>
                <div className="text-[11px] text-[#6B7280] mt-0.5 leading-snug truncate">
                  {item.subtitle}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Persistent Recent Decisions List */}
      <div className="flex-1 flex flex-col min-h-0">
        <div className="px-4 pt-3 pb-2 flex items-center justify-between shrink-0">
          <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
            RECENT DECISIONS ({bundles.length})
          </span>
          <span className="font-mono-tech text-[10px] text-[#6B7280]">↑ / ↓</span>
        </div>

        <div className="flex-1 overflow-y-auto px-2 pb-3 space-y-1">
          {bundles.length === 0 ? (
            <div className="px-2 py-4 text-[12px] text-[#6B7280]">
              No decisions recorded yet. Pick a walkthrough scenario above.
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
