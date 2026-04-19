"""Unified interface for proof backends.

Two fundamentally different things can be proved about an agent's
execution, and this file keeps them sharp:

  - `ProofKind.WEB_PROOF` attests a remote HTTPS transcript
    (e.g. TLSNotary). The object of proof is *the request/response
    exchanged with a specific server*.
  - `ProofKind.ENV_ATTESTATION` attests that a local component (or
    proxy) executed in a specific environment, and optionally
    relayed some content. The object of proof is *the environment
    plus what it forwarded/observed*.

Both are wrapped behind the same `ProofBackend` protocol so the
runner and verifier can treat them uniformly, but the verifier
enforces different policy checks depending on `ProofKind`.
"""

from __future__ import annotations

from enum import Enum
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

from aid.models import AID
from vet_trace.models import ProofRef


class ProofKind(str, Enum):
    """What class of thing the proof attests."""

    WEB_PROOF = "WebProof"
    ENV_ATTESTATION = "EnvAttestation"
    STUB = "Stub"


class CallContext(BaseModel):
    """Inputs a backend needs to generate a proof.

    `target` is either a tool name or "core". `request` and `response`
    are the raw bodies as seen by the agent; what a backend actually
    includes in its proof is backend-specific (e.g. a TLSNotary
    backend commits to the TLS transcript, not just the JSON body).
    """

    model_config = ConfigDict(extra="forbid")

    target: str
    endpoint: str
    request: dict | str
    response: dict | str
    metadata: dict = Field(default_factory=dict)


class VerificationResult(BaseModel):
    """Outcome of verifying a single `ProofRef` against an AID."""

    model_config = ConfigDict(extra="forbid")

    valid: bool
    kind: ProofKind
    target: str
    disclosed: dict = Field(
        default_factory=dict,
        description="Selectively disclosed fields from the proof.",
    )
    reason: str = Field(
        default="",
        description="Explanation when `valid` is False; empty on success.",
    )


@runtime_checkable
class ProofBackend(Protocol):
    """Unified protocol every proof backend must implement.

    The runner calls `generate_proof` when recording a step; the
    verifier calls `verify_proof` when auditing a trace. Both sides
    pass only data structures defined in this module, so backends
    can evolve independently of the agent loop.
    """

    kind: ProofKind

    def generate_proof(self, ctx: CallContext) -> ProofRef:
        """Produce a ProofRef attesting the call described by `ctx`."""
        ...

    def verify_proof(
        self,
        aid: AID,
        proof: ProofRef,
        ctx: CallContext,
    ) -> VerificationResult:
        """Check `proof` against the AID's declared verification metadata.

        The verifier passes the `CallContext` reconstructed from the
        trace so the backend can confirm that the proof matches the
        claimed inputs/outputs, not just that it is internally valid.
        """
        ...
