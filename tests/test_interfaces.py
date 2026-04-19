"""Smoke test for the proof backend protocol."""

from __future__ import annotations

from aid.models import AID
from proofs.interfaces import (
    CallContext,
    ProofBackend,
    ProofKind,
    VerificationResult,
)
from vet_trace.models import ProofRef


class _NullBackend:
    """Minimal backend used only to confirm the Protocol shape."""

    kind = ProofKind.STUB

    def generate_proof(self, ctx: CallContext) -> ProofRef:
        return ProofRef(
            id="null-1",
            proof_type=self.kind.value,
            target=ctx.target,
            payload={},
        )

    def verify_proof(
        self, aid: AID, proof: ProofRef, ctx: CallContext
    ) -> VerificationResult:
        return VerificationResult(
            valid=True,
            kind=self.kind,
            target=proof.target,
        )


def test_null_backend_satisfies_protocol(sample_aid: AID):
    backend: ProofBackend = _NullBackend()
    assert isinstance(backend, ProofBackend)

    ctx = CallContext(
        target="core",
        endpoint="https://example.test/x",
        request={"prompt": "hi"},
        response={"text": "hi back"},
    )
    proof = backend.generate_proof(ctx)
    assert proof.target == "core"

    result = backend.verify_proof(sample_aid, proof, ctx)
    assert result.valid
    assert result.kind == ProofKind.STUB


def test_proof_kinds_are_distinct():
    assert {ProofKind.WEB_PROOF, ProofKind.ENV_ATTESTATION, ProofKind.STUB} == {
        ProofKind.WEB_PROOF,
        ProofKind.ENV_ATTESTATION,
        ProofKind.STUB,
    }
    # Values are stable strings (they appear in ProofRef.proof_type).
    assert ProofKind.WEB_PROOF.value == "WebProof"
    assert ProofKind.ENV_ATTESTATION.value == "EnvAttestation"
