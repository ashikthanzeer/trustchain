"use client";

import { useState } from "react";
import { ArrowRight, CheckCircle2, FlaskConical, ShieldAlert, X } from "lucide-react";
import { submitOutcome } from "@/lib/api";
import { formatRootCauseLabel, formatSourceName, formatVerdict } from "@/lib/format";
import type { DomainConfig, OutcomeAttributionResult, ProofBundle } from "@/lib/types";

interface OutcomeSimulatorDrawerProps {
  open: boolean;
  onClose: () => void;
  bundle: ProofBundle;
  domain: DomainConfig | null;
  onAttributionComplete: (result: OutcomeAttributionResult) => void;
  onRerunAct3: () => void;
}

type PresetMode = "stale_api" | "external_shock" | "confirmed" | "custom";

export function OutcomeSimulatorDrawer({
  open,
  onClose,
  bundle,
  domain,
  onAttributionComplete,
  onRerunAct3,
}: OutcomeSimulatorDrawerProps) {
  const isLoan = bundle.domain_id === "loan_underwriting_v1.2";
  const defaultNegative = domain?.negative_outcomes[0] || "LOAN_DEFAULTED";
  const defaultPositive = domain?.positive_outcomes[0] || "LOAN_REPAID";

  const [preset, setPreset] = useState<PresetMode>(isLoan ? "stale_api" : "external_shock");
  const [actualOutcome, setActualOutcome] = useState<string>(defaultNegative);
  const [customField, setCustomField] = useState<string>(domain?.fields[0]?.name || "monthly_income");
  const [customValue, setCustomValue] = useState<string>("3800");
  const [shockReason, setShockReason] = useState<string>(
    "Sudden employer layoff 4 months after loan approval"
  );
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<OutcomeAttributionResult | null>(null);

  if (!open) return null;

  const handleSelectPreset = (mode: PresetMode) => {
    setPreset(mode);
    setResult(null);
    setError(null);
    if (mode === "stale_api") {
      setActualOutcome(defaultNegative);
      setCustomField("monthly_income");
      setCustomValue("3800");
    } else if (mode === "external_shock") {
      setActualOutcome(defaultNegative);
    } else if (mode === "confirmed") {
      setActualOutcome(defaultPositive);
    } else {
      setActualOutcome(defaultNegative);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      let payload: Parameters<typeof submitOutcome>[0];
      if (preset === "stale_api") {
        payload = {
          decision_id: bundle.decision_id,
          actual_outcome: actualOutcome,
          post_mortem_facts: [
            {
              field_name: "monthly_income",
              verified_value: 3800,
              note: "Post-mortem audit proved the Third-Party Income API returned stale income data",
            },
          ],
          external_shock: false,
        };
      } else if (preset === "external_shock") {
        payload = {
          decision_id: bundle.decision_id,
          actual_outcome: actualOutcome,
          external_shock: true,
          external_shock_reason: shockReason,
        };
      } else if (preset === "confirmed") {
        payload = {
          decision_id: bundle.decision_id,
          actual_outcome: defaultPositive,
          external_shock: false,
        };
      } else {
        const parsedVal =
          customValue.trim() !== "" && !Number.isNaN(Number(customValue))
            ? Number(customValue)
            : customValue.trim();
        payload = {
          decision_id: bundle.decision_id,
          actual_outcome: actualOutcome,
          post_mortem_facts:
            customField && customValue.trim()
              ? [{ field_name: customField, verified_value: parsedVal }]
              : [],
          external_shock: false,
        };
      }

      const res = await submitOutcome(payload);
      setResult(res);
      onAttributionComplete(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit outcome");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-[#090A0C]/80">
      <div className="w-full max-w-[480px] h-full bg-[#111215] border-l border-[#2B2E38] flex flex-col overflow-hidden">
        {/* Drawer Header */}
        <div className="h-12 px-4 border-b border-[#1E2028] flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <FlaskConical className="w-4 h-4 text-[#D4AF37]" strokeWidth={1.5} />
            <span className="text-[13px] font-medium text-[#F3F4F6]">
              Simulate Real-World Outcome
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close outcome simulator"
            className="h-7 w-7 rounded-[6px] hover:bg-[#22252C] text-[#A1A7B3] hover:text-[#F3F4F6] flex items-center justify-center cursor-pointer"
          >
            <X className="w-4 h-4" strokeWidth={1.5} />
          </button>
        </div>

        {/* Drawer Body */}
        <div className="flex-1 overflow-y-auto p-4 space-y-5">
          <div className="rounded-[8px] bg-[#181A1F] border border-[#1E2028] px-3.5 py-2.5 flex items-center justify-between text-[12px]">
            <div className="min-w-0">
              <div className="text-[11px] text-[#6B7280]">Case Under Review</div>
              <div className="text-[13px] font-medium text-[#F3F4F6] mt-0.5 truncate">
                {bundle.scenario_label || bundle.decision_id}
              </div>
            </div>
            <div className="text-right shrink-0">
              <div className="text-[11px] text-[#6B7280]">Original Decision</div>
              <div className="font-mono-tech tabular-nums text-[#F3F4F6] mt-0.5">
                {formatVerdict(bundle.verdict)} · {(bundle.confidence.composite_score * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <div className="text-[12px] font-medium text-[#A1A7B3]">
                What happened after this decision?
              </div>
              <div className="grid grid-cols-1 gap-2">
                {isLoan && (
                  <button
                    type="button"
                    onClick={() => handleSelectPreset("stale_api")}
                    className={`text-left px-3 py-2.5 rounded-[6px] border cursor-pointer ${
                      preset === "stale_api"
                        ? "bg-[#181A1F] border-[#D4AF37] text-[#F3F4F6]"
                        : "bg-[#090A0C] border-[#1E2028] text-[#A1A7B3] hover:border-[#2B2E38]"
                    }`}
                  >
                    <div className="text-[13px] font-medium">
                      Loan Defaulted — Bad Third-Party Income Data
                    </div>
                    <div className="text-[11px] text-[#6B7280] mt-0.5">
                      Audit found true monthly income was $3,800 (the API reported $7,500). Lowers
                      that source&apos;s trust score safely.
                    </div>
                  </button>
                )}

                <button
                  type="button"
                  onClick={() => handleSelectPreset("external_shock")}
                  className={`text-left px-3 py-2.5 rounded-[6px] border cursor-pointer ${
                    preset === "external_shock"
                      ? "bg-[#181A1F] border-[#D4AF37] text-[#F3F4F6]"
                      : "bg-[#090A0C] border-[#1E2028] text-[#A1A7B3] hover:border-[#2B2E38]"
                  }`}
                >
                  <div className="text-[13px] font-medium">
                    Loan Defaulted — Unforeseeable Job Loss
                  </div>
                  <div className="text-[11px] text-[#6B7280] mt-0.5">
                    Sudden external shock after approval. Tagged as External Shock with zero
                    penalty to data sources.
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => handleSelectPreset("confirmed")}
                  className={`text-left px-3 py-2.5 rounded-[6px] border cursor-pointer ${
                    preset === "confirmed"
                      ? "bg-[#181A1F] border-[#34D399] text-[#F3F4F6]"
                      : "bg-[#090A0C] border-[#1E2028] text-[#A1A7B3] hover:border-[#2B2E38]"
                  }`}
                >
                  <div className="text-[13px] font-medium">Positive Outcome (Loan Repaid)</div>
                  <div className="text-[11px] text-[#6B7280] mt-0.5">
                    Confirms the decision was accurate; no error attributed.
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => handleSelectPreset("custom")}
                  className={`text-left px-3 py-2.5 rounded-[6px] border cursor-pointer ${
                    preset === "custom"
                      ? "bg-[#181A1F] border-[#3F4454] text-[#F3F4F6]"
                      : "bg-[#090A0C] border-[#1E2028] text-[#A1A7B3] hover:border-[#2B2E38]"
                  }`}
                >
                  <div className="text-[13px] font-medium">Custom Post-Mortem Finding</div>
                  <div className="text-[11px] text-[#6B7280] mt-0.5">
                    Enter your own outcome and verified post-mortem value.
                  </div>
                </button>
              </div>
            </div>

            {preset === "external_shock" && (
              <div className="space-y-1.5">
                <label className="block text-[11px] text-[#6B7280]">
                  External event description
                </label>
                <input
                  type="text"
                  value={shockReason}
                  onChange={(e) => setShockReason(e.target.value)}
                  className="w-full h-9 px-3 rounded-[6px] bg-[#090A0C] border border-[#2B2E38] text-[13px] text-[#F3F4F6] focus:outline-none focus:border-[#3F4454]"
                />
              </div>
            )}

            {preset === "custom" && (
              <div className="space-y-3 rounded-[8px] bg-[#090A0C] border border-[#1E2028] p-3">
                <div className="space-y-1">
                  <label className="block text-[11px] text-[#6B7280]">Actual Outcome</label>
                  <select
                    value={actualOutcome}
                    onChange={(e) => setActualOutcome(e.target.value)}
                    className="w-full h-8 px-2.5 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] text-[12px] text-[#F3F4F6]"
                  >
                    {(domain?.negative_outcomes || ["LOAN_DEFAULTED"]).map((o) => (
                      <option key={o} value={o}>
                        {o} (Negative)
                      </option>
                    ))}
                    {(domain?.positive_outcomes || ["LOAN_REPAID"]).map((o) => (
                      <option key={o} value={o}>
                        {o} (Positive)
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] text-[#6B7280]">Verified Field</label>
                    <select
                      value={customField}
                      onChange={(e) => setCustomField(e.target.value)}
                      className="w-full h-8 px-2 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] text-[12px] text-[#F3F4F6]"
                    >
                      <option value="">None (Policy/Conflict)</option>
                      {(domain?.fields || []).map((f) => (
                        <option key={f.name} value={f.name}>
                          {f.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-1">
                    <label className="block text-[11px] text-[#6B7280]">True Value Found</label>
                    <input
                      type="text"
                      value={customValue}
                      onChange={(e) => setCustomValue(e.target.value)}
                      placeholder="e.g. 3800"
                      className="w-full h-8 px-2.5 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] font-mono-tech text-[12px] text-[#F3F4F6]"
                    />
                  </div>
                </div>
              </div>
            )}

            {error && (
              <div className="rounded-[6px] bg-[rgba(248,113,113,0.12)] border border-[#F87171]/40 px-3 py-2 text-[12px] text-[#F87171]">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full h-9 rounded-[6px] bg-[#EDEDEF] hover:bg-[#F3F4F6] text-[#090A0C] text-[13px] font-medium cursor-pointer disabled:opacity-50 tc-interactive"
            >
              {submitting ? "Tracing Root Cause..." : "Record Outcome & Trace Root Cause"}
            </button>
          </form>

          {/* Plain-English + Technical Attribution Diff */}
          {result && (
            <div
              key={result.event_id}
              className={`rounded-[8px] bg-[#181A1F] border border-[#2B2E38] p-3.5 space-y-3 ${
                result.weight_delta ? "recalibration-flash" : ""
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[11px] text-[#6B7280]">Root Cause Identified</div>
                  <div className="text-[14px] font-medium text-[#F3F4F6] mt-0.5">
                    {formatRootCauseLabel(result.root_cause)}
                  </div>
                </div>
                <span
                  className="font-mono-tech text-[10px] font-medium px-2 py-0.5 rounded-[4px] border shrink-0"
                  style={{
                    color:
                      result.root_cause === "DATA_SOURCE_ERROR"
                        ? "#F87171"
                        : result.root_cause === "EXTERNAL_SHOCK"
                          ? "#FBBF24"
                          : result.mismatch
                            ? "#FBBF24"
                            : "#34D399",
                    borderColor:
                      result.root_cause === "DATA_SOURCE_ERROR"
                        ? "rgba(248,113,113,0.4)"
                        : result.root_cause === "EXTERNAL_SHOCK"
                          ? "rgba(251,191,36,0.4)"
                          : "rgba(52,211,153,0.4)",
                    backgroundColor:
                      result.root_cause === "DATA_SOURCE_ERROR"
                        ? "rgba(248,113,113,0.12)"
                        : result.root_cause === "EXTERNAL_SHOCK"
                          ? "rgba(251,191,36,0.12)"
                          : "rgba(52,211,153,0.12)",
                  }}
                >
                  {result.root_cause || "CONFIRMED"}
                </span>
              </div>

              <p className="text-[12px] text-[#A1A7B3] leading-relaxed">{result.explanation}</p>

              {result.weight_delta ? (
                <div className="rounded-[6px] bg-[#090A0C] border border-[#D4AF37]/60 px-3 py-2.5 space-y-1">
                  <div className="flex items-center gap-1.5 font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#D4AF37]">
                    <ShieldAlert className="w-3.5 h-3.5" strokeWidth={1.5} />
                    SOURCE TRUST RECALIBRATED
                  </div>
                  <div className="text-[13px] text-[#F3F4F6]">
                    {formatSourceName(result.weight_delta.source_id)}
                  </div>
                  <div className="font-mono-tech tabular-nums text-[12px] text-[#A1A7B3]">
                    {result.weight_delta.source_id}: {result.weight_delta.old_weight.toFixed(2)} →{" "}
                    <span className="text-[#D4AF37] font-medium">
                      {result.weight_delta.new_weight.toFixed(2)}
                    </span>{" "}
                    <span className="text-[#F87171]">
                      ({result.weight_delta.delta.toFixed(2)})
                    </span>
                  </div>
                  {result.weight_delta.capped && (
                    <div className="text-[11px] text-[#6B7280]">
                      Penalty capped at -0.12 per event to prevent overreaction.
                    </div>
                  )}
                </div>
              ) : (
                <div className="rounded-[6px] bg-[#090A0C] border border-[#1E2028] px-3 py-2 flex items-center gap-2 text-[12px] text-[#A1A7B3]">
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#34D399] shrink-0" strokeWidth={1.5} />
                  <span>All source trust weights preserved (0.00 change).</span>
                </div>
              )}

              {result.weight_delta && isLoan && (
                <button
                  type="button"
                  onClick={() => {
                    onClose();
                    onRerunAct3();
                  }}
                  className="w-full h-9 rounded-[6px] bg-[#EDEDEF] hover:bg-[#F3F4F6] text-[#090A0C] text-[12px] font-medium inline-flex items-center justify-center gap-1.5 cursor-pointer tc-interactive"
                >
                  <span>Re-Run Similar Case with Updated Trust</span>
                  <ArrowRight className="w-3.5 h-3.5" strokeWidth={1.5} />
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
