"""Rules, text extraction and the full pre-check on generated files."""

import asyncio
import io
from datetime import date

import numpy as np
import pytest
from PIL import Image

from app.documents import analyzer, rules
from app.documents import text as doc_text
from app.documents.mrz import MrzResult

TODAY = date(2026, 10, 15)


# ---------------------------------------------------------------------------
# Helpers: real files, generated
# ---------------------------------------------------------------------------


def pdf_with_text(*lines: str) -> bytes:
    """Minimal valid PDF whose text layer holds ``lines``."""
    stream = "BT /F1 11 Tf 50 780 Td 14 TL " + " ".join(
        "(" + line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") '" for line in lines
    ) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1"))
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def image(width=1200, height=800, kind="sharp") -> bytes:
    rng = np.random.default_rng(0)
    if kind == "sharp":
        pixels = rng.integers(40, 220, (height, width), dtype=np.uint8)
    elif kind == "flat":
        pixels = np.full((height, width), 128, dtype=np.uint8)
    else:  # dark
        pixels = rng.integers(0, 30, (height, width), dtype=np.uint8)
    buffer = io.BytesIO()
    Image.fromarray(pixels, "L").save(buffer, format="PNG")
    return buffer.getvalue()


def run(content, content_type, document_type):
    return asyncio.run(analyzer.analyze(content, content_type, document_type, today=TODAY))


def by_id(result):
    return {c.id: c.status for c in result.checks}


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------


def test_categories_from_pack_labels():
    assert rules.category("Passeport") == "identity"
    assert rules.category("[Titre de séjour] Carte d'identité") == "identity"
    assert rules.category("Visa ou titre de séjour") == "identity"
    assert rules.category("Justificatif de domicile") == "address"
    assert rules.category("[Aides au logement] RIB") == "bank"
    assert rules.category("Attestation de loyer") == "other"
    assert rules.category("Contrat de location") == "other"


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------


def test_dates_numeric_and_written():
    found = doc_text.find_dates("Valable jusqu'au 12/04/2030. Émis le 1er mars 2026.")
    assert [d.value for d in found] == [date(2030, 4, 12), date(2026, 3, 1)]
    assert doc_text.labelled(found, doc_text.EXPIRY_WORDS) == [date(2030, 4, 12)]
    assert doc_text.labelled(found, doc_text.ISSUE_WORDS) == [date(2026, 3, 1)]


def test_impossible_dates_are_ignored():
    assert doc_text.find_dates("le 31/02/2026") == []


def test_iban_checksum():
    assert doc_text.iban_is_valid("FR76 3000 6000 0112 3456 7890 189")
    assert not doc_text.iban_is_valid("FR76 3000 6000 0112 3456 7890 188")


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


def test_identity_expiry_from_mrz():
    def status(expiry):
        return {c.id: c.status for c in rules.identity_checks(MrzResult("TD3", "P", True, expiry), [], TODAY)}

    assert status(date(2026, 9, 1))["expiry"] == "error"
    assert status(date(2026, 12, 1))["expiry"] == "warning"
    assert status(date(2031, 1, 1))["expiry"] == "ok"


def test_identity_forged_mrz_is_flagged():
    checks = {c.id: c.status for c in rules.identity_checks(MrzResult("TD3", "P", False, date(2031, 1, 1)), [], TODAY)}
    assert checks["mrz"] == "warning"


def test_identity_without_any_date_is_unknown_never_ok():
    assert {c.id: c.status for c in rules.identity_checks(None, [], TODAY)} == {"expiry": "unknown"}


def test_address_proof_age():
    def status(text):
        return rules.address_checks(doc_text.find_dates(text), TODAY)[0].status

    assert status("Facture émise le 02/09/2026") == "ok"
    assert status("Facture émise le 10/05/2026") == "error"
    # A payment due date in the future is not the issue date.
    assert status("Émis le 02/09/2026 — à payer avant le 30/11/2026") == "ok"
    assert status("Facture sans date") == "unknown"


def test_bank():
    assert rules.bank_checks("IBAN : FR76 3000 6000 0112 3456 7890 189")[0].status == "ok"
    assert rules.bank_checks("IBAN : FR76 3000 6000 0112 3456 7890 188")[0].status == "error"
    assert rules.bank_checks("Relevé de compte")[0].status == "unknown"


# ---------------------------------------------------------------------------
# Full pre-check
# ---------------------------------------------------------------------------


