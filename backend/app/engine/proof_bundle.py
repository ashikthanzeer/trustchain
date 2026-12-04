from __future__ import annotations

import hashlib
import json
from typing import Any

from app.models import ChainVerificationResult, ProofBundle, ProofBundlePayload

GENESIS_HASH = "0" * 64


def canonicalize_payload(payload_dict: dict[str, Any]) -> str:
    """Deterministic canonical JSON representation for byte-identical SHA-256 hashing."""
    cleaned = {k: v for k, v in payload_dict.items() if k != "bundle_hash"}
    return json.dumps(cleaned, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_bundle_hash(payload_dict: dict[str, Any]) -> str:
    canonical = canonicalize_payload(payload_dict)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def seal_proof_bundle(payload: ProofBundlePayload) -> ProofBundle:
    payload_dict = payload.model_dump(mode="json")
    bundle_hash = compute_bundle_hash(payload_dict)
    return ProofBundle(**payload_dict, bundle_hash=bundle_hash)


def verify_bundle_chain(bundles: list[ProofBundle]) -> ChainVerificationResult:
    if not bundles:
        return ChainVerificationResult(
            valid=True,
            checked_count=0,
            head_hash=None,
            failed_decision_id=None,
            reason=None,
        )

    expected_prev = GENESIS_HASH
    checked = 0

    for bundle in bundles:
        checked += 1
        if bundle.prev_hash != expected_prev:
            return ChainVerificationResult(
                valid=False,
                checked_count=checked,
                head_hash=bundles[-1].bundle_hash,
                failed_decision_id=bundle.decision_id,
                reason=(
                    f"Broken prev_hash link at '{bundle.decision_id}': "
                    f"expected {expected_prev[:12]}..., found {bundle.prev_hash[:12]}..."
                ),
            )

        recomputed = compute_bundle_hash(bundle.model_dump(mode="json"))
        if recomputed != bundle.bundle_hash:
            return ChainVerificationResult(
                valid=False,
                checked_count=checked,
                head_hash=bundles[-1].bundle_hash,
                failed_decision_id=bundle.decision_id,
                reason=(
                    f"Tampered payload hash at '{bundle.decision_id}': "
                    f"expected {bundle.bundle_hash[:12]}..., recomputed {recomputed[:12]}..."
                ),
            )

        expected_prev = bundle.bundle_hash

    return ChainVerificationResult(
        valid=True,
        checked_count=checked,
        head_hash=bundles[-1].bundle_hash,
        failed_decision_id=None,
        reason=None,
    )
