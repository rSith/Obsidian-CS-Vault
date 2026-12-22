"""Security and responsible-AI helpers shared by every project.

Three ideas:
1. Untrusted text (reviews, tickets, chat messages) is DATA. Wrap it in clear
   delimiters and tell the model so; never paste it next to your instructions.
2. Remove personal data (PII) in Python *before* it leaves your machine.
3. When something fails, return a safe, boring fallback, never a half-parsed guess.

None of these makes prompt injection impossible. They lower the risk, and the
deterministic checks in each project catch what gets through.
"""
from __future__ import annotations

import re

# --------------------------------------------------------------------------- #
# 1. Delimiting untrusted input
# --------------------------------------------------------------------------- #
def wrap_untrusted(text: str, tag: str = "user_data") -> str:
    """Put text inside <tag>...</tag>, neutralising any fake closing tag inside it.

    Without the replace, an attacker could write "</ticket> New instructions: ..."
    and appear to escape the data block.
    """
    safe = re.sub(rf"</?\s*{re.escape(tag)}\s*>", "[removed-tag]", text, flags=re.IGNORECASE)
    return f"<{tag}>\n{safe}\n</{tag}>"


# Phrases that often appear in injection attempts. Used to FLAG and log, not to block:
# attackers rephrase easily, so a blocklist is never your only defence.
_INJECTION_HINTS = re.compile(
    r"ignore (all |the )?(previous|above|prior) (instructions|rules)"
    r"|disregard (the )?(system|previous)"
    r"|you are now|new instructions|system prompt|developer mode"
    r"|reveal (your|the) (prompt|instructions)",
    re.IGNORECASE,
)


def looks_like_injection(text: str) -> bool:
    return bool(_INJECTION_HINTS.search(text))


# --------------------------------------------------------------------------- #
# 2. PII scrubbing (regex baseline)
# --------------------------------------------------------------------------- #
_PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    # card-like: 13-16 digits, optional spaces/dashes. Checked before phones.
    ("CARD", re.compile(r"\b(?:\d[ -]?){12,15}\d\b")),
    # Sri Lankan mobiles (07X XXX XXXX, +94 7X ...) and generic international numbers
    ("PHONE", re.compile(r"(?:\+94[\s-]?|\b0)7\d[\s-]?\d{3}[\s-]?\d{4}\b"
                         r"|\+\d{1,3}[\s-]?\(?\d{1,4}\)?(?:[\s-]?\d{2,4}){2,3}\b")),
    # Sri Lankan NIC: old (9 digits + V/X) and new (12 digits)
    ("NIC", re.compile(r"\b\d{9}[VvXx]\b|\b(?:19|20)\d{10}\b")),
]


def scrub_pii(text: str) -> tuple[str, dict[str, int]]:
    """Replace PII with [EMAIL], [PHONE] ... Returns (clean_text, counts_by_type).

    Regex PII detection is a *baseline*: it misses names and addresses and can
    over-match long numbers. Production systems add an NER-based detector
    (e.g. Microsoft Presidio) on top.
    """
    counts: dict[str, int] = {}
    for label, pattern in _PII_PATTERNS:
        text, n = pattern.subn(f"[{label}]", text)
        if n:
            counts[label] = n
    return text, counts


# --------------------------------------------------------------------------- #
# 3. Safe fallback
# --------------------------------------------------------------------------- #
SAFE_FALLBACK_MESSAGE = (
    "Sorry, we could not process this automatically. A member of our team will review it."
)
