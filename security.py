"""Security helpers for admin and webhook endpoints."""

import hmac
from fastapi import HTTPException, Request
import config


def require_admin(request: Request) -> None:
    token = (
        request.headers.get("x-admin-token", "").strip()
        or request.query_params.get("admin_token", "").strip()
    )
    if not config.ADMIN_API_TOKEN:
        raise HTTPException(status_code=503, detail="ADMIN_API_TOKEN is not configured")
    if not hmac.compare_digest(token, config.ADMIN_API_TOKEN):
        raise HTTPException(status_code=401, detail="Unauthorized")


def verify_exotel_webhook(request: Request) -> None:
    """
    Optional shared-secret verification.
    If EXOTEL_WEBHOOK_TOKEN is configured, caller must send it in x-webhook-token.
    """
    if not config.EXOTEL_WEBHOOK_TOKEN:
        return
    incoming = request.headers.get("x-webhook-token", "").strip()
    if not hmac.compare_digest(incoming, config.EXOTEL_WEBHOOK_TOKEN):
        raise HTTPException(status_code=401, detail="Invalid webhook token")
