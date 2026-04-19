"""Tests for trace models (schema-level; integrity tested in test_chain)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from aid.models import AID
from vet_trace.models import (
    ExecutionTrace,
    Observation,
    ProofRef,
    ToolCall,
    TraceStep,
)


def _proof(id_: str = "p1", target: str = "core") -> ProofRef:
    return ProofRef(id=id_, proof_type="Stub", target=target, payload={})


def test_proofref_minimal():
    p = _proof()
    assert p.id == "p1"
    assert p.proof_type == "Stub"


def test_observation_optional_proof_ref():
    # User input needs no proof.
    obs = Observation(id="o1", source="user", content="hi")
    assert obs.proof_ref is None

    # Proved observation references a proof id.
    obs2 = Observation(id="o2", source="FetchPrice", content="42", proof_ref="p1")
    assert obs2.proof_ref == "p1"


def test_toolcall_requires_proof_ref():
    with pytest.raises(ValidationError):
        ToolCall.model_validate(
            {"tool_name": "FetchPrice", "input": "BTC", "output": "42"}
        )


def test_tracestep_defaults(sample_aid: AID):
    step = TraceStep(step=0, output="hello", prev_step_hash=sample_aid.agent_hash)
    assert step.observations == []
    assert step.tool_calls == []
    assert step.proofs == []
    assert step.step_hash is None


def test_execution_trace_round_trip(sample_aid: AID):
    step = TraceStep(
        step=0,
        observations=[Observation(id="o1", source="user", content="go")],
        output="decision",
        tool_calls=[
            ToolCall(
                tool_name="FetchPrice", input="BTC", output="42", proof_ref="p1"
            )
        ],
        proofs=[_proof("p1", target="FetchPrice"), _proof("p2", target="core")],
        prev_step_hash=sample_aid.agent_hash,
    )
    trace = ExecutionTrace(agent_hash=sample_aid.agent_hash, steps=[step])
    blob = trace.model_dump_json()
    back = ExecutionTrace.model_validate_json(blob)
    assert back == trace


def test_tracestep_rejects_extra_fields(sample_aid: AID):
    with pytest.raises(ValidationError):
        TraceStep.model_validate(
            {
                "step": 0,
                "output": "x",
                "prev_step_hash": sample_aid.agent_hash,
                "unexpected": True,
            }
        )
