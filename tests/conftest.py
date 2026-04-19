"""Shared fixtures for Phase 1 tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from aid.hasher import seal_aid
from aid.models import AID

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_AID_PATH = REPO_ROOT / "aid" / "veritrade.json"


def _load_aid() -> AID:
    data = json.loads(SAMPLE_AID_PATH.read_text())
    # `agent_hash` is null in the sample file; parse without it, then seal.
    data.pop("agent_hash", None)
    return AID.model_validate(data)


@pytest.fixture
def sample_aid() -> AID:
    """Load and seal the bundled VeriTrade AID sample."""
    return seal_aid(_load_aid())


@pytest.fixture
def sample_aid_unsealed() -> AID:
    """Bundled AID without `agent_hash` populated."""
    return _load_aid()
