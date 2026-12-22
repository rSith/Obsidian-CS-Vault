"""Prompts as code: load versioned prompt files from YAML and fill their placeholders.

A prompt file looks like this (see prompts/ticket_summary/v2.yaml):

    id: ticket_summary
    version: v2
    description: what changed in this version and why
    output: json            # "json" = structured output with a schema, "text" = free text
    untrusted_vars: [ticket]   # these values get wrapped in <ticket>...</ticket>
    delimit_tag: ticket
    params: {max_output_tokens: 400}
    system: |
      You are ...
    user: |
      Analyse this ticket:
      {{ticket}}

Placeholders use {{double_braces}} so that single braces in JSON examples inside
the prompt do not break anything (a common bug with Python's str.format).
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .security import wrap_untrusted

_PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class PromptError(ValueError):
    """A prompt file is missing a field, or a placeholder has no value."""


@dataclass(frozen=True)
class PromptTemplate:
    id: str
    version: str
    system: str
    user: str
    description: str = ""
    output: str = "text"                      # "text" or "json"
    params: dict = field(default_factory=dict)
    untrusted_vars: tuple[str, ...] = ()      # values to wrap in delimiter tags
    delimit_tag: str = "user_data"

    @property
    def placeholders(self) -> set[str]:
        return set(_PLACEHOLDER.findall(self.system + self.user))

    @property
    def content_hash(self) -> str:
        """Short fingerprint of the prompt text. If someone edits v2.yaml without
        bumping the version, the hash in the run history will reveal it."""
        raw = f"{self.system}\n---\n{self.user}\n---\n{sorted(self.params.items())}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

    def render(self, **values: str) -> tuple[str, str]:
        """Return (system, user) with every {{name}} replaced. Missing values raise."""
        missing = self.placeholders - values.keys()
        if missing:
            raise PromptError(f"{self.id}/{self.version}: no value for {sorted(missing)}")

        # Untrusted values are wrapped in <tag>...</tag> here, in one place, so no
        # prompt author can forget to do it.
        safe = {k: (wrap_untrusted(str(v), self.delimit_tag) if k in self.untrusted_vars else str(v))
                for k, v in values.items()}

        def fill(text: str) -> str:
            return _PLACEHOLDER.sub(lambda m: safe[m.group(1)], text)

        return fill(self.system), fill(self.user)


REQUIRED = ("id", "version", "system", "user")


def load_prompt(path: str | Path) -> PromptTemplate:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    missing = [k for k in REQUIRED if k not in data]
    if missing:
        raise PromptError(f"{path}: missing fields {missing}")
    if data.get("output", "text") not in ("text", "json"):
        raise PromptError(f"{path}: output must be 'text' or 'json'")
    return PromptTemplate(
        id=data["id"], version=str(data["version"]), system=data["system"].strip(),
        user=data["user"].strip(), description=data.get("description", "").strip(),
        output=data.get("output", "text"), params=data.get("params") or {},
        untrusted_vars=tuple(data.get("untrusted_vars") or ()),
        delimit_tag=data.get("delimit_tag", "user_data"),
    )


def load_prompt_versions(folder: str | Path) -> dict[str, PromptTemplate]:
    """Load every *.yaml in a folder -> {version: PromptTemplate}, sorted by version."""
    prompts = [load_prompt(p) for p in sorted(Path(folder).glob("*.yaml"))]
    return {p.version: p for p in prompts}
