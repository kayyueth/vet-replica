"""Execution trace schema.

An `ExecutionTrace` binds a sequence of `TraceStep`s to an AID.
Each step exposes an explicit *observation boundary*: the data the
cognitive core actually saw before producing its output. This lets a
verifier check not only that outputs and tool calls were produced
genuinely, but that the decision was grounded in proven inputs.

Proof objects are kept as opaque `ProofRef`s here; concrete
verification lives in `proofs/`. Observations and tool calls refer
to proofs by `proof_ref.id` within the same step.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ProofRef(BaseModel):
    """Reference to a proof object carried inside a trace step.

    `target` names what the proof attests:
      - "core" for the cognitive core's call
      - a tool name (e.g. "FetchPrice") for a tool invocation
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    proof_type: str = Field(description="'WebProof' | 'EnvAttestation' | 'Stub'.")
    target: str
    payload: dict = Field(
        default_factory=dict,
        description="Proof-type specific payload (signatures, transcripts, "
        "attestation blobs, etc.). Opaque to the trace layer.",
    )


class Observation(BaseModel):
    """A piece of data the cognitive core saw at step j.

    `proof_ref` points to a `ProofRef.id` inside the same step that
    attests the content. `proof_ref` may be None only when `source`
    is a trusted ground truth (e.g. "user" direct input).
    """

    model_config = ConfigDict(extra="forbid")

    id: str
    source: str
    content: str
    proof_ref: str | None = None


class ToolCall(BaseModel):
    """A tool invocation recorded in the trace.

    Every tool call MUST carry a `proof_ref` pointing to a `ProofRef`
    in the same step: the call is meaningless to a verifier without
    an attestation of its input and output.
    """

    model_config = ConfigDict(extra="forbid")

    tool_name: str
    input: str
    output: str
    proof_ref: str


class TraceStep(BaseModel):
    """One step of the agent's execution loop.

    `prev_step_hash` chains this step to its predecessor. For step 0
    it is set to the AID's `agent_hash`, binding the entire trace to
    a specific agent identity.

    `step_hash` is computed by `vet_trace.chain.compute_step_hash`
    over all other fields. It is `None` until sealed.
    """

    model_config = ConfigDict(extra="forbid")

    step: int
    observations: list[Observation] = Field(default_factory=list)
    output: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    proofs: list[ProofRef] = Field(default_factory=list)
    prev_step_hash: str
    step_hash: str | None = None


class ExecutionTrace(BaseModel):
    """A complete run of an agent, bound to its AID.

    `run_hash` is the final commitment over `(agent_hash, last_step_hash)`
    and is populated by `vet_trace.chain.compute_run_hash`.
    """

    model_config = ConfigDict(extra="forbid")

    agent_hash: str
    steps: list[TraceStep] = Field(default_factory=list)
    run_hash: str | None = None
