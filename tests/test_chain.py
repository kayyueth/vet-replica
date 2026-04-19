"""Tests for the trace integrity layer."""

from __future__ import annotations

from aid.models import AID
from vet_trace.chain import (
    build_chain,
    compute_run_hash,
    compute_step_hash,
    seal_step,
    verify_chain,
)
from vet_trace.models import (
    ExecutionTrace,
    Observation,
    ProofRef,
    ToolCall,
    TraceStep,
)


def _step(n: int, prev: str, output: str = "ok") -> TraceStep:
    return TraceStep(
        step=n,
        observations=[Observation(id=f"o{n}", source="user", content=f"in-{n}")],
        output=output,
        tool_calls=[
            ToolCall(
                tool_name="FetchPrice",
                input="BTC",
                output=f"{n}",
                proof_ref=f"p{n}",
            )
        ],
        proofs=[
            ProofRef(id=f"p{n}", proof_type="Stub", target="FetchPrice"),
        ],
        prev_step_hash=prev,
    )


def _trace(sample_aid: AID, n_steps: int = 3) -> ExecutionTrace:
    steps = []
    prev = sample_aid.agent_hash
    for i in range(n_steps):
        steps.append(_step(i, prev))
        prev = "placeholder"  # overwritten by build_chain
    return ExecutionTrace(agent_hash=sample_aid.agent_hash, steps=steps)


def test_compute_step_hash_excludes_self(sample_aid: AID):
    step = _step(0, sample_aid.agent_hash)
    h_before = compute_step_hash(step)
    tampered = step.model_copy(update={"step_hash": "sha256:dead"})
    assert compute_step_hash(tampered) == h_before


def test_seal_step_populates_hash(sample_aid: AID):
    step = _step(0, sample_aid.agent_hash)
    sealed = seal_step(step)
    assert sealed.step_hash == compute_step_hash(step)


def test_build_chain_links_and_seals(sample_aid: AID):
    trace = _trace(sample_aid, n_steps=3)
    built = build_chain(trace)

    # Step 0's prev_step_hash is bound to the AID.
    assert built.steps[0].prev_step_hash == sample_aid.agent_hash

    # Each subsequent step chains off the previous step_hash.
    for i in range(1, len(built.steps)):
        assert built.steps[i].prev_step_hash == built.steps[i - 1].step_hash

    # Every step is sealed.
    for step in built.steps:
        assert step.step_hash is not None

    # run_hash is populated.
    assert built.run_hash is not None


def test_verify_chain_accepts_well_formed(sample_aid: AID):
    built = build_chain(_trace(sample_aid))
    assert verify_chain(built)


def test_verify_chain_detects_step_tamper(sample_aid: AID):
    built = build_chain(_trace(sample_aid))
    # Flip an output in the middle — step_hash no longer matches content.
    bad_step = built.steps[1].model_copy(update={"output": "tampered"})
    tampered = built.model_copy(
        update={"steps": built.steps[:1] + [bad_step] + built.steps[2:]}
    )
    assert not verify_chain(tampered)


def test_verify_chain_detects_reorder(sample_aid: AID):
    built = build_chain(_trace(sample_aid))
    reordered_steps = [built.steps[0], built.steps[2], built.steps[1]]
    reordered = built.model_copy(update={"steps": reordered_steps})
    assert not verify_chain(reordered)


def test_verify_chain_detects_drop(sample_aid: AID):
    built = build_chain(_trace(sample_aid))
    dropped = built.model_copy(update={"steps": built.steps[:-1]})
    # run_hash still references the old last step → mismatch.
    assert not verify_chain(dropped)


def test_verify_chain_detects_wrong_aid(sample_aid: AID):
    built = build_chain(_trace(sample_aid))
    rebound = built.model_copy(update={"agent_hash": "sha256:other"})
    assert not verify_chain(rebound)


def test_run_hash_changes_with_any_step(sample_aid: AID):
    t1 = build_chain(_trace(sample_aid, n_steps=2))
    # Same structure, different output in the last step.
    t2_raw = _trace(sample_aid, n_steps=2)
    t2_raw.steps[-1] = t2_raw.steps[-1].model_copy(update={"output": "different"})
    t2 = build_chain(t2_raw)
    assert t1.run_hash != t2.run_hash


def test_empty_trace_has_run_hash(sample_aid: AID):
    empty = ExecutionTrace(agent_hash=sample_aid.agent_hash, steps=[])
    built = build_chain(empty)
    assert built.run_hash is not None
    assert built.run_hash == compute_run_hash(built)
    assert verify_chain(built)