def test_text_pdf_identity_expired():
    pdf = pdf_with_text("REPUBLIQUE FRANCAISE", "Titre de sejour", "Date d'expiration : 01/02/2026")
    result = run(pdf, "application/pdf", "Titre de séjour")
    assert result.text_read
    assert by_id(result)["expiry"] == "error"
    assert result.status == "error"


def test_text_pdf_recent_address_proof_is_ok():
    pdf = pdf_with_text("EDF - Facture", "Facture emise le 01/10/2026", "Montant : 54,20 EUR a payer")
    result = run(pdf, "application/pdf", "Justificatif de domicile")
    assert by_id(result) == {"format": "ok", "readable": "ok", "recency": "ok", "type_coherence": "ok"}
    assert result.status == "ok"


def test_scanned_pdf_without_ocr_is_unknown_not_ok():
    pdf = pdf_with_text("")  # no text layer
    result = run(pdf, "application/pdf", "Passeport")
    assert by_id(result)["content"] == "unknown"
    assert result.status == "unknown"


def test_corrupted_pdf_is_an_error():
    result = run(b"%PDF-1.4 garbage", "application/pdf", "Passeport")
    assert result.status == "error"


def test_sharp_photo_passes_quality_but_content_stays_unknown():
    result = run(image(), "image/png", "Passeport")
    assert by_id(result)["quality"] == "ok"
    assert result.status == "unknown"


def test_bad_photos_are_flagged():
    assert by_id(run(image(kind="flat"), "image/png", "RIB"))["sharpness"] == "warning"
    assert by_id(run(image(kind="dark"), "image/png", "RIB"))["lighting"] == "warning"
    assert by_id(run(image(300, 200), "image/png", "RIB"))["resolution"] == "warning"


def test_corrupted_image_is_an_error():
    assert run(b"\x89PNG\r\n\x1a\nbroken", "image/png", "RIB").status == "error"


# ---------------------------------------------------------------------------
# Format, SIRET, image-quality summary
# ---------------------------------------------------------------------------


def test_format_comes_from_the_content_type():
    assert [c.status for c in rules.file_format_checks(None, "application/pdf")] == ["ok"]
    assert [c.status for c in rules.file_format_checks(None, "application/zip")] == ["error"]
    assert rules.file_format_checks(None, None) == []


def test_siret_is_not_built_from_dates():
    text = "Titre de sejour  Né le 12/03/1990  Expire le 01/02/2026  N 1234567"
    assert rules.siret_checks(text) == []
    # Digits only, but no SIRET named: nothing to check either.
    assert rules.siret_checks("Facture 73282932000074 du 01/10/2026") == []


def test_siret_named_and_valid_or_not():
    assert rules.siret_checks("SIRET : 732 829 320 00074")[0].status == "ok"
    assert rules.siret_checks("SIRET : 732 829 320 00075")[0].status == "warning"


def test_an_image_beyond_the_pixel_cap_is_refused_before_decoding(monkeypatch):
    import io as _io

    from PIL import Image

    from app.documents import quality

    buffer = _io.BytesIO()
    Image.new("RGB", (800, 800), "white").save(buffer, format="PNG")
    monkeypatch.setattr(quality, "MAX_PIXELS", 100_000)
    assert quality.measure(buffer.getvalue()).readable is False


# ---------------------------------------------------------------------------
# Document type recognition
# ---------------------------------------------------------------------------


def status_of(label, text, mrz_code=None):
    check = rules.type_coherence_checks(label, text, mrz_code)[0]
    return check.status, check.message


def test_type_recognised_from_its_own_words():
    assert status_of("Carte d'identité", "REPUBLIQUE FRANCAISE CARTE NATIONALE D'IDENTITE")[0] == "ok"
    assert status_of("Titre de séjour", "Titre de séjour - Residence permit")[0] == "ok"
    assert status_of("Justificatif de domicile", "Avis d'échéance — loyer du mois de mai")[0] == "ok"
    assert status_of("Justificatif de ressources", "Relevé de compte — solde créditeur")[0] == "ok"
    assert status_of("Acte de naissance", "Copie intégrale d'acte de naissance")[0] == "ok"


def test_mrz_is_enough_to_recognise_an_identity_document():
    assert status_of("Passeport", "P<FRADUPONT<<JEAN", "P")[0] == "ok"
    assert status_of("Carte d'identité", "illisible", "ID")[0] == "ok"


