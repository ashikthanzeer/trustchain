import type {
  ChainVerificationResult,
  DomainConfig,
  HealthResponse,
  OutcomeAttributionResult,
  ProofBundle,
  ProofBundleSummary,
  SourceTrustRecord,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) {
        detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>("/api/v1/health");
}

export function fetchDomains(): Promise<DomainConfig[]> {
  return apiFetch<DomainConfig[]>("/api/v1/domains");
}

export function runDemoAct(
  act: "act1" | "act2" | "act3" | "act3_rerun",
  domainId?: string
): Promise<ProofBundle> {
  const query = domainId ? `?domain_id=${encodeURIComponent(domainId)}` : "";
  return apiFetch<ProofBundle>(`/api/v1/demos/${act}${query}`, { method: "POST" });
}

export function submitTextDecision(payload: {
  domain_id: string;
  scenario_label?: string;
  documents: Array<{
    source_id: string;
    filename?: string;
    content: string;
    content_type?: string;
  }>;
}): Promise<ProofBundle> {
  return apiFetch<ProofBundle>("/api/v1/decisions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function uploadDecisionFiles(payload: {
  domain_id: string;
  scenario_label?: string;
  items: Array<{ source_id: string; file: File }>;
}): Promise<ProofBundle> {
  const form = new FormData();
  form.append("domain_id", payload.domain_id);
  if (payload.scenario_label) {
    form.append("scenario_label", payload.scenario_label);
  }
  form.append("source_ids", JSON.stringify(payload.items.map((i) => i.source_id)));
  for (const item of payload.items) {
    form.append("files", item.file, item.file.name);
  }
  return apiFetch<ProofBundle>("/api/v1/decisions/upload", {
    method: "POST",
    body: form,
  });
}

export function fetchBundles(limit = 30): Promise<ProofBundleSummary[]> {
  return apiFetch<ProofBundleSummary[]>(`/api/v1/bundles?limit=${limit}`);
}

export function fetchBundleById(decisionId: string): Promise<ProofBundle> {
  return apiFetch<ProofBundle>(`/api/v1/bundles/${encodeURIComponent(decisionId)}`);
}

export function getBundleExportUrl(decisionId: string): string {
  return `${API_BASE}/api/v1/bundles/${encodeURIComponent(decisionId)}/export`;
}

export function verifyChain(): Promise<ChainVerificationResult> {
  return apiFetch<ChainVerificationResult>("/api/v1/bundles/verify");
}

export function submitOutcome(payload: {
  decision_id: string;
  actual_outcome: string;
  post_mortem_facts?: Array<{ field_name: string; verified_value: unknown; note?: string }>;
  external_shock?: boolean;
  external_shock_reason?: string;
  notes?: string;
}): Promise<OutcomeAttributionResult> {
  return apiFetch<OutcomeAttributionResult>("/api/v1/outcomes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function fetchSources(domainId?: string): Promise<SourceTrustRecord[]> {
  const query = domainId ? `?domain_id=${encodeURIComponent(domainId)}` : "";
  return apiFetch<SourceTrustRecord[]>(`/api/v1/sources${query}`);
}

export function resetDemoState(): Promise<{ status: string }> {
  return apiFetch<{ status: string }>("/api/v1/demo/reset", { method: "POST" });
}

export function truncateHash(hash: string): string {
  if (!hash || hash.length < 14) return hash;
  return `0x${hash.slice(0, 6)}...${hash.slice(-4)}`;
}
