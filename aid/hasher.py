"""Canonical serialization and hashing for the AID.

All hashes in VET depend on a deterministic serialization. We use
JSON with sorted keys and compact separators. Hashes are SHA-256,
rendered as `sha256:<hex>` to match the convention in the paper.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aid.models import AID

HASH_PREFIX = "sha256:"


def canonical_serialize(obj: Any) -> bytes:
    """Deterministic JSON serialization used as hash input.

    - Sort keys recursively.
    - No insignificant whitespace.
    - UTF-8 bytes.

    Accepts a pydantic BaseModel, a dict, or any JSON-serializable value.
    """
    from pydantic import BaseModel

    if isinstance(obj, BaseModel):
        data = obj.model_dump(mode="json")
    else:
        data = obj
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    """SHA-256 of `data`, formatted as `sha256:<hex>`."""
    return HASH_PREFIX + hashlib.sha256(data).hexdigest()


def compute_agent_hash(aid: AID) -> str:
    """Compute the AID's agent_hash.

    The hash is taken over the canonical serialization of the AID
    with the `agent_hash` field excluded, so the result is stable
    regardless of whether `agent_hash` is set.
    """
    payload = aid.model_dump(mode="json", exclude={"agent_hash"})
    return sha256_hex(canonical_serialize(payload))


def seal_aid(aid: AID) -> AID:
    """Return a copy of `aid` with `agent_hash` populated."""
    return aid.model_copy(update={"agent_hash": compute_agent_hash(aid)})


def verify_agent_hash(aid: AID) -> bool:
    """Check that `aid.agent_hash` matches the recomputed hash."""
    if aid.agent_hash is None:
        return False
    return aid.agent_hash == compute_agent_hash(aid)
