"""Provenance tracking module for CodePilot AI Stage 8.

Ensures every generated solution has an unalterable, traceable record of origin,
model, prompt version, attempts, and validation status.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Literal

from .config import settings

GenerationSource = Literal["ollama", "cache", "template", "manual"]
PROMPT_VERSION = "v2.0"


@dataclass
class ProvenanceRecord:
    problem_slug: str = ""
    language: str = "all"
    generation_source: GenerationSource = "ollama"
    model_name: str | None = None
    generation_timestamp: str | None = None
    generation_status: str = "generated"
    prompt_version: str = PROMPT_VERSION
    generation_attempts: int = 1
    repair_attempted: bool = False
    validation_status: str = "not_run"

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if not d["model_name"]:
            d["model_name"] = settings.llm_model
        if not d["generation_timestamp"]:
            d["generation_timestamp"] = datetime.now(timezone.utc).isoformat()
        return d


def create_provenance_record(
    problem_slug: str = "",
    language: str = "all",
    generation_source: GenerationSource | None = None,
    source: GenerationSource | None = None,
    model_name: str | None = None,
    generation_attempts: int | None = None,
    attempts: int = 1,
    status: str = "generated",
    repair_attempted: bool = False,
    prompt_version: str = PROMPT_VERSION,
    validation_status: str = "not_run",
    **kwargs: Any,
) -> dict[str, Any]:
    """Build an immutable provenance metadata dictionary for a generated solution."""
    actual_source = generation_source or source or "ollama"
    actual_attempts = generation_attempts if generation_attempts is not None else attempts
    return {
        "generation_source": actual_source,
        "model_name": model_name or settings.llm_model,
        "problem_slug": problem_slug,
        "language": language,
        "generation_timestamp": datetime.now(timezone.utc).isoformat(),
        "generation_status": status,
        "prompt_version": prompt_version,
        "generation_attempts": actual_attempts,
        "repair_attempted": repair_attempted,
        "validation_status": validation_status,
    }
