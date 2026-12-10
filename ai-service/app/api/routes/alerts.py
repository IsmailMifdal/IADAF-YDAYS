"""Reminders — GET /ai/alerts, POST /ai/alerts/claim, DELETE /ai/documents/{id}/check.

- ``GET /alerts``: the caller's current alerts, for the app.
- ``POST /alerts/claim``: the e-mail reminders due today, for every user,
  each handed out once (recorded in ``ai.alerts_sent``). Needs a frontend
  token with the ``alerts:send`` scope: the frontend owns the accounts and
  the mailer, this service only knows document ids and dates.
- ``DELETE /documents/{id}/check``: a removed document takes its pre-check
  and its alerts with it.
"""

from datetime import date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from loguru import logger

from app.alerts import alerts_for, sort_alerts
from app.core.security import current_user_id, frontend_claims
from app.models.database import claim_alert, delete_document_check, latest_checks_with_dates

router = APIRouter(tags=["alerts"])

ALERTS_SEND_SCOPE = "alerts:send"


def _alerts_of(row, today: date):
    return alerts_for(row.document_id, row.document_type, today,
                      expires_on=row.expires_on, dated_on=row.dated_on)


@router.get("/alerts")
async def my_alerts(user_id: Optional[str] = Depends(current_user_id)) -> list[dict]:
    if not user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Signed-in user required.")
    today = date.today()
    alerts = [a for row in await latest_checks_with_dates(user_id) for a in _alerts_of(row, today)]
    return [a.to_json() for a in sort_alerts(alerts)]


@router.post("/alerts/claim")
async def claim_due_alerts(claims: dict = Depends(frontend_claims)) -> list[dict]:
    """E-mail reminders due today, grouped by user, each handed out once."""
    if claims.get("scope") != ALERTS_SEND_SCOPE or claims.get("sub"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="alerts:send scope required.")
    today = date.today()
    by_user: dict[str, list[dict]] = {}
    for row in await latest_checks_with_dates():
        for alert in _alerts_of(row, today):
            if alert.step is None:
                continue
            if await claim_alert(row.user_id, row.document_id, alert.kind, alert.step):
                by_user.setdefault(row.user_id, []).append(alert.to_json())
    logger.info(f"Reminders handed out: {sum(len(v) for v in by_user.values())} for {len(by_user)} user(s).")
    return [{"user_id": user, "alerts": alerts} for user, alerts in by_user.items()]


@router.delete("/documents/{document_id}/check", status_code=204)
async def forget_document(document_id: UUID, user_id: Optional[str] = Depends(current_user_id)) -> Response:
    if not user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Signed-in user required.")
    await delete_document_check(user_id, str(document_id))
    return Response(status_code=204)
