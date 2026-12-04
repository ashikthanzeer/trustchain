"use client";

import { useState } from "react";
import type { AuditReport, ConfidenceBreakdown } from "@/lib/types";

interface ConfidenceMeterProps {
  confidence: ConfidenceBreakdown;
  auditReport?: AuditReport;
}

function fmtSignedPct(val: number): string {
  const pct = (val * 100).toFixed(1);
  if (val > 0) return `+${pct}%`;
  if (val < 0) return `${pct}%`;
  return `0.0%`;
}

export function ConfidenceMeter({ confidence, auditReport }: ConfidenceMeterProps) {
  const [showFormula, setShowFormula] = useState(false);

  const compositePct = Math.round(confidence.composite_score * 1000) / 10;
  const thresholdPct = Math.round(confidence.tau_risk * 1000) / 10;
  const belowThreshold = confidence.composite_score < confidence.tau_risk;

  const covWidth = Math.max(0, Math.min(100, confidence.contrib_coverage * 100));
  const relWidth = Math.max(0, Math.min(100 - covWidth, confidence.contrib_reliability * 100));
  const calWidth = Math.max(
    0,
    Math.min(100 - covWidth - relWidth, Math.max(0, confidence.contrib_calibration) * 100)
  );
  const finalWidth = Math.max(0, Math.min(100, confidence.composite_score * 100));

  const verifiedReq = auditReport?.verified_required_count;
  const totalReq = auditReport?.total_required_count;
  const conflictCount = auditReport?.conflicts.length ?? 0;

  const rows = [
    {
      label: "Document Completeness",
      plainSub:
        typeof verifiedReq === "number" && typeof totalReq === "number"
          ? `${verifiedReq} of ${totalReq} required documents verified`
          : `${(confidence.e_cov * 100).toFixed(0)}% of required fields present`,
      formulaSub: `E_cov · ${(confidence.e_cov * 100).toFixed(0)}% × ${confidence.w_coverage.toFixed(2)}`,
      signed: fmtSignedPct(confidence.contrib_coverage),
      color: "#34D399",
    },
    {
      label: "Source Trust",
      plainSub: `Average source reliability (${Math.round(confidence.s_rel * 100)}%)`,
      formulaSub: `S_rel · ${confidence.s_rel.toFixed(2)} × ${confidence.w_reliability.toFixed(2)}`,
      signed: fmtSignedPct(confidence.contrib_reliability),
      color: "#F3F4F6",
    },
    {
      label: "Conflict Penalty",
      plainSub:
        conflictCount > 0
          ? `${conflictCount} contradiction${conflictCount === 1 ? "" : "s"} deducted`
          : "No contradictions found",
      formulaSub: `P_conf · ${confidence.p_conf.toFixed(2)} × -${confidence.w_conflict.toFixed(2)}`,
      signed: fmtSignedPct(confidence.contrib_conflict),
      color: confidence.contrib_conflict < 0 ? "#F87171" : "#6B7280",
    },
    {
      label: "Past Accuracy",
      plainSub: "Historical track-record adjustment",
      formulaSub: `H_cal · ${confidence.h_cal.toFixed(2)} × ${confidence.w_calibration.toFixed(2)}`,
      signed: fmtSignedPct(confidence.contrib_calibration),
      color: confidence.contrib_calibration < 0 ? "#FBBF24" : "#D4AF37",
    },
  ];

  return (
    <section className="px-4 py-3.5 border-b border-[#1E2028] bg-[#111215]">
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
            TRUST SCORE BREAKDOWN
          </div>
          <div className="mt-1 flex items-baseline gap-2.5">
            <span
              className="font-mono-tech tabular-nums text-[26px] font-medium leading-none tracking-[-0.02em]"
              style={{ color: belowThreshold ? "#FBBF24" : "#34D399" }}
            >
              {compositePct.toFixed(1)}%
            </span>
            <span className="text-[12px] text-[#A1A7B3] tabular-nums">
              Approval Minimum: {thresholdPct.toFixed(0)}%
              {showFormula && (
                <span className="font-mono-tech text-[11px] text-[#6B7280]">
                  {" "}
                  (τ_risk = {confidence.tau_risk.toFixed(2)})
                </span>
              )}
            </span>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setShowFormula((prev) => !prev)}
          className="h-6 px-2 rounded-[4px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] font-mono-tech text-[10px] text-[#A1A7B3] hover:text-[#F3F4F6] cursor-pointer shrink-0"
        >
          {showFormula ? "Hide formula" : "Show formula"}
        </button>
      </div>

      {showFormula && (
        <div className="mt-2 rounded-[4px] bg-[#090A0C] border border-[#1E2028] px-2.5 py-1.5 font-mono-tech text-[10px] text-[#A1A7B3]">
          C = clip(w1·E_cov + w2·S_rel − w3·P_conf + w4·H_cal, 0, 1)
        </div>
      )}

      {/* Segmented horizontal bar (6px height, 2px radius) with vertical Approval Minimum hairline */}
      <div className="mt-3 relative pt-2 pb-1">
        <div className="h-[6px] w-full rounded-[2px] bg-[#181A1F] overflow-hidden flex">
          <div
            style={{
              width: `${Math.min(covWidth, finalWidth)}%`,
              backgroundColor: "#34D399",
            }}
          />
          <div
            style={{
              width: `${Math.max(0, Math.min(relWidth, finalWidth - covWidth))}%`,
              backgroundColor: "#A1A7B3",
            }}
          />
          <div
            style={{
              width: `${Math.max(0, Math.min(calWidth, finalWidth - covWidth - relWidth))}%`,
              backgroundColor: "#D4AF37",
            }}
          />
          {confidence.contrib_conflict < 0 && (
            <div
              style={{
                width: `${Math.min(100 - finalWidth, Math.abs(confidence.contrib_conflict) * 100)}%`,
                backgroundColor: "rgba(248, 113, 113, 0.35)",
              }}
            />
          )}
        </div>

        {/* Vertical hairline Approval Minimum marker */}
        <div
          className="absolute top-0 bottom-0 w-px bg-[#F3F4F6]"
          style={{ left: `${thresholdPct}%` }}
          title={`Approval Minimum: ${thresholdPct}%`}
        />
      </div>

      {/* 4-row plain-English tabular ledger */}
      <div className="mt-2.5 divide-y divide-[#1E2028] border-t border-[#1E2028]">
        {rows.map((row) => (
          <div key={row.label} className="py-2 flex items-center justify-between gap-2 text-[12px]">
            <div className="min-w-0">
              <div className="text-[#F3F4F6] truncate">{row.label}</div>
              <div
                className={`text-[11px] truncate ${
                  showFormula ? "font-mono-tech tabular-nums text-[#6B7280]" : "text-[#6B7280]"
                }`}
              >
                {showFormula ? row.formulaSub : row.plainSub}
              </div>
            </div>
            <span
              className="font-mono-tech tabular-nums text-[13px] font-medium shrink-0"
              style={{ color: row.color }}
            >
              {row.signed}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
