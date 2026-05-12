"""Sentence shaping utilities for phone-friendly responses."""

import re

_ENDERS = (".", "?", "!", "।")


def ensure_complete_sentence(text: str) -> str:
    value = (text or "").strip()
    if not value:
        return "Ji, main madad ke liye tayyar hoon."

    # Remove markdown/code artifacts.
    value = re.sub(r"```[\s\S]*?```", "", value).strip()
    value = re.sub(r"\{[\s\S]*?\}", "", value).strip()

    # Cut at last sentence boundary to avoid broken tail.
    last_idx = max(value.rfind("."), value.rfind("?"), value.rfind("!"), value.rfind("।"))
    if last_idx > 10:
        value = value[: last_idx + 1].strip()

    if not value.endswith(_ENDERS):
        value += "."
    return value
