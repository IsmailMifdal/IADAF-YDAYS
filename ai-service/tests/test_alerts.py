"""Reminders drawn from document dates (pure rules)."""

from datetime import date

from app.alerts import alerts_for, document_family, sort_alerts

TODAY = date(2026, 12, 10)


def kinds(label, **dates):
    return [(a.kind, a.severity, a.step) for a in alerts_for("d1", label, TODAY, **dates)]


def test_families():
    assert document_family("Titre de séjour") == "residence"
    assert document_family("Visa ou titre de séjour") == "residence"
    assert document_family("Passeport") == "identity"
    assert document_family("Carte d'identité") == "identity"
    assert document_family("Justificatif de domicile") is None


def test_residence_permit_follows_the_renewal_window():
    # Ends 2027-07-10: window 2027-03-10 → 2027-05-10.
    assert kinds("Titre de séjour", expires_on=date(2027, 12, 1)) == []
    assert kinds("Titre de séjour", expires_on=date(2027, 4, 20)) == [("residence_renew_soon", "info", None)]
    assert kinds("Titre de séjour", expires_on=date(2027, 3, 20)) == [("residence_renew_open", "warning", 120)]
    assert kinds("Titre de séjour", expires_on=date(2027, 2, 15)) == [("residence_renew_deadline", "warning", 75)]
    assert kinds("Titre de séjour", expires_on=date(2027, 1, 20)) == [("residence_renew_late", "error", 60)]
    assert kinds("Titre de séjour", expires_on=date(2026, 7, 13)) == [("residence_expired", "error", 0)]


def test_window_dates_are_calendar_months():
    alert = alerts_for("d1", "Titre de séjour", TODAY, expires_on=date(2027, 4, 30))[0]
    assert (alert.window_opens, alert.window_closes) == (date(2026, 12, 30), date(2027, 2, 28))


def test_identity_documents():
    assert kinds("Passeport", expires_on=date(2027, 11, 9)) == []
    assert kinds("Passeport", expires_on=date(2027, 2, 1)) == [("identity_expiring", "warning", 90)]
    assert kinds("Carte d'identité", expires_on=date(2026, 1, 1)) == [("identity_expired", "error", 0)]


def test_proof_of_address_is_in_app_only():
    assert kinds("Justificatif de domicile", dated_on=date(2026, 5, 31)) == [("address_stale", "warning", None)]
    assert kinds("Justificatif de domicile", dated_on=date(2026, 9, 15)) == [("address_stale_soon", "info", None)]
    assert kinds("Justificatif de domicile", dated_on=date(2026, 12, 1)) == []


def test_most_urgent_first():
    alerts = (alerts_for("a", "Justificatif de domicile", TODAY, dated_on=date(2026, 5, 31))
              + alerts_for("b", "Titre de séjour", TODAY, expires_on=date(2026, 7, 13)))
    assert [a.kind for a in sort_alerts(alerts)] == ["residence_expired", "address_stale"]
