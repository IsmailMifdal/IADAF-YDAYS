"""Compliance rules, by kind of document.

Each rule returns a check with a fixed message: results are explainable,
testable, and the same for everyone. "unknown" means the rule could not be
applied (nothing readable) — it is never reported as a pass.
"""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta
from typing import List, Literal, Optional

from app.documents import text as doc_text
from app.documents.mrz import MrzResult

Status = Literal["ok", "warning", "error", "unknown"]

# A proof of address must be under three months old (préfecture, CAF, CPAM).
ADDRESS_PROOF_MAX_AGE = timedelta(days=92)
# An identity document expiring within this delay will not last the procedure.
EXPIRY_SOON = timedelta(days=90)


@dataclass(frozen=True)
class Check:
    id: str
    status: Status
    message: str


def _norm(label: str) -> str:
    stripped = unicodedata.normalize("NFKD", label.lower())
    return "".join(c for c in stripped if not unicodedata.combining(c))


def category(document_type: str) -> str:
    """Kind of document behind a pack's label (« Passeport », « [CAF] RIB »…)."""
    label = _norm(document_type)
    if any(w in label for w in ("passeport", "carte d'identite", "piece d'identite", "titre de sejour",
                                "visa", "carte de resident")):
        return "identity"
    if "justificatif de domicile" in label or "attestation de domicile" in label:
        return "address"
    if "rib" in label.split() or "releve d'identite bancaire" in label:
        return "bank"
    return "other"


# The ANEF certificate that a long-stay visa (VLS-TS) has been validated: it
# proves the validation, not the visa's end date, printed on the visa sticker.
_VISA_VALIDATION = ("attestation de validation", "validation de votre visa", "visa long sejour valant titre",
                    "vls-ts")


def identity_expiry(mrz: Optional[MrzResult], dates: list[doc_text.FoundDate]) -> Optional[date]:
    """End of validity: the MRZ's, else the latest date labelled as such."""
    if mrz is not None and mrz.expiry is not None:
        return mrz.expiry
    labelled = doc_text.labelled(dates, doc_text.EXPIRY_WORDS)
    return max(labelled) if labelled else None


def address_issued(dates: list[doc_text.FoundDate], today: date) -> Optional[date]:
    """Issue date of a proof of address: the labelled one, else the latest past date."""
    past = [d for d in doc_text.labelled(dates, doc_text.ISSUE_WORDS) if d <= today]
    if not past:
        past = [d.value for d in dates if d.value <= today]
    return max(past) if past else None


def identity_checks(
    mrz: Optional[MrzResult], dates: list[doc_text.FoundDate], today: date, content_text: str = ""
) -> list[Check]:
    checks: list[Check] = []

    if mrz is not None:
        if mrz.checks_valid:
            checks.append(Check("mrz", "ok", "Bande de lecture automatique (MRZ) lue et cohérente."))
        else:
            checks.append(Check("mrz", "warning",
                                "La bande de lecture automatique (MRZ) est mal lue ou incohérente : "
                                "reprenez la photo bien à plat, sans reflet."))
    expiry = identity_expiry(mrz, dates)

    if expiry is None:
        blob = _norm(content_text)
        if "validation" in blob and any(w in blob for w in _VISA_VALIDATION):
            checks.append(Check("expiry", "unknown",
                                "Attestation de validation du visa : elle ne porte pas la date de fin du visa. "
                                "Vérifiez-la sur la vignette visa de votre passeport, ou déposez la vignette."))
        else:
            checks.append(Check("expiry", "unknown", "Date de fin de validité non lue : vérifiez-la vous-même."))
    elif expiry < today:
        checks.append(Check("expiry", "error",
                            f"Document expiré depuis le {expiry:%d/%m/%Y} : il sera refusé."))
    elif expiry - today <= EXPIRY_SOON:
        checks.append(Check("expiry", "warning",
                            f"Document valable jusqu'au {expiry:%d/%m/%Y} seulement : "
                            "il risque d'expirer avant la fin de la démarche."))
    else:
        checks.append(Check("expiry", "ok", f"Document valable jusqu'au {expiry:%d/%m/%Y}."))
    return checks


def address_checks(dates: list[doc_text.FoundDate], today: date) -> list[Check]:
    issued = address_issued(dates, today)
    if issued is None:
        return [Check("recency", "unknown", "Date d'émission non lue : le justificatif doit dater de moins de 3 mois.")]
    if today - issued > ADDRESS_PROOF_MAX_AGE:
        return [Check("recency", "error",
                      f"Justificatif du {issued:%d/%m/%Y} : il doit dater de moins de 3 mois.")]
    return [Check("recency", "ok", f"Justificatif du {issued:%d/%m/%Y}, de moins de 3 mois.")]


def bank_checks(content_text: str) -> list[Check]:
    iban = doc_text.find_iban(content_text)
    if iban is None:
        return [Check("iban", "unknown", "IBAN non lu : vérifiez qu'il figure bien sur le RIB.")]
    if doc_text.iban_is_valid(iban):
        return [Check("iban", "ok", "IBAN présent et valide (clé de contrôle correcte).")]
    return [Check("iban", "error", "L'IBAN lu est invalide (clé de contrôle fausse) : vérifiez le RIB.")]


