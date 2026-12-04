"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, ClipboardCheck, Plus, ShieldAlert, Trash2, X } from "lucide-react";
import { submitOutcome } from "@/lib/api";
import { formatRootCauseLabel, formatSourceName, formatVerdict } from "@/lib/format";
import type { DomainConfig, OutcomeAttributionResult, ProofBundle } from "@/lib/types";

interface OutcomeSimulatorDrawerProps {
  open: boolean;
  onClose: () => void;
  bundle: ProofBundle;
  domain: DomainConfig | null;
  onAttributionComplete: (result: OutcomeAttributionResult) => void;
}

interface PostMortemFactDraft {
  field_name: string;
  verified_value: string;
  note: string;
}

export function OutcomeSimulatorDrawer({
  open,
  onClose,
  bundle,
  domain,
  onAttributionComplete,
}: OutcomeSimulatorDrawerProps) {
  const defaultNegative = domain?.negative_outcomes[0] || "LOAN_DEFAULTED";
  const defaultField = domain?.fields[0]?.name || "";

  const [actualOutcome, setActualOutcome] = useState<string>(defaultNegative);
  const [externalShock, setExternalShock] = useState<boolean>(false);
  const [shockReason, setShockReason] = useState<string>("");
  const [notes, setNotes] = useState<string>("");
  const [facts, setFacts] = useState<PostMortemFactDraft[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<OutcomeAttributionResult | null>(null);

  useEffect(() => {
    setActualOutcome(domain?.negative_outcomes[0] || "LOAN_DEFAULTED");
    setExternalShock(false);
    setShockReason("");
    setNotes("");
    setFacts([]);
    setError(null);
    setResult(null);
  }, [bundle.decision_id, domain]);

  if (!open) return null;

  const handleAddFact = () => {
    setFacts((prev) => [
      ...prev,
      { field_name: defaultField, verified_value: "", note: "" },
    ]);
  };

  const handleRemoveFact = (idx: number) => {
    setFacts((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    try {
      const parsedFacts = facts
        .filter((f) => f.field_name && f.verified_value.trim() !== "")
        .map((f) => {
          const raw = f.verified_value.trim();
          const parsedVal = !Number.isNaN(Number(raw)) ? Number(raw) : raw;
          return {
            field_name: f.field_name,
            verified_value: parsedVal,
            note: f.note.trim() || undefined,
          };
        });

      const res = await submitOutcome({
        decision_id: bundle.decision_id,
        actual_outcome: actualOutcome,
        post_mortem_facts: externalShock ? [] : parsedFacts,
        external_shock: externalShock,
        external_shock_reason: externalShock ? shockReason.trim() || undefined : undefined,
        notes: notes.trim() || undefined,
      });
      setResult(res);
      onAttributionComplete(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record outcome");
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
            <ClipboardCheck className="w-4 h-4 text-[#D4AF37]" strokeWidth={1.5} />
            <span className="text-[13px] font-medium text-[#F3F4F6]">
              Record Post-Decision Outcome
            </span>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close outcome drawer"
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
            {/* Observed Real-World Outcome */}
            <div className="space-y-1.5">
              <label className="block font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                OBSERVED OUTCOME
              </label>
              <select
                value={actualOutcome}
                onChange={(e) => {
                  setActualOutcome(e.target.value);
                  setResult(null);
                }}
                className="w-full h-9 px-3 rounded-[6px] bg-[#090A0C] border border-[#2B2E38] text-[13px] text-[#F3F4F6] focus:outline-none focus:border-[#3F4454]"
              >
                <optgroup label="Negative Outcomes" className="bg-[#111215]">
                  {(domain?.negative_outcomes || ["LOAN_DEFAULTED"]).map((o) => (
                    <option key={o} value={o} className="bg-[#111215]">
                      {o}
                    </option>
                  ))}
                </optgroup>
                <optgroup label="Positive Outcomes" className="bg-[#111215]">
                  {(domain?.positive_outcomes || ["LOAN_REPAID"]).map((o) => (
                    <option key={o} value={o} className="bg-[#111215]">
                      {o}
                    </option>
                  ))}
                </optgroup>
              </select>
            </div>

            {/* External Shock Protection Toggle */}
            <label className="flex items-start gap-2.5 rounded-[8px] bg-[#090A0C] border border-[#1E2028] p-3 cursor-pointer">
              <input
                type="checkbox"
                checked={externalShock}
                onChange={(e) => {
                  setExternalShock(e.target.checked);
                  setResult(null);
                }}
                className="mt-0.5 accent-[#D4AF37]"
              />
              <div className="space-y-0.5">
                <div className="text-[12px] font-medium text-[#F3F4F6]">
                  Unforeseeable External Shock
                </div>
                <div className="text-[11px] text-[#6B7280] leading-snug">
                  Tag post-decision macro or external events so source reliability weights are
                  preserved with 0.00 penalty.
                </div>
              </div>
            </label>

            {externalShock ? (
              <div className="space-y-1.5">
                <label className="block font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                  EXTERNAL EVENT REASON
                </label>
                <input
                  type="text"
                  value={shockReason}
                  onChange={(e) => setShockReason(e.target.value)}
                  placeholder="e.g., Unforeseen employer layoff or macro market event"
                  className="w-full h-9 px-3 rounded-[6px] bg-[#090A0C] border border-[#2B2E38] text-[13px] text-[#F3F4F6] placeholder:text-[#6B7280] focus:outline-none focus:border-[#3F4454]"
                />
              </div>
            ) : (
              /* Post-Mortem Verified Facts */
              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                    POST-MORTEM VERIFIED FACTS (OPTIONAL)
                  </span>
                  <button
                    type="button"
                    onClick={handleAddFact}
                    className="h-6 px-2 rounded-[4px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] text-[11px] text-[#A1A7B3] hover:text-[#F3F4F6] inline-flex items-center gap-1 cursor-pointer tc-interactive"
                  >
                    <Plus className="w-3 h-3" strokeWidth={1.5} />
                    Add Fact
                  </button>
                </div>

                {facts.length === 0 ? (
                  <p className="text-[11px] text-[#6B7280] leading-relaxed">
                    Add verified post-mortem field values if an audit disproved a source claim. Leave
                    empty to attribute conflict mishandling, policy gaps, or outcome confirmation.
                  </p>
                ) : (
                  <div className="space-y-2">
                    {facts.map((fact, idx) => (
                      <div
                        key={idx}
                        className="rounded-[6px] bg-[#090A0C] border border-[#1E2028] p-2.5 space-y-2"
                      >
                        <div className="flex items-center gap-2">
                          <select
                            value={fact.field_name}
                            onChange={(e) => {
                              const next = [...facts];
                              next[idx] = { ...next[idx], field_name: e.target.value };
                              setFacts(next);
                            }}
                            className="flex-1 h-8 px-2 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] text-[12px] text-[#F3F4F6]"
                          >
                            {(domain?.fields || []).map((f) => (
                              <option key={f.name} value={f.name}>
                                {f.label}
                              </option>
                            ))}
                          </select>
                          <input
                            type="text"
                            value={fact.verified_value}
                            onChange={(e) => {
                              const next = [...facts];
                              next[idx] = { ...next[idx], verified_value: e.target.value };
                              setFacts(next);
                            }}
                            placeholder="Verified value"
                            className="w-[140px] h-8 px-2.5 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] font-mono-tech text-[12px] text-[#F3F4F6] placeholder:text-[#6B7280]"
                          />
                          <button
                            type="button"
                            onClick={() => handleRemoveFact(idx)}
                            aria-label="Remove fact"
                            className="text-[#6B7280] hover:text-[#F87171] cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                          </button>
                        </div>
                        <input
                          type="text"
                          value={fact.note}
                          onChange={(e) => {
                            const next = [...facts];
                            next[idx] = { ...next[idx], note: e.target.value };
                            setFacts(next);
                          }}
                          placeholder="Audit note (optional)"
                          className="w-full h-7 px-2.5 rounded-[4px] bg-[#111215] border border-[#1E2028] text-[11px] text-[#A1A7B3] placeholder:text-[#6B7280]"
                        />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Reviewer Notes */}
            <div className="space-y-1.5">
              <label className="block font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
                AUDIT NOTES (OPTIONAL)
              </label>
              <textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Additional post-mortem context..."
                className="w-full rounded-[6px] bg-[#090A0C] border border-[#2B2E38] p-2.5 text-[12px] text-[#F3F4F6] placeholder:text-[#6B7280] focus:outline-none focus:border-[#3F4454]"
              />
            </div>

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

          {/* Attribution Result */}
          {result && (
            <div
              key={result.event_id}
              className={`rounded-[8px] bg-[#181A1F] border border-[#2B2E38] p-3.5 space-y-3 ${result.weight_delta ? "recalibration-flash" : ""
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
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
