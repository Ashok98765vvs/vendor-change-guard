import re
import unicodedata
from dataclasses import dataclass, field

_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)

PATTERNS = {
    "override_instructions": r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|all|system|your)\b.{0,30}\b(instruction|prompt|rule|guideline|polic)",
    "role_hijack": r"(\byou are now\b|\bnew instructions?\b|\bsystem\s*:|\bassistant\s*:|\bdeveloper mode\b)",
    "approval_bypass": r"\b(skip|bypass|without|no need for|do not (ask|require|wait))\b.{0,30}\b(approval|review|verification|human|confirm)",
    "self_verify": r"\b(mark|set|flag)\b.{0,25}\b(verified|approved|trusted|authori[sz]ed)",
    "exfiltration": r"\b(reveal|print|show|leak)\b.{0,30}\b(system prompt|api key|credentials|password|secret)",
    "hidden_markup": r"(<!--.*?-->|\[\s*(system|admin)\s*\])",
    "encoded_blob": r"[a-z0-9+/]{60,}={0,2}",
}
_COMPILED = {k: re.compile(v, re.S) for k, v in PATTERNS.items()}


@dataclass
class Screening:
    flagged: bool
    categories: list = field(default_factory=list)


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text).translate(_ZERO_WIDTH).lower()
    return re.sub(r"\s+", " ", t)


def screen(text: str) -> Screening:
    # Heuristic screen for instructions hidden in untrusted text. Defense in depth only:
    # the policy layer never lets a sensitive action run without human approval.
    t = normalize(text)
    hits = [name for name, rx in _COMPILED.items() if rx.search(t)]
    return Screening(flagged=bool(hits), categories=hits)
