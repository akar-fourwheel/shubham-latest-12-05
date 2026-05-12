"""config.py — Central configuration and startup validation."""
import os
import json
import logging

from dotenv import load_dotenv

load_dotenv()

log = logging.getLogger("shubham-ai")

# -- Exotel telephony ---------------------------------------------------------
EXOTEL_API_KEY      = os.getenv("EXOTEL_API_KEY", "").strip()
EXOTEL_API_TOKEN    = os.getenv("EXOTEL_API_TOKEN", "").strip()
EXOTEL_ACCOUNT_SID  = os.getenv("EXOTEL_ACCOUNT_SID", "shubhammotors1").strip()
EXOTEL_PHONE_NUMBER = os.getenv("EXOTEL_PHONE_NUMBER", "+919513886363").strip()
EXOTEL_SUBDOMAIN    = os.getenv("EXOTEL_SUBDOMAIN", "api.exotel.com").strip()
EXOTEL_APP_ID       = os.getenv("EXOTEL_APP_ID", "1186396")

# -- AI / ML APIs -------------------------------------------------------------
LLM_PROVIDER        = os.getenv("LLM_PROVIDER", "gemini").strip().lower()

DEEPGRAM_API_KEY    = os.getenv("DEEPGRAM_API_KEY", "").strip()
SARVAM_API_KEY      = os.getenv("SARVAM_API_KEY", "").strip()
GEMINI_API_KEY      = os.getenv("GEMINI_API_KEY", "").strip()

# -- Security -----------------------------------------------------------------
ADMIN_API_TOKEN     = os.getenv("ADMIN_API_TOKEN", "").strip()
EXOTEL_WEBHOOK_TOKEN = os.getenv("EXOTEL_WEBHOOK_TOKEN", "").strip()
MAX_UPLOAD_MB       = int(os.getenv("MAX_UPLOAD_MB", "8"))
MAX_LLM_TURNS_PER_CALL = int(os.getenv("MAX_LLM_TURNS_PER_CALL", "2"))
MAX_AI_TURNS_PER_CALL = int(os.getenv("MAX_AI_TURNS_PER_CALL", "3"))
HUMAN_HANDOFF_AFTER_AI_TURNS = int(os.getenv("HUMAN_HANDOFF_AFTER_AI_TURNS", "3"))
BARGE_IN_MIN_BYTES = int(os.getenv("BARGE_IN_MIN_BYTES", "4000"))

# -- Google Sheets (optional) -------------------------------------------------
GOOGLE_SHEET_ID     = os.getenv("GOOGLE_SHEET_ID", "").strip()
try:
    GOOGLE_CREDENTIALS = json.loads(os.getenv("GOOGLE_CREDENTIALS_JSON", "{}"))
except Exception:
    GOOGLE_CREDENTIALS = {}

# -- Business info ------------------------------------------------------------
BUSINESS_NAME       = os.getenv("BUSINESS_NAME", "Shubham Motors").strip()
BUSINESS_CITY       = os.getenv("BUSINESS_CITY", "Jaipur").strip()
WEBSITE_URL         = os.getenv("WEBSITE_URL", "").strip()
WORKING_HOURS_START = int(os.getenv("WORKING_HOURS_START", "9"))
WORKING_HOURS_END   = int(os.getenv("WORKING_HOURS_END", "19"))
WORKING_DAYS        = [
    d.strip() for d in os.getenv(
        "WORKING_DAYS",
        "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday",
    ).split(",")
    if d.strip()
]

# -- Sales team ---------------------------------------------------------------
SALES_TEAM = []
for _i in range(1, 6):
    _n = (os.getenv(f"SALESPERSON_{_i}_NAME") or "").strip()
    _m = (os.getenv(f"SALESPERSON_{_i}_MOBILE") or "").strip()
    if _n and _m:
        SALES_TEAM.append({"name": _n, "mobile": _m})

# -- Call settings ------------------------------------------------------------
MAX_FOLLOWUP_ATTEMPTS   = int(os.getenv("MAX_FOLLOWUP_ATTEMPTS", "3"))
DEFAULT_FOLLOWUP_TIME   = os.getenv("DEFAULT_FOLLOWUP_TIME", "10:00").strip()
DEFAULT_LANGUAGE        = os.getenv("DEFAULT_LANGUAGE", "hinglish").strip()
SILENCE_TIMEOUT_SECONDS = int(os.getenv("SILENCE_TIMEOUT_SECONDS", "5"))
PUBLIC_URL              = os.getenv("PUBLIC_URL", "http://localhost:5000").strip()
PORT                    = int(os.getenv("PORT", "5000"))

# 🔥 OPTIMIZATION: Latency tuning constants
# Reduced timeouts to fail fast instead of hanging
STT_TIMEOUT_SEC         = float(os.getenv("STT_TIMEOUT_SEC", "6.0"))
LLM_TIMEOUT_SEC         = float(os.getenv("LLM_TIMEOUT_SEC", "5.0"))
TTS_TIMEOUT_SEC         = float(os.getenv("TTS_TIMEOUT_SEC", "5.0"))
RECORDING_DOWNLOAD_TIMEOUT = float(os.getenv("RECORDING_DOWNLOAD_TIMEOUT", "6.0"))

# 🔥 OPTIMIZATION: Max response tokens — keep AI responses short for phone calls
LLM_MAX_TOKENS_FAST     = int(os.getenv("LLM_MAX_TOKENS_FAST", "40"))
LLM_MAX_TOKENS_SMART    = int(os.getenv("LLM_MAX_TOKENS_SMART", "45"))

# Thread pool size for async operations
THREAD_POOL_SIZE        = int(os.getenv("THREAD_POOL_SIZE", "16"))

# 🔥 OPTIMIZATION: WebSocket audio buffer threshold (bytes) — lower = faster response
WS_AUDIO_BUFFER_THRESHOLD = int(os.getenv("WS_AUDIO_BUFFER_THRESHOLD", "40000"))


# -- Startup validation -------------------------------------------------------
def validate_config() -> list:
    """Return a list of warnings about missing/invalid configuration."""
    warnings = []
    if not EXOTEL_API_KEY:
        warnings.append("EXOTEL_API_KEY is not set -- outbound calls will fail")
    if not EXOTEL_API_TOKEN:
        warnings.append("EXOTEL_API_TOKEN is not set -- outbound calls will fail")
    if not GEMINI_API_KEY:
        warnings.append("GEMINI_API_KEY is not set -- AI conversations will fail")
    if not SARVAM_API_KEY:
        warnings.append("SARVAM_API_KEY is not set -- TTS will fail and calls may degrade")
    if not DEEPGRAM_API_KEY:
        warnings.append("DEEPGRAM_API_KEY is not set -- STT fallback unavailable")
    if not ADMIN_API_TOKEN:
        warnings.append("ADMIN_API_TOKEN is not set -- admin APIs are not secure for production")
    if not EXOTEL_WEBHOOK_TOKEN:
        warnings.append("EXOTEL_WEBHOOK_TOKEN not set -- webhook verification is weaker")
    if MAX_LLM_TURNS_PER_CALL < 1:
        warnings.append("MAX_LLM_TURNS_PER_CALL should be >= 1")
    if PUBLIC_URL == "http://localhost:5000":
        # [+] CHANGE: generic production guidance (no ngrok assumption).
        warnings.append("PUBLIC_URL is localhost -- Exotel webhooks require a public HTTPS URL")
    if not SALES_TEAM:
        warnings.append("No salesperson configured -- hot lead assignment disabled")
    return warnings
