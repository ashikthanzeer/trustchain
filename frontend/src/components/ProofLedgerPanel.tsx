"use client";

import { useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Download,
  Link2,
  XCircle,
} from "lucide-react";
import { getBundleExportUrl, truncateHash } from "@/lib/api";
import { formatFieldName, formatSourceName } from "@/lib/format";
import type { ProofBundle, SourceTrustRecord } from "@/lib/types";

interface ProofLedgerPanelProps {
  bundle: ProofBundle;
  sources: SourceTrustRecord[];
  flashedSourceId: string | null;
}

type TabKey = "checks" | "sources" | "proof";

export function ProofLedgerPanel({
  bundle,
  sources,
  flashedSourceId,
}: ProofLedgerPanelProps) {
  const [tab, setTab] = useState<TabKey>("checks");
  const [copiedJson, setCopiedJson] = useState(false);

  const handleCopyJson = async () => {
    try {
      await navigator.clipboard.writeText(JSON.stringify(bundle, null, 2));
      setCopiedJson(true);
      setTimeout(() => setCopiedJson(false), 1500);
    } catch {
      // ignore
    }
  };

  const issueCount =
    bundle.audit_report.conflicts.length +
    bundle.policy_evaluation.violated_rule_ids.length +
    bundle.audit_report.extraction_warnings.length;

  return (
    <section className="flex flex-col flex-1 min-h-0 bg-[#111215]">
      {/* Streamlined 3-Tab Bar (0ms transition per DESIGN.md) */}
      <div className="px-4 border-b border-[#1E2028] flex items-center gap-5 shrink-0">
        {(
          [
            { id: "checks", label: issueCount > 0 ? `Checks (${issueCount} flagged)` : "Checks" },
            { id: "sources", label: "Source Trust" },
            { id: "proof", label: "Proof & JSON" },
          ] as const
        ).map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id)}
            className={`py-2.5 text-[12px] font-medium border-b-2 cursor-pointer ${
              tab === item.id
                ? "border-[#D4AF37] text-[#F3F4F6]"
                : "border-transparent text-[#6B7280] hover:text-[#A1A7B3]"
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {tab === "checks" && (
          <>
            {/* Contradictions */}
            {bundle.audit_report.conflicts.length > 0 && (
              <div className="space-y-2">
                <div className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#F87171]">
                  CONFLICTS FOUND ({bundle.audit_report.conflicts.length})
                </div>
                {bundle.audit_report.conflicts.map((conf) => (
                  <div
                    key={conf.conflict_id}
                    className="rounded-[6px] bg-[rgba(248,113,113,0.08)] border border-[rgba(248,113,113,0.3)] px-3 py-2 space-y-1"
                  >
                    <div className="flex items-center justify-between text-[12px]">
                      <span className="text-[#F87171] font-medium">
                        {formatFieldName(conf.field_or_topic)} mismatch
                      </span>
                      <span className="font-mono-tech uppercase text-[10px] text-[#F87171]">
                        {conf.severity}
                      </span>
                    </div>
                    <p className="text-[12px] text-[#F3F4F6] leading-snug">{conf.explanation}</p>
                  </div>
                ))}
              </div>
            )}

            {/* Extraction warnings */}
            {bundle.audit_report.extraction_warnings.length > 0 && (
              <div className="space-y-2">
                <div className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#FBBF24]">
                  UNVERIFIED QUOTES
                </div>
                {bundle.audit_report.extraction_warnings.map((w, idx) => (
                  <div
                    key={idx}
                    className="rounded-[6px] bg-[rgba(251,191,36,0.08)] border border-[rgba(251,191,36,0.3)] px-3 py-2 flex items-start gap-2 text-[12px] text-[#FBBF24]"
                  >
                    <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" strokeWidth={1.5} />
                    <span>{w}</span>
                  </div>
                ))}
              </div>
            )}

            {/* Plain-English Policy Checks */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                  POLICY RULES (v{bundle.policy_version})
                </span>
                <span className="font-mono-tech tabular-nums text-[11px] text-[#A1A7B3]">
                  {bundle.policy_evaluation.results.filter((r) => r.passed).length}/
                  {bundle.policy_evaluation.results.length} passed
                </span>
              </div>

              <div className="divide-y divide-[#1E2028] border-y border-[#1E2028]">
                {bundle.policy_evaluation.results.map((rule) => (
                  <div key={rule.rule_id} className="py-2 flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-start gap-1.5">
                        {rule.passed ? (
                          <CheckCircle2
                            className="w-3.5 h-3.5 text-[#34D399] shrink-0 mt-0.5"
                            strokeWidth={1.5}
                          />
                        ) : (
                          <XCircle
                            className="w-3.5 h-3.5 text-[#F87171] shrink-0 mt-0.5"
                            strokeWidth={1.5}
                          />
                        )}
                        <span className="text-[12px] text-[#F3F4F6] leading-snug">
                          {rule.description}
                        </span>
                      </div>
                      <p className="text-[11px] text-[#6B7280] mt-0.5 pl-5">{rule.reason}</p>
                    </div>
                    <span
                      className="font-mono-tech text-[10px] uppercase shrink-0"
                      style={{ color: rule.passed ? "#34D399" : "#F87171" }}
                    >
                      {rule.passed ? "Pass" : rule.action_on_fail === "REJECT" ? "Reject" : "Review"}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {tab === "sources" && (
          <div className="space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                SOURCE RELIABILITY SCORES
              </span>
              <span className="text-[11px] text-[#6B7280]">Auto-calibrated</span>
            </div>

            <div className="divide-y divide-[#1E2028] border-y border-[#1E2028]">
              {sources.map((src) => {
                const isFlashed = flashedSourceId === src.source_id;
                const isPenalized = src.delta_from_base < 0;
                const pct = Math.round(src.trust_weight * 100);
                const basePct = Math.round(src.base_weight * 100);
                return (
                  <div
                    key={`${src.domain_id}-${src.source_id}`}
                    className={`py-2.5 px-2 flex items-center justify-between gap-2 border border-transparent rounded-[4px] ${
                      isFlashed ? "recalibration-flash" : ""
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="text-[13px] text-[#F3F4F6] truncate">
                        {formatSourceName(src.source_id, src.display_name)}
                      </div>
                      <div className="font-mono-tech text-[10px] text-[#6B7280] truncate">
                        Starting trust: {basePct}% ({src.base_weight.toFixed(2)})
                      </div>
                    </div>
                    <div className="text-right font-mono-tech tabular-nums shrink-0">
                      <div
                        className="text-[13px] font-medium"
                        style={{ color: isPenalized ? "#D4AF37" : "#F3F4F6" }}
                      >
                        {pct}%{" "}
                        <span className="text-[11px] text-[#6B7280]">
                          ({src.trust_weight.toFixed(2)})
                        </span>
                      </div>
                      {src.delta_from_base !== 0 && (
                        <div className="text-[10px] text-[#F87171]">
                          {src.delta_from_base > 0 ? "+" : ""}
                          {src.delta_from_base.toFixed(2)} calibrated
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {tab === "proof" && (
          <div className="space-y-3">
            <div className="rounded-[6px] bg-[#090A0C] border border-[#1E2028] p-3 space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                  TAMPER-EVIDENT SHA-256 LINK
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={handleCopyJson}
                    className="h-6 px-2 rounded-[4px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] text-[11px] text-[#A1A7B3] hover:text-[#F3F4F6] inline-flex items-center gap-1 cursor-pointer"
                  >
                    {copiedJson ? (
                      <Check className="w-3 h-3 text-[#34D399]" strokeWidth={1.5} />
                    ) : (
                      <Copy className="w-3 h-3" strokeWidth={1.5} />
                    )}
                    Copy JSON
                  </button>
                  <a
                    href={getBundleExportUrl(bundle.decision_id)}
                    download={`trustchain_proof_${bundle.decision_id}.json`}
                    className="h-6 px-2 rounded-[4px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] text-[11px] text-[#A1A7B3] hover:text-[#F3F4F6] inline-flex items-center gap-1"
                  >
                    <Download className="w-3 h-3" strokeWidth={1.5} />
                    Download
                  </a>
                </div>
              </div>

              <div className="flex items-center gap-1.5 font-mono-tech text-[11px] text-[#A1A7B3]">
                <Link2 className="w-3.5 h-3.5 text-[#D4AF37] shrink-0" strokeWidth={1.5} />
                <span className="text-[#6B7280]">{truncateHash(bundle.prev_hash)}</span>
                <span>→</span>
                <span className="text-[#D4AF37]">{truncateHash(bundle.bundle_hash)}</span>
              </div>
              <p className="text-[11px] text-[#6B7280]">
                Full Evidence Graph DAG (including criterion nodes), input document hashes, and
                audit math are sealed inside this downloadable proof.
              </p>
            </div>

            <pre className="rounded-[6px] bg-[#090A0C] border border-[#1E2028] p-3 font-mono-tech text-[11px] leading-relaxed text-[#A1A7B3] overflow-x-auto max-h-[300px]">
              {JSON.stringify(bundle, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </section>
  );
}
