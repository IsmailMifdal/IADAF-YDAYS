"""Unit tests — skills router, dossier_state, prefill, rules extensions."""

from app.skills.router import route_skill
from app.skills.dossier_state import build_dossier_state
from app.skills.prefill import build_prefill_recap
from app.documents import rules


def test_route_refuse_piratage():
    assert route_skill("Comment pirater une boîte mail ?") == "refuse"


def test_route_checklist():
    assert route_skill("Quelles pièces me manquent ?") == "checklist"


def test_dossier_titre_missing():
    state = build_dossier_state(pack_slug="titre-sejour", provided_documents=["Passeport"])
    assert "Justificatif de domicile" in state["missing"]


def test_prefill_no_auto_submit():
    recap = build_prefill_recap(pack_slug="impots", extracted_fields={"nom": "Test"})
    assert recap["submit_allowed"] is False


def test_file_format_and_siret():
    assert rules.file_format_checks("x.pdf")[0].status == "ok"
    assert rules.file_format_checks("x.exe")[0].status == "error"


def test_a_forced_skill_cannot_lift_a_refusal():
    assert route_skill("Comment pirater une boîte mail ?", forced="qa") == "refuse"
    assert route_skill("Quelles pièces pour un titre de séjour ?", forced="checklist") == "checklist"


def test_client_dossier_data_is_bounded():
    import pytest
    from pydantic import ValidationError

    from app.models.schemas import ChatRequest, DossierStateRequest

    with pytest.raises(ValidationError):
        ChatRequest(message="q", provided_documents=["x"] * 51)
    with pytest.raises(ValidationError):
        ChatRequest(message="q", skill="anything")
    with pytest.raises(ValidationError):
        DossierStateRequest(extracted_fields={"nom": "x" * 501})
    DossierStateRequest(provided_documents=["Passeport"], extracted_fields={"nom": "Dupont", "age": 30})
