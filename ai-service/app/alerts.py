"""Reminders drawn from the dates read in filed documents.

Pure functions: given a document's label and its dates, what the user should
be told today. The wording lives in the frontend (four languages); this only
says which alert, how urgent, and which dates.

Rules (service-public.fr, F2209 and the ANEF pages): a residence permit or
long-stay visa is renewed online, at the earliest 4 months and at the latest
2 months before it ends. A proof of address must be under 3 months old.
"""

from __future__ import annotations

import calendar
import unicodedata
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import List, Optional

from app.documents.rules import ADDRESS_PROOF_MAX_AGE

Severity = str  # "error" | "warning" | "info"

# Shown this long before the renewal window opens, so it can be prepared.
_RESIDENCE_HEADS_UP_DAYS = 150
_IDENTITY_WARNING_DAYS = 90
_ADDRESS_HEADS_UP_DAYS = 14


@dataclass(frozen=True)
class Alert:
    document_id: str
    document_type: str
    kind: str
    severity: Severity
    # The date the alert is about (end of validity, day the proof turns stale).
    date: date
    days_left: int
    # For a residence permit: the renewal window.
    window_opens: Optional[date] = None
    window_closes: Optional[date] = None
    # E-mail step: one reminder per document, kind and step. None: in-app only.
    step: Optional[int] = None

    def to_json(self) -> dict:
        data = asdict(self)
        for key in ("date", "window_opens", "window_closes"):
            if data[key] is not None:
                data[key] = data[key].isoformat()
        return data


def _norm(label: str) -> str:
    stripped = unicodedata.normalize("NFKD", label.lower())
    return "".join(c for c in stripped if not unicodedata.combining(c))


def _months_before(day: date, months: int) -> date:
    month = day.month - months
    year = day.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def document_family(document_type: str) -> Optional[str]:
    """« residence » (permit, visa), « identity » (passport, ID card) or None."""
    label = _norm(document_type)
    if any(w in label for w in ("titre de sejour", "visa", "carte de resident", "recepisse", "carte de sejour")):
        return "residence"
    if any(w in label for w in ("passeport", "carte d'identite", "piece d'identite")):
        return "identity"
    return None


def alerts_for(
    document_id: str,
    document_type: str,
    today: date,
    *,
    expires_on: Optional[date] = None,
    dated_on: Optional[date] = None,
) -> List[Alert]:
    """What to tell about one document today (most urgent first)."""
    alerts: List[Alert] = []
    family = document_family(document_type)

    if expires_on is not None and family == "residence":
        days = (expires_on - today).days
        opens, closes = _months_before(expires_on, 4), _months_before(expires_on, 2)
        common = dict(document_id=document_id, document_type=document_type, date=expires_on,
                      days_left=days, window_opens=opens, window_closes=closes)
        if days < 0:
            alerts.append(Alert(kind="residence_expired", severity="error", step=0, **common))
        elif today > closes:
            alerts.append(Alert(kind="residence_renew_late", severity="error", step=60, **common))
        elif today >= closes - timedelta(days=14):
            alerts.append(Alert(kind="residence_renew_deadline", severity="warning", step=75, **common))
        elif today >= opens:
            alerts.append(Alert(kind="residence_renew_open", severity="warning", step=120, **common))
        elif days <= _RESIDENCE_HEADS_UP_DAYS:
            alerts.append(Alert(kind="residence_renew_soon", severity="info", **common))

    elif expires_on is not None and family == "identity":
        days = (expires_on - today).days
        common = dict(document_id=document_id, document_type=document_type, date=expires_on, days_left=days)
        if days < 0:
            alerts.append(Alert(kind="identity_expired", severity="error", step=0, **common))
        elif days <= _IDENTITY_WARNING_DAYS:
            alerts.append(Alert(kind="identity_expiring", severity="warning", step=90, **common))

    if dated_on is not None:
        stale_on = dated_on + ADDRESS_PROOF_MAX_AGE
        days = (stale_on - today).days
        common = dict(document_id=document_id, document_type=document_type, date=stale_on, days_left=days)
        if days < 0:
            alerts.append(Alert(kind="address_stale", severity="warning", **common))
        elif days <= _ADDRESS_HEADS_UP_DAYS:
            alerts.append(Alert(kind="address_stale_soon", severity="info", **common))

    return alerts


_ORDER = {"error": 0, "warning": 1, "info": 2}


def sort_alerts(alerts: List[Alert]) -> List[Alert]:
    return sorted(alerts, key=lambda a: (_ORDER[a.severity], a.days_left))
