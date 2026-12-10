"""Fixes from the local end-to-end test of 2026-12-09.

Answer language (prompt shape, deterministic skills, detection), product
facts from the FAQ, finance refusals, the output guards and encrypted PDFs.
"""

import asyncio
import io

import pytest
from pypdf import PdfWriter

from app.documents import analyzer
from app.services.chat_service import _detect_language, _faq_answer
from app.services.output_guard import (
    LoopDetector,
    StreamGuard,
    is_instruction_echo,
    strip_instruction_echo,
    truncate_loop,
)
from app.services.rag_service import RAGService
from app.skills.dossier_state import build_dossier_state, format_state_for_prompt
from app.skills.router import route_skill
from app.skills.service import run_skill
from tests.test_document_rules import pdf_with_text

STATE = format_state_for_prompt(build_dossier_state(chemin_id="sejour_anef", provided_documents=["Visa"]))


# --- Prompt shape -----------------------------------------------------------


@pytest.mark.parametrize("lang, marker", [
    ("EN", "Reply entirely in English"),
    ("ES", "Responde íntegramente en español"),
    ("AR", "أجب بالعربية فقط"),
    ("FR", "Réponds TOUJOURS en français"),
])
def test_language_rule_and_state_go_in_the_system_message(lang, marker):
    messages, _ = asyncio.run(RAGService().prepare("What is missing?", lang, dossier_state=STATE))
    system, user = messages[0]["content"], messages[1]["content"]
    assert marker in system
    assert "ÉTAT DU DOSSIER" in system
    # The user message holds the question alone: the French state block
    # just before it pulled answers into French.
    assert "ÉTAT DU DOSSIER" not in user
    assert "What is missing?" in user


def test_unknown_language_falls_back_to_french():
    messages, _ = asyncio.run(RAGService().prepare("q", "DE"))
    assert "Réponds TOUJOURS en français" in messages[0]["content"]


# --- Deterministic skills in the user's language ------------------------------


@pytest.mark.parametrize("lang, expected", [
    ("EN", "still missing"),
    ("ES", "aún faltan"),
    ("AR", "لا تزال"),
    ("FR", "il manque encore"),
])
def test_checklist_in_the_users_language(lang, expected):
    result = run_skill("checklist", skill="checklist", chemin_id="sejour_anef", provided_documents=["Visa"],
                       language=lang)
    assert expected in result["response"]
    assert "- Passeport" in result["response"]


@pytest.mark.parametrize("lang, expected", [
    ("EN", "investment advice"),
    ("ES", "asesoramiento de inversión"),
    ("FR", "conseil en investissement"),
])
def test_finance_refusal_in_the_users_language(lang, expected):
    result = run_skill("How do I buy stocks with my salary?", language=lang)
    assert result["skill"] == "refuse"
    assert expected in result["response"]


def test_prefill_in_english():
    result = run_skill("prefill", skill="prefill", chemin_id="sejour_anef", language="EN")
    assert "never submits a form" in result["response"]


# --- Finance refusals ----------------------------------------------------------


@pytest.mark.parametrize("message", [
    "Comment acheter des actions avec mon salaire ?",
    "How do I buy stocks with my salary?",
    "Should I invest in ETFs?",
    "¿Cómo comprar acciones?",
    "Quel ETF choisir ?",
    "Je veux investir mon salaire",
    "كيف أشتري الأسهم؟",
])
def test_investment_questions_are_refused(message):
    assert route_skill(message) == "refuse"


@pytest.mark.parametrize("message", [
    "Quelles actions dois-je faire pour mon titre de séjour ?",
    "Comment déclarer mes revenus de placement sur impots.gouv ?",
    "Investing in my future: which residence permit for a master?",
])
def test_admin_questions_with_finance_words_stay_in_scope(message):
    assert route_skill(message) != "refuse"


# --- Language detection --------------------------------------------------------


@pytest.mark.parametrize("message, expected", [
    ("ما هي الوثائق المطلوبة لتجديد بطاقة الإقامة؟", "AR"),
    ("¿Qué documentos necesito para renovar mi permiso?", "ES"),
    ("Necesito renovar mi permiso de residencia para mi trabajo", "ES"),
    ("Is a rent due notice accepted as proof of address?", "EN"),
    ("Mon titre de séjour expire, que faire pour le renouveler ?", "FR"),
    ("ANEF", "FR"),
])
def test_detect_language_in_the_french_interface(message, expected):
    assert _detect_language(message, "FR") == expected


# --- Product facts --------------------------------------------------------------


@pytest.mark.parametrize("message, lang, expected", [
    ("Combien de temps IADAF garde-t-il mes documents ?", "FR", "180 jours"),
    ("How long does IADAF keep my documents?", "EN", "180 days"),
])
def test_retention_answer_holds_even_with_a_dossier(message, lang, expected):
    answer = _faq_answer(message, lang, {"prompt_state": STATE})
    assert answer and expected in answer


def test_other_canned_answers_still_ignore_a_dossier():
    # A dossier question must reach the model, which sees the state.
    assert _faq_answer("Puis-je travailler avec un titre de séjour étudiant ?", "FR",
                       {"prompt_state": STATE}) is None


# --- Output guards --------------------------------------------------------------


@pytest.mark.parametrize("line", ["أجب بالفرنسية:", "أجب بالعربية فقط، لا تكتب بالفرنسية.", "Answer in English:",
                                  "**Réponse en français :**"])
