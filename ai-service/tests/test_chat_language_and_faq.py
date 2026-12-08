"""Response-language choice and the FAQ overlay."""

import pytest

from app.services.chat_service import _detect_language
from app.skills.faq_overlay import FaqOverlay, faq_overlay


@pytest.mark.parametrize(
    "message, requested, expected",
    [
        ("Comment renouveler mon titre de sejour a la prefecture", "FR", "FR"),
        ("Necesito renovar mi permiso de residencia en la prefectura", "ES", "ES"),
        ("What is the ANEF and how do I create my account?", "FR", "EN"),
        ("What is the ANEF?", "ar", "AR"),
        ("CAF", "FR", "FR"),
    ],
)
def test_detect_language(message, requested, expected):
    assert _detect_language(message, requested) == expected


def test_overlay_loads_the_patches_and_not_the_gold_set():
    assert len(faq_overlay) > 0
    assert all(not str(item.get("id", "")).startswith("q0") for item in faq_overlay._items)


def test_overlay_missing_file_is_an_error(tmp_path):
    with pytest.raises(RuntimeError):
        FaqOverlay(tmp_path / "absent.json")


def test_short_message_does_not_pick_a_canned_answer():
    assert faq_overlay.match("carte vitale") is None
    assert faq_overlay.match("titre") is None


def test_exact_question_matches():
    question = faq_overlay._items[0]["question"]
    assert faq_overlay.match(question) == str(faq_overlay._items[0]["answer"]).strip()