_ALLOWED_SUFFIXES = {".pdf", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
_ALLOWED_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/webp", "image/tiff"}


def file_format_checks(filename: Optional[str], content_type: Optional[str] = None) -> List[Check]:
    """Accept common admin upload formats only.

    The content type the document service returns is authoritative; the file
    name is a fallback. With neither, no check is reported: an "unknown" here
    would only ever downgrade the overall result.
    """
    if content_type and content_type.lower() in _ALLOWED_TYPES:
        return [Check("format", "ok", "Format accepté pour dépôt.")]
    if not filename:
        if content_type:
            return [Check("format", "error",
                          "Format de fichier non accepté : utilisez PDF, JPEG, PNG ou WebP.")]
        return []
    lower = filename.lower().strip()
    dot = lower.rfind(".")
    suffix = lower[dot:] if dot >= 0 else ""
    if suffix in _ALLOWED_SUFFIXES:
        return [Check("format", "ok", f"Format {suffix} accepté pour dépôt.")]
    return [Check("format", "error",
                  f"Format « {suffix or 'inconnu'} » non accepté : utilisez PDF, JPEG, PNG ou WebP.")]


# Kinds of document recognised in the text, with what is shown to the user and
# the words (accent-free, lower case) that mark them. A word counts once.
_KIND_NAMES = {
    "identity_card": "une carte d'identité",
    "passport": "un passeport",
    "residence_permit": "un titre de séjour",
    "visa": "un visa",
    "address": "un justificatif de domicile",
    "income": "un justificatif de ressources",
    "bank": "un RIB",
    "health": "une pièce d'assurance maladie",
    "birth": "un acte de naissance",
    "tax": "un document fiscal",
    "work": "un contrat de travail ou un certificat de scolarité",
}
_KIND_SIGNALS = {
    "identity_card": ("carte nationale d'identite", "carte d'identite", "identity card", "national identity",
                      "carte nationale", "documento nacional de identidad", "idfra"),
    "passport": ("passeport", "passport", "pasaporte"),
    "residence_permit": ("titre de sejour", "residence permit", "carte de sejour", "carte de resident",
                         "permis de sejour", "permiso de residencia"),
    "visa": ("visa", "vls-ts", "long sejour"),
    "address": ("quittance", "avis d'echeance", "attestation d'hebergement", "hebergement", "heberge",
                "loyer", "facture", "electricite", "taxe d'habitation", "contrat de location", "bail"),
    "income": ("bulletin de paie", "bulletin de salaire", "salaire", "net a payer", "releve de compte",
               "solde", "revenus", "attestation de paiement", "france travail", "pole emploi", "bourse"),
    "bank": ("iban", "bic", "releve d'identite bancaire", "titulaire du compte"),
    "health": ("vitale", "ameli", "assurance maladie", "attestation de droits", "securite sociale", "cpam"),
    "birth": ("acte de naissance", "extrait d'acte", "copie integrale", "birth certificate", "acta de nacimiento"),
    "tax": ("avis d'imposition", "numero fiscal", "impots.gouv", "revenu fiscal de reference",
            "finances publiques"),
    "work": ("contrat de travail", "certificat de scolarite", "annee universitaire", "employeur"),
}
# What each pack label may hold; the first rule whose words are all in the
# label wins. A label none matches (« Photo d'identité », « Situation
# familiale »…) is not checked for type.
_EXPECTED_KINDS = (
    (("visa", "titre de sejour"), {"visa", "residence_permit"}),
    (("passeport", "carte d'identite"), {"passport", "identity_card"}),
    (("passeport",), {"passport"}),
    (("carte d'identite",), {"identity_card", "passport", "residence_permit"}),
    (("piece d'identite",), {"identity_card", "passport", "residence_permit"}),
    (("titre de sejour",), {"residence_permit"}),
    (("carte de resident",), {"residence_permit"}),
    (("visa",), {"visa", "residence_permit"}),
    (("domicile",), {"address"}),
    (("attestation de loyer",), {"address"}),
    (("contrat de location",), {"address"}),
    (("ressources",), {"income", "tax"}),
    (("revenus",), {"income", "tax"}),
    (("numero fiscal",), {"tax"}),
    (("rib",), {"bank"}),
    (("releve d'identite bancaire",), {"bank"}),
    (("assurance maladie",), {"health"}),
    (("securite sociale",), {"health"}),
    (("acte de naissance",), {"birth"}),
    (("contrat de travail",), {"work"}),
)
# A competing kind is named only on clear evidence, not on one stray word.
_OTHER_KIND_MIN_SIGNALS = 2


def _expected_kinds(document_type: str) -> Optional[set]:
    label = _norm(document_type)
    for words, kinds in _EXPECTED_KINDS:
        if all(word in label for word in words):
            return kinds
    return None


def recognise_kinds(content_text: str, mrz_code: Optional[str] = None) -> dict:
    """Kinds of document the text shows, each with its number of signals."""
    blob = " ".join(_norm(content_text or "").split())
    scores = {kind: sum(word in blob for word in words) for kind, words in _KIND_SIGNALS.items()}
    # A machine-readable zone is the strongest signal there is (ICAO 9303).
    if mrz_code:
        code = mrz_code.upper()
        if code.startswith("P"):
            scores["passport"] += 3
        elif code.startswith("V"):
            scores["visa"] += 3
        else:
            # Cards (TD1/TD2): the code does not tell an identity card from a
            # residence permit (I, ID, IR, AR, MD… vary by issuing state).
            scores["identity_card"] += 3
            scores["residence_permit"] += 3
    return {kind: score for kind, score in scores.items() if score}


def suggest_slot(kinds: dict, slots: List[str]) -> Optional[str]:
    """The pack slot whose expected kinds hold the clearest recognised kind.

    Only on clear evidence (an MRZ, or two signals): a wrong suggestion
    would file a document under the wrong label.
    """
    for kind, score in sorted(kinds.items(), key=lambda item: -item[1]):
        if score < _OTHER_KIND_MIN_SIGNALS:
            break
        # The narrowest slot first: a passport goes to « Passeport », not to
        # « Carte d'identité » that also accepts one.
        fitting = [(len(_expected_kinds(s) or ()), s) for s in slots if kind in (_expected_kinds(s) or ())]
        if fitting:
            return min(fitting)[1]
    return None


def type_coherence_checks(
    document_type: str, content_text: str, mrz_code: Optional[str] = None
) -> List[Check]:
    """Does what was read look like the document the user said it is?"""
    blob = _norm(content_text or "")
    if not blob.strip():
        return [Check("type_coherence", "unknown", "Contenu texte insuffisant pour vérifier le type de pièce.")]

    # Clear mismatch: a health document filed as a proof of address.
    if category(document_type) == "address" and any(w in blob for w in ("vitale", "ameli", "securite sociale")):
        if not any(w in blob for w in ("loyer", "quittance", "edf", "engie", "facture", "domicile", "heberg")):
            return [Check("type_coherence", "error",
                          "Le contenu ressemble à une pièce santé, pas à un justificatif de domicile.")]

    expected = _expected_kinds(document_type)
    if expected is None:
        return [Check("type_coherence", "ok", "Cohérence apparente entre le type déclaré et le contenu lu.")]

    found = recognise_kinds(content_text, mrz_code)
    matching = sorted((kind for kind in expected if kind in found), key=lambda k: -found[k])
    if matching:
        return [Check("type_coherence", "ok",
                      f"Type de pièce reconnu : le contenu correspond à {_KIND_NAMES[matching[0]]}.")]
    others = sorted(found.items(), key=lambda item: -item[1])
    if others and others[0][1] >= _OTHER_KIND_MIN_SIGNALS:
        return [Check("type_coherence", "warning",
                      f"Le contenu ressemble plutôt à {_KIND_NAMES[others[0][0]]} : "
                      f"vérifiez que vous avez déposé la bonne pièce.")]
    return [Check("type_coherence", "unknown",
                  "Type de pièce non reconnu dans le texte lu : vérifiez vous-même que c'est la bonne pièce.")]


# 14 digits, written either solid or grouped 3-3-3-5 as on invoices and Kbis.
_SIRET_RE = re.compile(r"(?<!\d)(\d{3}[ .]?\d{3}[ .]?\d{3}[ .]?\d{5})(?!\d)")


def siret_checks(content_text: str) -> List[Check]:
    """Check the SIRET key (Luhn) when the document actually names a SIRET.

    Only a 14-digit number standing on its own counts, and only in a text that
    mentions "SIRET": stitching every digit of the page together (dates,
    amounts, references) would "validate" numbers that are not there.
    """
    if "siret" not in _norm(content_text or ""):
        return []
    candidates = [re.sub(r"[ .]", "", m) for m in _SIRET_RE.findall(content_text)]
    candidates = [c for c in candidates if not c.startswith("000")]
    if not candidates:
        return []
    for siret in candidates[:5]:
        if _siret_valid(siret):
            return [Check("siret", "ok", f"SIRET {siret[:3]}***{siret[-3:]} : clé de contrôle valide.")]
    return [Check("siret", "warning", "Le numéro SIRET lu a une clé de contrôle invalide : vérifiez-le.")]


def _siret_valid(siret: str) -> bool:
    if len(siret) != 14 or not siret.isdigit():
        return False
    total = 0
    for idx, ch in enumerate(reversed(siret)):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def chemin_label_checks(document_type: str, allowed_labels: Optional[List[str]]) -> List[Check]:
    """Warn when the uploaded slot is not in the chemin checklist."""
    if not allowed_labels:
        return []
    norm_allowed = {_norm(x) for x in allowed_labels}
    label = _norm(document_type)
    if label in norm_allowed or any(label in a or a in label for a in norm_allowed):
        return [Check("chemin_slot", "ok", "Pièce attendue dans ce parcours.")]
    return [Check("chemin_slot", "warning",
                  "Cette pièce n'est pas dans la checklist du parcours : vérifiez le type déposé.")]
