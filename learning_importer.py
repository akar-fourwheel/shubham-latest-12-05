"""Import historical call logs into local knowledge store."""

import sheets_manager as db
from knowledge_store import add_memory


def import_existing_calls_to_brain(limit: int = 2000) -> int:
    calls = []
    try:
        calls = db._load(db.CALLS_FILE)  # local fallback logs
    except Exception:
        calls = []
    if not calls:
        return 0
    imported = 0
    for item in calls[-limit:]:
        transcript = str(item.get("transcript", "")).strip()
        summary = str(item.get("ai_summary", "")).strip()
        lead_id = str(item.get("lead_id", "")).strip()
        status = str(item.get("status", "")).strip()
        if not (transcript or summary):
            continue
        add_memory(
            lead_id=lead_id,
            analysis={
                "notes": summary,
                "call_outcome": status,
                "temperature": "warm",
            },
            transcript=transcript,
            lead=db.get_lead_by_id(lead_id) if lead_id else None,
        )
        imported += 1
    return imported
