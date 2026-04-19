"""Integrity layer for execution traces.

Kept separate from `models.py` and `verifier`: this layer does *not*
know anything about proof validity. It only commits to the structural
integrity of the trace — that no step was modified, dropped, or
reordered, and that the trace is bound to a specific AID.

Design:
  - Each step's `step_hash = H(step without step_hash field)`.
  - Each step's `prev_step_hash` is the previous step's `step_hash`,
    except step 0 whose `prev_step_hash == aid.agent_hash`.
  - `run_hash = H(agent_hash || last_step_hash)` — a single commitment
    covering the full trace.
"""

from __future__ import annotations

from aid.hasher import canonical_serialize, sha256_hex
from vet_trace.models import ExecutionTrace, TraceStep


def compute_step_hash(step: TraceStep) -> str:
    """SHA-256 of a step, excluding the `step_hash` field itself."""
    payload = step.model_dump(mode="json", exclude={"step_hash"})
    return sha256_hex(canonical_serialize(payload))


def seal_step(step: TraceStep) -> TraceStep:
    """Return a copy of `step` with `step_hash` populated."""
    return step.model_copy(update={"step_hash": compute_step_hash(step)})


def build_chain(trace: ExecutionTrace) -> ExecutionTrace:
    """Populate `prev_step_hash` and `step_hash` for every step.

    Step 0's `prev_step_hash` is set to `trace.agent_hash`. Each
    subsequent step's `prev_step_hash` is set to the previous step's
    freshly computed `step_hash`. `run_hash` is computed over the
    sealed trace.
    """
    sealed: list[TraceStep] = []
    prev = trace.agent_hash
    for raw in trace.steps:
        linked = raw.model_copy(update={"prev_step_hash": prev, "step_hash": None})
        sealed_step = seal_step(linked)
        sealed.append(sealed_step)
        prev = sealed_step.step_hash  # type: ignore[assignment]

    result = trace.model_copy(update={"steps": sealed})
    return result.model_copy(update={"run_hash": compute_run_hash(result)})


def compute_run_hash(trace: ExecutionTrace) -> str:
    """Final commitment: H(agent_hash || last_step_hash).

    If the trace has no steps, the run hash is H(agent_hash) — still a
    valid but empty commitment.
    """
    if not trace.steps:
        return sha256_hex(canonical_serialize({"agent_hash": trace.agent_hash}))
    last = trace.steps[-1].step_hash
    if last is None:
        raise ValueError("last step has no step_hash; call build_chain first")
    payload = {"agent_hash": trace.agent_hash, "last_step_hash": last}
    return sha256_hex(canonical_serialize(payload))


def verify_chain(trace: ExecutionTrace) -> bool:
    """Recompute every hash and check the full chain is consistent.

    Returns False if any step was modified, any `prev_step_hash` link
    is broken, or `run_hash` does not match the recomputed value.
    """
    expected_prev = trace.agent_hash
    for step in trace.steps:
        if step.prev_step_hash != expected_prev:
            return False
        recomputed = compute_step_hash(step)
        if step.step_hash != recomputed:
            return False
        expected_prev = step.step_hash  # type: ignore[assignment]

    if trace.run_hash is None:
        return False
    return trace.run_hash == compute_run_hash(trace)
