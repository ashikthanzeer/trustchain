"use client";

import { FilePlus2, PanelLeft, RotateCcw, ShieldCheck } from "lucide-react";
import { formatModelPill } from "@/lib/format";
import type { ActiveModelMetadata, DomainConfig } from "@/lib/types";

interface TopBarProps {
  domains: DomainConfig[];
  selectedDomainId: string;
  onSelectDomain: (domainId: string) => void;
  activeModel: ActiveModelMetadata | null;
  sidebarOpen: boolean;
  onToggleSidebar: () => void;
  busy: boolean;
  onOpenNewEvaluation: () => void;
  onResetDemo: () => void;
}

export function TopBar({
  domains,
  selectedDomainId,
  onSelectDomain,
  activeModel,
  sidebarOpen,
  onToggleSidebar,
  busy,
  onOpenNewEvaluation,
  onResetDemo,
}: TopBarProps) {
  const modelLabel = formatModelPill(activeModel);

  return (
    <header className="h-12 w-full bg-[#111215] border-b border-[#1E2028] px-3 sm:px-4 flex items-center justify-between gap-3 shrink-0">
      {/* Left: Sidebar toggle + Wordmark + Domain Config */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onToggleSidebar}
          title={sidebarOpen ? "Hide navigation sidebar" : "Show navigation sidebar"}
          aria-label="Toggle navigation sidebar"
          className="h-7 w-7 rounded-[6px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] text-[#A1A7B3] hover:text-[#F3F4F6] flex items-center justify-center cursor-pointer tc-interactive shrink-0"
        >
          <PanelLeft className="w-3.5 h-3.5" strokeWidth={1.5} />
        </button>

        <div className="flex items-center gap-2 shrink-0">
          <ShieldCheck className="w-4 h-4 text-[#D4AF37]" strokeWidth={1.5} />
          <span className="font-mono-tech text-[12px] font-medium tracking-[0.08em] text-[#F3F4F6]">
            TRUSTCHAIN // ENGINE
          </span>
        </div>

        <div className="h-4 w-px bg-[#1E2028] hidden sm:block" />

        <div className="flex items-center gap-2 min-w-0">
          <label
            htmlFor="domain-selector"
            className="text-[12px] text-[#6B7280] hidden md:inline shrink-0"
          >
            Workflow
          </label>
          <select
            id="domain-selector"
            value={selectedDomainId}
            onChange={(e) => onSelectDomain(e.target.value)}
            disabled={busy}
            className="h-7 px-2.5 rounded-[6px] bg-[#181A1F] border border-[#2B2E38] text-[13px] text-[#F3F4F6] focus:outline-none focus:border-[#3F4454] tc-interactive max-w-[200px] truncate"
          >
            {domains.map((d) => (
              <option key={d.domain_id} value={d.domain_id} className="bg-[#111215] text-[#F3F4F6]">
                {d.name} v{d.version}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Right: Quiet Model status + New Case + Reset */}
      <div className="flex items-center gap-2 shrink-0">
        <div
          className="hidden md:flex items-center gap-1.5 h-7 px-2.5 rounded-[6px] bg-[#090A0C] border border-[#1E2028]"
          title={
            activeModel
              ? `Extractor: ${activeModel.extraction_model} | Semantic Check: ${activeModel.semantic_model}`
              : "Inference provider status"
          }
        >
          <span
            className="w-1.5 h-1.5 rounded-full"
            style={{
              backgroundColor: activeModel?.fallback_triggered ? "#FBBF24" : "#34D399",
            }}
          />
          <span className="text-[12px] text-[#A1A7B3]">{modelLabel}</span>
        </div>

        <button
          type="button"
          onClick={onOpenNewEvaluation}
          disabled={busy}
          className="h-7 px-3 rounded-[6px] bg-[#EDEDEF] hover:bg-[#F3F4F6] text-[#090A0C] text-[12px] font-medium flex items-center gap-1.5 cursor-pointer disabled:opacity-50 tc-interactive"
        >
          <FilePlus2 className="w-3.5 h-3.5" strokeWidth={1.5} />
          <span>New Case</span>
        </button>

        <button
          type="button"
          onClick={onResetDemo}
          disabled={busy}
          title="Reset all decisions and source trust weights"
          aria-label="Reset demo state"
          className="h-7 w-7 rounded-[6px] bg-[#181A1F] hover:bg-[#22252C] border border-[#2B2E38] text-[#A1A7B3] hover:text-[#F3F4F6] flex items-center justify-center cursor-pointer disabled:opacity-50 tc-interactive"
        >
          <RotateCcw className="w-3.5 h-3.5" strokeWidth={1.5} />
        </button>
      </div>
    </header>
  );
}
