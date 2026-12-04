"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  FilePlus2,
  Link2,
  ShieldCheck,
} from "lucide-react";
import { ConfidenceMeter } from "@/components/ConfidenceMeter";
import { EvaluationDrawer } from "@/components/EvaluationDrawer";
import { EvidenceGraph } from "@/components/EvidenceGraph";
import { NavigationSidebar } from "@/components/NavigationSidebar";
import { OutcomeSimulatorDrawer } from "@/components/OutcomeSimulatorDrawer";
import { ProofLedgerPanel } from "@/components/ProofLedgerPanel";
import { TopBar } from "@/components/TopBar";
import { VerifiedProofBadge } from "@/components/VerifiedProofBadge";
import {
  fetchBundleById,
  fetchBundles,
  fetchDomains,
  fetchHealth,
  fetchSources,
  truncateHash,
  verifyChain,
} from "@/lib/api";
import { formatSourceName } from "@/lib/format";
import type {
  ActiveModelMetadata,
  ChainVerificationResult,
  DomainConfig,
  OutcomeAttributionResult,
  ProofBundle,
  ProofBundleSummary,
  SourceTrustRecord,
} from "@/lib/types";

export default function DecisionInspectorPage() {
  const [domains, setDomains] = useState<DomainConfig[]>([]);
  const [selectedDomainId, setSelectedDomainId] = useState<string>("loan_underwriting_v1.2");
  const [activeModel, setActiveModel] = useState<ActiveModelMetadata | null>(null);
  const [bundle, setBundle] = useState<ProofBundle | null>(null);
  const [bundles, setBundles] = useState<ProofBundleSummary[]>([]);
  const [sources, setSources] = useState<SourceTrustRecord[]>([]);
  const [chainStatus, setChainStatus] = useState<ChainVerificationResult | null>(null);

  const [sidebarOpen, setSidebarOpen] = useState<boolean>(true);
  const [expanded, setExpanded] = useState<boolean>(false);
  const [outcomeDrawerOpen, setOutcomeDrawerOpen] = useState<boolean>(false);
  const [evalDrawerOpen, setEvalDrawerOpen] = useState<boolean>(false);
  const [flashedSourceId, setFlashedSourceId] = useState<string | null>(null);
  const [lastAttribution, setLastAttribution] = useState<OutcomeAttributionResult | null>(null);

  const [busy, setBusy] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const activeDomain = domains.find((d) => d.domain_id === selectedDomainId) || domains[0] || null;

  // Collapse sidebar initially on narrow viewports (<1024px)
  useEffect(() => {
    if (typeof window !== "undefined" && window.innerWidth < 1024) {
      setSidebarOpen(false);
    }
  }, []);

  const refreshMetadata = useCallback(async (domainId: string) => {
    const [bundleList, sourceList, chain] = await Promise.all([
      fetchBundles(50),
      fetchSources(domainId),
      verifyChain(),
    ]);
    setBundles(bundleList);
    setSources(sourceList);
    setChainStatus(chain);
  }, []);

  const applyBundle = useCallback(
    async (nextBundle: ProofBundle) => {
      setBundle(nextBundle);
      setSelectedDomainId(nextBundle.domain_id);
      setActiveModel(nextBundle.model_metadata);

      // Exception-First UX: clean APPROVE/REJECT with 0 conflicts stays collapsed; escalations auto-expand
      const isCleanCollapsed =
        (nextBundle.verdict === "APPROVE" || nextBundle.verdict === "REJECT") &&
        nextBundle.audit_report.conflicts.length === 0;
      setExpanded(!isCleanCollapsed);

      await refreshMetadata(nextBundle.domain_id);
    },
    [refreshMetadata]
  );

  // Initial bootstrap: load domains, health, and latest persisted Proof Bundle if any exist
  useEffect(() => {
    let mounted = true;
    async function init() {
      setBusy(true);
      setError(null);
      try {
        const [domainList, health, existingBundles] = await Promise.all([
          fetchDomains(),
          fetchHealth(),
          fetchBundles(50),
        ]);
        if (!mounted) return;
        setDomains(domainList);
        setActiveModel(health.model);

        const defaultDomainId = domainList[0]?.domain_id || "loan_underwriting_v1.2";
        if (existingBundles.length > 0) {
          const latest = await fetchBundleById(existingBundles[0].decision_id);
          if (!mounted) return;
          await applyBundle(latest);
        } else {
          setSelectedDomainId(defaultDomainId);
          await refreshMetadata(defaultDomainId);
        }
      } catch (err) {
        if (mounted) {
          setError(
            err instanceof Error
              ? `Backend unreachable: ${err.message}. Verify NEXT_PUBLIC_API_URL and backend availability.`
              : "Failed to initialize TrustChain Inspector."
          );
        }
      } finally {
        if (mounted) setBusy(false);
      }
    }
    init();
    return () => {
      mounted = false;
    };
  }, [applyBundle, refreshMetadata]);

  const handleSelectDomain = async (domainId: string) => {
    setSelectedDomainId(domainId);
    try {
      const sourceList = await fetchSources(domainId);
      setSources(sourceList);
    } catch {
      // ignore transient error
    }
  };

  const handleSelectBundle = useCallback(
    async (decisionId: string) => {
      setBusy(true);
      setError(null);
      setLastAttribution(null);
      try {
        const loaded = await fetchBundleById(decisionId);
        await applyBundle(loaded);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load Proof Bundle");
      } finally {
        setBusy(false);
      }
    },
    [applyBundle]
  );

  const handleAttributionComplete = async (res: OutcomeAttributionResult) => {
    setLastAttribution(res);
    if (res.weight_delta?.source_id) {
      setFlashedSourceId(res.weight_delta.source_id);
      setTimeout(() => setFlashedSourceId(null), 900);
    }
    if (bundle) {
      await refreshMetadata(bundle.domain_id);
    }
  };

  const handleVerifyChain = async () => {
    try {
      const status = await verifyChain();
      setChainStatus(status);
    } catch {
      // ignore
    }
  };

  // Keyboard navigation: ArrowUp/ArrowDown for decisions, Escape to close drawers
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        if (outcomeDrawerOpen) {
          setOutcomeDrawerOpen(false);
          return;
        }
        if (evalDrawerOpen) {
          setEvalDrawerOpen(false);
          return;
        }
      }

      if (outcomeDrawerOpen || evalDrawerOpen || busy) return;
      if (event.metaKey || event.ctrlKey || event.altKey) return;

      const target = event.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable)
      ) {
        return;
      }

      if ((event.key === "ArrowDown" || event.key === "ArrowUp") && bundles.length > 1) {
        const currentIdx = bundles.findIndex((b) => b.decision_id === bundle?.decision_id);
        if (currentIdx === -1) return;
        const nextIdx =
          event.key === "ArrowDown"
            ? Math.min(bundles.length - 1, currentIdx + 1)
            : Math.max(0, currentIdx - 1);
        if (nextIdx !== currentIdx) {
          event.preventDefault();
          void handleSelectBundle(bundles[nextIdx].decision_id);
        }
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [bundle, bundles, busy, evalDrawerOpen, handleSelectBundle, outcomeDrawerOpen]);

  return (
    <div className="h-screen flex flex-col bg-[#090A0C] text-[#F3F4F6] overflow-hidden">
      <TopBar
        domains={domains}
        selectedDomainId={selectedDomainId}
        onSelectDomain={handleSelectDomain}
        activeModel={activeModel}
        sidebarOpen={sidebarOpen}
        onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        busy={busy}
        onOpenNewEvaluation={() => setEvalDrawerOpen(true)}
      />

      <div className="flex-1 flex min-h-0 overflow-hidden">
        <NavigationSidebar
          open={sidebarOpen}
          activeDecisionId={bundle?.decision_id || null}
          bundles={bundles}
          chainStatus={chainStatus}
          busy={busy}
          onSelectBundle={(id) => void handleSelectBundle(id)}
          onOpenNewEvaluation={() => setEvalDrawerOpen(true)}
          onVerifyChain={() => void handleVerifyChain()}
        />

        <main className="flex-1 flex flex-col min-w-0 min-h-0 overflow-y-auto">
          {error && (
            <div className="mx-4 mt-3 rounded-[6px] bg-[rgba(248,113,113,0.12)] border border-[#F87171]/40 px-4 py-2.5 flex items-center gap-2 text-[13px] text-[#F87171]">
              <AlertCircle className="w-4 h-4 shrink-0" strokeWidth={1.5} />
              <span>{error}</span>
            </div>
          )}

          {!bundle ? (
            /* Production Empty State */
            <div className="flex-1 flex items-center justify-center p-6">
              {busy ? (
                <div className="text-[13px] text-[#6B7280]">
                  Connecting to TrustChain Audit Engine...
                </div>
              ) : (
                <div className="max-w-[540px] w-full rounded-[8px] bg-[#111215] border border-[#1E2028] divide-y divide-[#1E2028]">
                  <div className="p-6 space-y-2">
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-[#D4AF37]" strokeWidth={1.5} />
                      <span className="font-mono-tech text-[11px] uppercase tracking-[0.08em] text-[#D4AF37]">
                        READY FOR EVALUATION
                      </span>
                    </div>
                    <h1 className="text-[20px] font-medium tracking-[-0.02em] text-[#F3F4F6]">
                      {activeDomain
                        ? `${activeDomain.name} v${activeDomain.version}`
                        : "TrustChain Decision Inspector"}
                    </h1>
                    <p className="text-[13px] text-[#A1A7B3] leading-relaxed">
                      {activeDomain?.description ||
                        "Ingest source documents to extract grounded claims, detect cross-source contradictions, enforce deterministic policies, and emit a SHA-256 hash-chained Proof Bundle."}
                    </p>
                  </div>

                  {activeDomain && (
                    <div className="px-6 py-4 grid grid-cols-3 gap-4">
                      <div>
                        <div className="text-[11px] text-[#6B7280]">Required Fields</div>
                        <div className="font-mono-tech tabular-nums text-[18px] font-medium text-[#F3F4F6] mt-0.5">
                          {activeDomain.fields.filter((f) => f.required).length}
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] text-[#6B7280]">Policy Rules</div>
                        <div className="font-mono-tech tabular-nums text-[18px] font-medium text-[#F3F4F6] mt-0.5">
                          {activeDomain.policy_rules.length}
                        </div>
                      </div>
                      <div>
                        <div className="text-[11px] text-[#6B7280]">Approval Min</div>
                        <div className="font-mono-tech tabular-nums text-[18px] font-medium text-[#D4AF37] mt-0.5">
                          {(activeDomain.confidence.tau_risk * 100).toFixed(0)}%
                        </div>
                      </div>
                    </div>
                  )}

                  <div className="px-6 py-4 bg-[#090A0C]/40 flex flex-wrap items-center justify-between gap-3">
                    <span className="text-[12px] text-[#6B7280]">
                      Upload PDF, TXT, or JSON evidence documents to begin.
                    </span>
                    <button
                      type="button"
                      onClick={() => setEvalDrawerOpen(true)}
                      className="h-8 px-3.5 rounded-[6px] bg-[#EDEDEF] hover:bg-[#F3F4F6] text-[#090A0C] text-[12px] font-medium inline-flex items-center gap-1.5 cursor-pointer tc-interactive"
                    >
                      <FilePlus2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                      <span>New Case</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <>
              {/* Unified Verdict Banner */}
              <VerifiedProofBadge
                bundle={bundle}
                expanded={expanded}
                onToggleExpand={() => setExpanded((prev) => !prev)}
                onOpenOutcomeSimulator={() => setOutcomeDrawerOpen(true)}
              />

              {/* Live Recalibration Notification Strip */}
              {lastAttribution && lastAttribution.weight_delta && (
                <div className="mx-4 mt-3 rounded-[6px] bg-[#111215] border border-[#D4AF37]/70 px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 recalibration-flash shrink-0">
                  <div className="text-[13px] text-[#F3F4F6]">
                    <span className="font-mono-tech text-[11px] uppercase tracking-[0.06em] text-[#D4AF37] mr-2">
                      TRUST UPDATED
                    </span>
                    <span>
                      {formatSourceName(lastAttribution.weight_delta.source_id)} reliability lowered
                      from{" "}
                    </span>
                    <span className="font-mono-tech tabular-nums">
                      {Math.round(lastAttribution.weight_delta.old_weight * 100)}%
                    </span>
                    <span> to </span>
                    <span className="font-mono-tech tabular-nums text-[#D4AF37] font-medium">
                      {Math.round(lastAttribution.weight_delta.new_weight * 100)}%
                    </span>
                    <span className="font-mono-tech tabular-nums text-[#F87171] ml-1.5">
                      ({lastAttribution.weight_delta.delta.toFixed(2)})
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setEvalDrawerOpen(true)}
                    disabled={busy}
                    className="h-7 px-3 rounded-[6px] bg-[#EDEDEF] hover:bg-[#F3F4F6] text-[#090A0C] text-[12px] font-medium cursor-pointer tc-interactive"
                  >
                    Evaluate New Case →
                  </button>
                </div>
              )}

              {/* Exception-First Workspace */}
              {expanded ? (
                <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 min-h-[560px]">
                  {/* Left: Simplified 2-Column Evidence Map */}
                  <div className="lg:col-span-7 xl:col-span-8 border-b lg:border-b-0 lg:border-r border-[#1E2028] flex flex-col min-h-[500px]">
                    <EvidenceGraph
                      nodes={bundle.evidence_graph.nodes}
                      edges={bundle.evidence_graph.edges}
                      verdict={bundle.verdict}
                      confidenceScore={bundle.confidence.composite_score}
                    />
                  </div>

                  {/* Right: Plain-English Trust Score + 3-Tab Audit Rail */}
                  <div className="lg:col-span-5 xl:col-span-4 flex flex-col min-h-0 bg-[#111215]">
                    <ConfidenceMeter
                      confidence={bundle.confidence}
                      auditReport={bundle.audit_report}
                    />
                    <ProofLedgerPanel
                      bundle={bundle}
                      sources={sources}
                      flashedSourceId={flashedSourceId}
                    />
                  </div>
                </div>
              ) : (
                /* Clean Zero-Conflict Collapsed Summary View */
                <div className="flex-1 p-5 max-w-[900px] w-full mx-auto space-y-5">
                  <div className="rounded-[8px] bg-[#111215] border border-[#1E2028] divide-y divide-[#1E2028]">
                    <div className="px-5 py-3.5 flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-[#34D399]" strokeWidth={1.5} />
                        <span className="text-[14px] font-medium text-[#F3F4F6]">
                          Verified Proof Summary
                        </span>
                      </div>
                      <span className="text-[12px] text-[#6B7280]">
                        No issues detected — full audit trail stays quiet until needed
                      </span>
                    </div>

                    <div className="px-5 py-4 grid grid-cols-1 sm:grid-cols-3 gap-4">
                      <div>
                        <div className="text-[12px] text-[#6B7280]">Required Documents</div>
                        <div className="font-mono-tech tabular-nums text-[20px] font-medium text-[#F3F4F6] mt-1">
                          {bundle.audit_report.verified_required_count} /{" "}
                          {bundle.audit_report.total_required_count}
                        </div>
                        <div className="text-[11px] text-[#34D399] mt-0.5">
                          Every quote matched source text
                        </div>
                      </div>

                      <div>
                        <div className="text-[12px] text-[#6B7280]">Trust Score</div>
                        <div className="font-mono-tech tabular-nums text-[20px] font-medium text-[#34D399] mt-1">
                          {(bundle.confidence.composite_score * 100).toFixed(1)}%
                        </div>
                        <div className="text-[11px] text-[#6B7280] mt-0.5">
                          Above {(bundle.confidence.tau_risk * 100).toFixed(0)}% approval minimum
                        </div>
                      </div>

                      <div>
                        <div className="text-[12px] text-[#6B7280]">Tamper-Evident Proof</div>
                        <div className="font-mono-tech text-[13px] text-[#D4AF37] mt-2 flex items-center gap-1.5">
                          <Link2 className="w-3.5 h-3.5 shrink-0" strokeWidth={1.5} />
                          <span>{truncateHash(bundle.bundle_hash)}</span>
                        </div>
                        <div className="text-[11px] text-[#6B7280] mt-1">
                          Linked to previous SHA-256 proof
                        </div>
                      </div>
                    </div>

                    <div className="px-5 py-3 flex flex-wrap items-center justify-between gap-3 bg-[#090A0C]/40">
                      <div className="flex items-center gap-2 text-[12px] text-[#A1A7B3]">
                        <ShieldCheck className="w-4 h-4 text-[#34D399] shrink-0" strokeWidth={1.5} />
                        <span>
                          All {bundle.policy_evaluation.results.length} compliance rules passed
                          under {bundle.domain_name} v{bundle.policy_version}.
                        </span>
                      </div>

                      <button
                        type="button"
                        onClick={() => setExpanded(true)}
                        className="text-[12px] font-medium text-[#F3F4F6] hover:text-[#D4AF37] inline-flex items-center gap-1 cursor-pointer tc-interactive"
                      >
                        <span>Open Evidence Map & Math</span>
                        <ArrowRight className="w-3.5 h-3.5" strokeWidth={1.5} />
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
        </main>
      </div>

      {bundle && (
        <OutcomeSimulatorDrawer
          open={outcomeDrawerOpen}
          onClose={() => setOutcomeDrawerOpen(false)}
          bundle={bundle}
          domain={activeDomain}
          onAttributionComplete={handleAttributionComplete}
        />
      )}

      <EvaluationDrawer
        open={evalDrawerOpen}
        onClose={() => setEvalDrawerOpen(false)}
        domain={activeDomain}
        onEvaluated={(b) => {
          setLastAttribution(null);
          void applyBundle(b);
        }}
      />
    </div>
  );
}