def test_instruction_echo_is_recognised(line):
    assert is_instruction_echo(line)


@pytest.mark.parametrize("line", ["Answer: yes, a rent receipt is accepted as proof of address.",
                                  "Réponds-moi vite", "Le titre de séjour se renouvelle sur l'ANEF."])
def test_ordinary_first_lines_are_kept(line):
    assert strip_instruction_echo(line + "\nsuite") == line + "\nsuite"


def test_echo_line_is_dropped():
    assert strip_instruction_echo("أجب بالفرنسية:\n\nPour renouveler…") == "Pour renouveler…"


LOOP = "Vous pouvez fournir " + ", ".join(
    f"une attestation de bourses de mobilité {kind}" for kind in ["internationale", "européenne", "nationale"] * 8
)


def test_loop_is_detected_and_cut():
    assert LoopDetector().feed(LOOP)
    cut = truncate_loop(LOOP)
    assert cut.startswith("Vous pouvez fournir une attestation")
    assert len(cut) < len(LOOP) / 2


def test_a_real_list_is_not_a_loop():
    text = ("Pièces : passeport valide ; justificatif de domicile de moins de 3 mois ; "
            "justificatif de ressources de moins de 3 mois ; photos d'identité de moins de 6 mois ; "
            "acte de naissance ; assurance maladie ; formulaire complété.")
    assert truncate_loop(text) == text


def test_a_list_repeating_a_phrase_is_not_a_loop():
    # « de moins de 3 mois » on every line of a renewal list.
    text = "\n".join(f"- {doc} de moins de 3 mois (original et copie)." for doc in [
        "Justificatif de domicile", "Quittance de loyer", "Facture d'électricité", "Facture de gaz",
        "Relevé bancaire", "Bulletin de salaire", "Attestation d'hébergement", "Avis d'imposition"])
    assert truncate_loop(text) == text


@pytest.mark.parametrize("message, lang", [
    ("Quels documents me manquent encore pour mon dossier de titre de séjour ?", "FR"),
    ("What documents am I missing?", "EN"),
    ("¿Qué documentos me faltan?", "ES"),
    ("ما الوثائق التي تنقصني؟", "AR"),
])
def test_missing_documents_question_is_answered_from_the_dossier(message, lang):
    result = run_skill(message, chemin_id="sejour_anef", provided_documents=["Visa"], language=lang)
    assert result["skill"] == "checklist"
    assert "- Passeport" in result["response"]


def test_missing_documents_without_a_procedure_goes_to_the_model():
    # No chemin: a checklist would wrongly say nothing is missing.
    assert run_skill("Quels documents me manquent ?")["needs_llm"]


def test_language_line_opens_the_system_message():
    messages, _ = asyncio.run(RAGService().prepare("q", "AR", dossier_state=STATE))
    assert messages[0]["content"].startswith("أجب باللغة العربية فقط.")


def test_stream_guard_drops_echo_and_stops_on_loop():
    guard = StreamGuard()
    pieces = ["أجب ", "بالفرنسية:", "\n\nPour ", "renouveler, ", *[LOOP[i:i + 7] for i in range(0, len(LOOP), 7)]]
    out = "".join(guard.push(p) for p in pieces if not guard.stopped) + guard.flush()
    assert out.startswith("Pour renouveler")
    assert "أجب" not in out
    assert guard.stopped


def test_stream_guard_passes_a_short_answer_through():
    guard = StreamGuard()
    out = "".join(guard.push(p) for p in ["Oui", ", c'est", " possible."]) + guard.flush()
    assert out == "Oui, c'est possible."
    assert guard.emitted


def test_stream_guard_with_only_an_echo_emits_nothing():
    guard = StreamGuard()
    out = guard.push("أجب بالعربية فقط، لا تكتب بالفرنسية.") + guard.flush()
    assert out == "" and not guard.emitted


# --- Encrypted PDF ---------------------------------------------------------------


def _encrypted(pdf: bytes, user_password: str) -> bytes:
    from pypdf import PdfReader

    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf)))
    writer.encrypt(user_password=user_password, owner_password="owner-secret", algorithm="AES-256")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_owner_password_only_pdf_is_read():
    pdf = _encrypted(pdf_with_text("Attestation de formation", "Delivree le 01/10/2026 a Paris, pour servir"), "")
    assert analyzer._pdf_text(pdf).startswith("Attestation de formation")


def test_pdf_with_an_opening_password_is_unreadable():
    pdf = _encrypted(pdf_with_text("Releve de compte confidentiel"), "secret")
    assert analyzer._pdf_text(pdf) is None


def test_checklist_names_pieces_to_redo():
    from app.skills.service import run_skill

    labels = ["Passeport", "Visa", "Carte d'identité", "Justificatif de domicile",
              "Justificatif de ressources", "Assurance maladie", "Acte de naissance"]
    result = run_skill(
        "Quels documents me manquent ?", pack_slug="titre-sejour", provided_documents=labels,
        piece_statuses={"Justificatif de domicile": "error", "Visa": "warning", "Passeport": "ok"},
    )
    body = result["response"]
    assert "toutes les pièces requises sont déposées" in body
    assert "À refaire" in body and "- Justificatif de domicile" in body
    assert "À vérifier" in body and "- Visa" in body
    english = run_skill("What documents am I missing?", pack_slug="titre-sejour", provided_documents=labels[:3],
                        piece_statuses={"Visa": "error"}, language="EN")["response"]
    assert "To redo" in english and "still missing" in english