def test_other_document_is_named():
    status, message = status_of("Carte d'identité", "Quittance de loyer — loyer et charges, bail du 01/01")
    assert status == "warning" and "justificatif de domicile" in message
    status, message = status_of("Assurance maladie", "Bulletin de salaire — salaire net à payer")
    assert status == "warning" and "ressources" in message


def test_one_stray_word_does_not_accuse_the_document():
    assert status_of("Carte d'identité", "texte peu lisible, une facture")[0] == "unknown"


def test_health_document_as_address_proof_is_an_error():
    assert status_of("Justificatif de domicile", "Attestation de droits — Ameli, carte Vitale")[0] == "error"


def test_labels_without_expectation_are_not_checked():
    assert status_of("Photo d'identité", "n'importe quoi")[0] == "ok"


def test_local_ocr_reads_a_photo_and_recognises_its_type(monkeypatch):
    import shutil

    if not shutil.which("tesseract"):
        pytest.skip("Tesseract not installed")
    from PIL import Image, ImageDraw, ImageFont

    from app.core.config import settings

    monkeypatch.setattr(settings, "ocr_provider", "tesseract")
    image = Image.new("RGB", (1200, 300), "white")
    ImageDraw.Draw(image).text((40, 100), "CARTE NATIONALE D'IDENTITE", fill="black",
                               font=ImageFont.load_default(size=56))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    result = run(buffer.getvalue(), "image/png", "Carte d'identité")
    assert result.text_read
    assert by_id(result)["type_coherence"] == "ok"


# ICAO Doc 9303 specimens.
PASSPORT_L1 = "P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<"
PASSPORT_L2 = "L898902C36UTO7408122F1204159ZE184226B<<<<<10"
VISA_L1 = "V<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<"
VISA_L2 = "L8988901C4XXX4009078F96121096ZE184226B<<<<<<"


def test_mrz_read_as_printed():
    from app.documents.mrz import parse

    result = parse(f"{PASSPORT_L1}\n{PASSPORT_L2}")
    assert (result.format, result.document_code, result.checks_valid) == ("TD3", "P", True)
    assert result.expiry == date(2012, 4, 15)


def test_mrz_survives_a_stray_character_and_ocr_look_alikes():
    from app.documents.mrz import parse

    stray = PASSPORT_L2[:20] + "." + PASSPORT_L2[20:]  # 45 characters, as OCR gave on a real photo
    stray = stray.replace("74081", "74O81")  # O read for 0 in the birth date
    result = parse(f"{PASSPORT_L1} \n{stray}")
    assert result.checks_valid and result.expiry == date(2012, 4, 15)


def test_mrz_missing_filler_is_restored():
    from app.documents.mrz import parse

    result = parse(f"{PASSPORT_L1[:-1]}\n{PASSPORT_L2}")
    assert result.checks_valid


def test_visa_mrz_has_no_composite_digit():
    from app.documents.mrz import parse

    result = parse(f"{VISA_L1}\n{VISA_L2}")
    assert (result.format, result.document_code, result.checks_valid) == ("MRV-A", "V", True)
    assert result.expiry == date(1996, 12, 10)


def test_wrong_check_digit_still_flagged():
    from app.documents.mrz import parse

    forged = PASSPORT_L2[:27] + "8" + PASSPORT_L2[28:]  # expiry check digit 9 → 8
    assert parse(f"{PASSPORT_L1}\n{forged}").checks_valid is False


def test_visa_validation_certificate_points_to_the_sticker():
    checks = rules.identity_checks(None, [], date(2026, 12, 10),
                                   "Attestation de validation de votre visa long séjour valant titre de séjour (VLS-TS)")
    assert checks[0].status == "unknown" and "vignette" in checks[0].message


SLOTS = ["Passeport", "Visa", "Carte d'identité", "Justificatif de domicile",
         "Justificatif de ressources", "Assurance maladie", "Acte de naissance"]


def test_loose_file_gets_the_narrowest_fitting_slot():
    assert rules.suggest_slot({"passport": 4}, SLOTS) == "Passeport"
    assert rules.suggest_slot({"address": 3, "income": 1}, SLOTS) == "Justificatif de domicile"
    assert rules.suggest_slot({"residence_permit": 3, "identity_card": 3}, SLOTS) in ("Carte d'identité", "Visa")


def test_no_slot_on_thin_evidence():
    assert rules.suggest_slot({"address": 1}, SLOTS) is None
    assert rules.suggest_slot({"tax": 5}, SLOTS) == "Justificatif de ressources"  # avis d imposition
    assert rules.suggest_slot({"work": 5}, SLOTS) is None
