"""Agent Identity Document (AID) schema.

The AID is both a *passport* (what the agent is) and a *manifest*
(how to verify it). Every policy description is paired with a
machine-verifiable hash triple so that a verifier can check not only
that an output came from the declared agent, but that the agent's
prompt shaping, output parsing, and tool policy match what it claims.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class PolicyDescription(BaseModel):
    """Human-readable description of a component's behavior policy."""

    model_config = ConfigDict(extra="forbid")

    inject_mode: str = Field(
        description="Identifier for how inputs are shaped into the request "
        "(e.g. 'system_prompt_template_v1')."
    )
    parse_mode: str = Field(
        description="Identifier for how responses are decoded "
        "(e.g. 'json_schema_extractor_v1')."
    )
    tool_policy: list[str] = Field(
        default_factory=list,
        description="Names of tools this component is allowed to invoke.",
    )
    allowed_domains: list[str] = Field(
        default_factory=list,
        description="Domains this component is allowed to contact.",
    )


class PolicyManifest(BaseModel):
    """Descriptive policy paired with machine-verifiable hashes.

    The verifier uses `description` for human audit and
    `code_hash` / `config_hash` / `schema_hash` to confirm that the
    actual runtime artifacts match what the AID claims.
    """

    model_config = ConfigDict(extra="forbid")

    description: PolicyDescription
    code_hash: str = Field(description="Hash of inject/parse implementation.")
    config_hash: str = Field(description="Hash of component configuration.")
    schema_hash: str = Field(description="Hash of I/O schema.")


class CoreSpec(BaseModel):
    """Cognitive core specification."""

    model_config = ConfigDict(extra="forbid")

    model: str
    endpoint: str
    policy: PolicyManifest
    verification: dict = Field(
        description="Verification metadata keyed by proof type, "
        "e.g. {'TLSNotary': {...}} or {'Stub': {...}}."
    )


class ToolSpec(BaseModel):
    """Tool specification."""

    model_config = ConfigDict(extra="forbid")

    name: str
    endpoint: str
    policy: PolicyManifest
    verification: dict = Field(
        description="Verification metadata keyed by proof type, "
        "e.g. {'ProxyStub': {...}} or {'ProxyTEE': {...}}."
    )


class AID(BaseModel):
    """Agent Identity Document.

    `agent_hash` is computed over every other field using
    `aid.hasher.compute_agent_hash`. It is therefore excluded from
    the hash input; see `aid.hasher` for details.
    """

    model_config = ConfigDict(extra="forbid")

    agent_name: str
    core: CoreSpec
    tools: list[ToolSpec] = Field(default_factory=list)
    agent_hash: str | None = Field(
        default=None,
        description="SHA-256 of the canonical serialization of this AID "
        "with `agent_hash` omitted. Populated after construction.",
    )
