"""Tests for the AID schema and hashing."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from aid.hasher import (
    HASH_PREFIX,
    canonical_serialize,
    compute_agent_hash,
    seal_aid,
    verify_agent_hash,
)
from aid.models import AID


def test_canonical_serialize_is_deterministic_and_sorted():
    a = {"b": 1, "a": [3, 2, 1], "c": {"y": 2, "x": 1}}
    b = {"a": [3, 2, 1], "c": {"x": 1, "y": 2}, "b": 1}
    assert canonical_serialize(a) == canonical_serialize(b)


def test_canonical_serialize_no_whitespace():
    out = canonical_serialize({"a": 1, "b": 2})
    assert out == b'{"a":1,"b":2}'


def test_aid_sample_parses(sample_aid_unsealed: AID):
    aid = sample_aid_unsealed
    assert aid.agent_name == "VeriTrade-MVP"
    assert aid.core.model == "claude-haiku-4-5-20251001"
    assert {t.name for t in aid.tools} == {"FetchPrice", "FetchSentiment"}


def test_aid_extra_fields_rejected():
    with pytest.raises(ValidationError):
        AID.model_validate({"agent_name": "x", "core": {}, "tools": [], "bogus": 1})


def test_agent_hash_is_deterministic(sample_aid_unsealed: AID):
    h1 = compute_agent_hash(sample_aid_unsealed)
    h2 = compute_agent_hash(sample_aid_unsealed)
    assert h1 == h2
    assert h1.startswith(HASH_PREFIX)
    assert len(h1) == len(HASH_PREFIX) + 64


def test_agent_hash_excludes_self(sample_aid_unsealed: AID):
    # Setting agent_hash on the AID must not change the computed hash.
    without = compute_agent_hash(sample_aid_unsealed)
    tampered = sample_aid_unsealed.model_copy(update={"agent_hash": "sha256:dead"})
    assert compute_agent_hash(tampered) == without


def test_seal_and_verify_agent_hash(sample_aid_unsealed: AID):
    sealed = seal_aid(sample_aid_unsealed)
    assert sealed.agent_hash is not None
    assert verify_agent_hash(sealed)


def test_verify_agent_hash_rejects_tamper(sample_aid: AID):
    assert verify_agent_hash(sample_aid)
    tampered = sample_aid.model_copy(
        update={"core": sample_aid.core.model_copy(update={"model": "evil-model"})}
    )
    assert not verify_agent_hash(tampered)
