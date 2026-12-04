"use client";

import { useEffect, useState } from "react";
import { FileText, Plus, Trash2, Upload, X } from "lucide-react";
import { submitTextDecision, uploadDecisionFiles } from "@/lib/api";
import type { DomainConfig, ProofBundle } from "@/lib/types";

interface EvaluationDrawerProps {
  open: boolean;
  onClose: () => void;
  domain: DomainConfig | null;
  onEvaluated: (bundle: ProofBundle) => void;
}

interface TextDocDraft {
  source_id: string;
  content: string;
}

export function EvaluationDrawer({ open, onClose, domain, onEvaluated }: EvaluationDrawerProps) {
  const defaultSource = domain?.sources[0]?.source_id || "";
  const [mode, setMode] = useState<"text" | "upload">("text");
  const [scenarioLabel, setScenarioLabel] = useState("");
  const [docs, setDocs] = useState<TextDocDraft[]>([{ source_id: defaultSource, content: "" }]);
  const [uploadItems, setUploadItems] = useState<Array<{ source_id: string; file: File }>>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!domain) return;
    const initialSource = domain.sources[0]?.source_id || "";
    setDocs([{ source_id: initialSource, content: "" }]);
    setUploadItems([]);
    setScenarioLabel("");
    setError(null);
  }, [domain?.domain_id]);

  if (!open || !domain) return null;

  const handleAddDoc = () => {
    const nextSource =
      domain.sources[docs.length % domain.sources.length]?.source_id || defaultSource;
    setDocs([...docs, { source_id: nextSource, content: "" }]);
  };

  const handleRemoveDoc = (idx: number) => {
    setDocs(docs.filter((_, i) => i !== idx));
  };

  const handleFilePick = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    const mapped = files.map((file, i) => ({
      source_id: domain.sources[(uploadItems.length + i) % domain.sources.length]?.source_id || defaultSource,
      file,
    }));
    setUploadItems((prev) => [...prev, ...mapped]);
    e.target.value = "";
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      let bundle: ProofBundle;
      if (mode === "text") {
        const nonEmpty = docs.filter((d) => d.content.trim().length > 0);
        if (nonEmpty.length === 0) {
          throw new Error("Provide at least one document with non-empty text.");
        }
        bundle = await submitTextDecision({
          domain_id: domain.domain_id,
          scenario_label: scenarioLabel.trim() || "Custom Evaluation",
          documents: nonEmpty.map((d) => ({
            source_id: d.source_id,
            content: d.content,
            content_type: d.content.trim().startsWith("{") ? "application/json" : "text/plain",
          })),
        });
      } else {
        if (uploadItems.length === 0) {
          throw new Error("Select at least one PDF, TXT, or JSON file to upload.");
        }
        bundle = await uploadDecisionFiles({
          domain_id: domain.domain_id,
          scenario_label: scenarioLabel.trim() || "Custom Upload Evaluation",
          items: uploadItems,
        });
      }
      onEvaluated(bundle);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evaluation failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-[#090A0C]/80">
      <div className="w-full max-w-[540px] h-full bg-[#111215] border-l border-[#2B2E38] flex flex-col overflow-hidden">
        <div className="h-12 px-4 border-b border-[#1E2028] flex items-center justify-between shrink-0">
          <span className="font-mono-tech text-[11px] uppercase tracking-[0.08em] text-[#F3F4F6]">
            NEW EVALUATION // {domain.name.toUpperCase()} v{domain.version}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="h-7 w-7 rounded-[6px] hover:bg-[#22252C] text-[#A1A7B3] hover:text-[#F3F4F6] flex items-center justify-center cursor-pointer"
          >
            <X className="w-4 h-4" strokeWidth={1.5} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex-1 overflow-y-auto p-4 space-y-4">
          {/* Instant Mode Tabs */}
          <div className="flex rounded-[6px] bg-[#090A0C] border border-[#2B2E38] p-0.5">
            <button
              type="button"
              onClick={() => setMode("text")}
              className={`flex-1 h-7 rounded-[4px] font-mono-tech text-[11px] flex items-center justify-center gap-1.5 cursor-pointer ${
                mode === "text" ? "bg-[#EDEDEF] text-[#090A0C] font-medium" : "text-[#A1A7B3]"
              }`}
            >
              <FileText className="w-3.5 h-3.5" strokeWidth={1.5} />
              Text / JSON Evidence
            </button>
            <button
              type="button"
              onClick={() => setMode("upload")}
              className={`flex-1 h-7 rounded-[4px] font-mono-tech text-[11px] flex items-center justify-center gap-1.5 cursor-pointer ${
                mode === "upload" ? "bg-[#EDEDEF] text-[#090A0C] font-medium" : "text-[#A1A7B3]"
              }`}
            >
              <Upload className="w-3.5 h-3.5" strokeWidth={1.5} />
              Upload PDF / Files
            </button>
          </div>

          <div className="space-y-1">
            <label className="block font-mono-tech text-[10px] uppercase tracking-[0.08em] text-[#6B7280]">
              CASE LABEL
            </label>
            <input
              type="text"
              value={scenarioLabel}
              onChange={(e) => setScenarioLabel(e.target.value)}
              placeholder={`e.g., ${domain.name} Case #1042`}
              className="w-full h-8 px-3 rounded-[6px] bg-[#090A0C] border border-[#2B2E38] text-[13px] text-[#F3F4F6] placeholder:text-[#6B7280] focus:outline-none focus:border-[#3F4454]"
            />
          </div>

          {mode === "text" ? (
            <div className="space-y-3">
              {docs.map((doc, idx) => (
                <div
                  key={idx}
                  className="rounded-[8px] bg-[#090A0C] border border-[#1E2028] p-3 space-y-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <select
                      value={doc.source_id}
                      onChange={(e) => {
                        const updated = [...docs];
                        updated[idx] = { ...updated[idx], source_id: e.target.value };
                        setDocs(updated);
                      }}
                      className="h-7 px-2 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] font-mono-tech text-[11px] text-[#F3F4F6]"
                    >
                      {domain.sources.map((s) => (
                        <option key={s.source_id} value={s.source_id}>
                          {s.display_name} ({s.source_id})
                        </option>
                      ))}
                    </select>
                    {docs.length > 1 && (
                      <button
                        type="button"
                        onClick={() => handleRemoveDoc(idx)}
                        className="text-[#6B7280] hover:text-[#F87171] cursor-pointer"
                      >
                        <Trash2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                      </button>
                    )}
                  </div>
                  <textarea
                    rows={4}
                    value={doc.content}
                    onChange={(e) => {
                      const updated = [...docs];
                      updated[idx] = { ...updated[idx], content: e.target.value };
                      setDocs(updated);
                    }}
                    placeholder="Paste raw document text or JSON..."
                    className="w-full rounded-[6px] bg-[#111215] border border-[#2B2E38] p-2.5 font-mono-tech text-[12px] text-[#F3F4F6] placeholder:text-[#6B7280] focus:outline-none focus:border-[#3F4454]"
                  />
                </div>
              ))}

              <button
                type="button"
                onClick={handleAddDoc}
                className="h-7 px-2.5 rounded-[6px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] text-[12px] text-[#A1A7B3] hover:text-[#F3F4F6] inline-flex items-center gap-1.5 cursor-pointer tc-interactive"
              >
                <Plus className="w-3.5 h-3.5" strokeWidth={1.5} />
                Add Source Document
              </button>
            </div>
          ) : (
            <div className="space-y-3">
              <label className="block rounded-[8px] border border-dashed border-[#2B2E38] hover:border-[#3F4454] bg-[#090A0C] p-5 text-center cursor-pointer tc-interactive">
                <Upload className="w-5 h-5 text-[#A1A7B3] mx-auto" strokeWidth={1.5} />
                <div className="mt-2 text-[13px] text-[#F3F4F6]">
                  Select PDF, TXT, or JSON documents
                </div>
                <div className="mt-0.5 text-[11px] text-[#6B7280]">
                  Parsed locally via pypdf without external OCR
                </div>
                <input
                  type="file"
                  multiple
                  accept=".pdf,.txt,.json,application/pdf,text/plain,application/json"
                  onChange={handleFilePick}
                  className="hidden"
                />
              </label>

              {uploadItems.map((item, idx) => (
                <div
                  key={`${item.file.name}-${idx}`}
                  className="rounded-[6px] bg-[#090A0C] border border-[#1E2028] px-3 py-2 flex items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    <div className="text-[12px] text-[#F3F4F6] truncate">{item.file.name}</div>
                    <div className="font-mono-tech text-[10px] text-[#6B7280]">
                      {(item.file.size / 1024).toFixed(1)} KB
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={item.source_id}
                      onChange={(e) => {
                        const next = [...uploadItems];
                        next[idx] = { ...next[idx], source_id: e.target.value };
                        setUploadItems(next);
                      }}
                      className="h-7 px-2 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] font-mono-tech text-[11px] text-[#F3F4F6]"
                    >
                      {domain.sources.map((s) => (
                        <option key={s.source_id} value={s.source_id}>
                          {s.display_name}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => setUploadItems(uploadItems.filter((_, i) => i !== idx))}
                      className="text-[#6B7280] hover:text-[#F87171] cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                    </button>
                  </div>
                </div>
              ))}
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
            {submitting ? "Executing 6-Layer Audit Pipeline..." : "Run Self-Auditing Evaluation"}
          </button>
        </form>
      </div>
    </div>
  );
}
