"""Rules-first hybrid response router to reduce LLM token usage."""

from typing import Optional, Tuple
import re
import sheets_manager as db


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _token_overlap(a: str, b: str) -> float:
    sa = set(_normalize(a).split())
    sb = set(_normalize(b).split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / max(1, min(len(sa), len(sb)))


def _faq_match(user_text: str) -> Optional[str]:
    best = ("", 0.0)
    for row in db.get_faq():
        q = str(row.get("question", "") or row.get("q", "")).strip()
        a = str(row.get("answer", "") or row.get("a", "")).strip()
        if not q or not a:
            continue
        score = _token_overlap(user_text, q)
        if score > best[1]:
            best = (a, score)
    return best[0] if best[1] >= 0.55 else None


def _offer_match(user_text: str) -> Optional[str]:
    text = _normalize(user_text)
    if not any(k in text for k in ("offer", "scheme", "discount", "finance", "emi", "price", "rate")):
        return None
    offers = db.get_active_offers()[:3]
    if not offers:
        return None
    parts = []
    for o in offers:
        title = str(o.get("title", "")).strip()
        valid_till = str(o.get("valid_till", "")).strip()
        models = str(o.get("models", "")).strip()
        detail = title
        if models:
            detail += f" ({models})"
        if valid_till:
            detail += f", valid till {valid_till}"
        if detail:
            parts.append(detail)
    if not parts:
        return None
    return "Current offers: " + "; ".join(parts[:2]) + "."


def route_response(user_text: str) -> Tuple[Optional[str], str]:
    """
    Returns tuple: (response_text or None, source)
    source: faq|offers|none
    """
    faq = _faq_match(user_text)
    if faq:
        return faq, "faq"
    offer = _offer_match(user_text)
    if offer:
        return offer, "offers"
    return None, "none"
