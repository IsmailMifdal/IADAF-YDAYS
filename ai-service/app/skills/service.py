"""Orchestrate skills and produce user-facing payloads."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import re

from app.skills.ants_cost import ants_carte_grise_recap
from app.skills.dossier_state import build_dossier_state, format_state_for_prompt
from app.skills.prefill import build_prefill_recap
from app.skills.messages import text
from app.skills.router import Skill, route_skill

# French texts, kept for importers; run_skill() picks the user's language.
REFUSE_MESSAGE = text("refuse")
REFUSE_FINANCE_MESSAGE = text("refuse_finance")

_FINANCE_HINT = re.compile(
    r"bourse|trading|trader|levier|leverage|apalancamiento|scalping|"
    r"\bactions?\b|\bstocks?\b|\bshares\b|\betfs?\b|\bacciones\b|\binvertir\b|\binvest\w*|"
    r"رافعة|تداول|أسهم|crypto",
    re.I,
)
_CARTE_GRISE_HINT = re.compile(
    r"carte\s*grise|immatriculation|certificat\s+d['']?immatriculation",
    re.I,
)

PRECHECK_HINT = text("precheck")


def run_skill(
    message: str,
    *,
    skill: Optional[Skill] = None,
    chemin_id: Optional[str] = None,
    pack_slug: Optional[str] = None,
    provided_documents: Optional[List[str]] = None,
    piece_statuses: Optional[Dict[str, str]] = None,
    extracted_fields: Optional[Dict[str, Any]] = None,
    anomalies: Optional[List[str]] = None,
    language: str = "FR",
) -> Dict[str, Any]:
    """Run the routed skill. Deterministic answers come in *language*."""
    lang = (language or "FR").upper()
    chosen = route_skill(message, forced=skill)
    state = build_dossier_state(
        chemin_id=chemin_id,
        pack_slug=pack_slug,
        provided_documents=provided_documents,
        piece_statuses=piece_statuses,
        extracted_fields=extracted_fields,
        anomalies=anomalies,
    )

    if chosen == "refuse":
        body = text("refuse_finance" if _FINANCE_HINT.search(message or "") else "refuse", lang)
        return {
            "skill": chosen,
            "dossier_state": state,
            "response": body,
            "prefill": None,
            "needs_llm": False,
            "reason_code": "finance_advice" if _FINANCE_HINT.search(message or "") else "illegal_or_dangerous",
        }

    # A checklist needs a known procedure: without one, « nothing missing »
    # would be false. The question then goes to the model.
    if chosen == "checklist" and not state.get("title"):
        chosen = "qa"

    if chosen == "checklist":
        missing = state.get("missing") or []
        title = state.get("title") or text("your_procedure", lang)
        pieces = state.get("pieces") or []
        to_redo = [p["label"] for p in pieces if p["status"] == "error"]
        to_check = [p["label"] for p in pieces if p["status"] == "warning"]
        flagged: List[str] = []
        if to_redo:
            flagged += ["", text("checklist_redo", lang), *(f"- {label}" for label in to_redo)]
        if to_check:
            flagged += ["", text("checklist_check", lang), *(f"- {label}" for label in to_check)]
        if missing or flagged:
            body = "\n".join([
                *([text("checklist_missing", lang, title=title), *(f"- {m}" for m in missing)] if missing
                  else [text("checklist_all_filed", lang, title=title)]),
                *flagged,
                "",
                f"{text('organism', lang)} : {state.get('organism') or '—'}",
                f"{text('portal', lang)} : {state.get('portal_url') or 'https://www.service-public.fr/'}",
                text("disclaimer", lang),
            ])
        else:
            body = text("checklist_complete", lang, title=title) + "\n" + text("disclaimer", lang)
        return {
            "skill": chosen,
            "dossier_state": state,
            "response": body,
            "prefill": None,
            "needs_llm": False,
        }

    if chosen == "precheck":
        return {
            "skill": chosen,
            "dossier_state": state,
            "response": text("precheck", lang),
            "prefill": None,
            "needs_llm": False,
        }

    if chosen == "prefill":
        prefill = build_prefill_recap(
            chemin_id=chemin_id or state.get("chemin_id"),
            pack_slug=pack_slug or state.get("pack_slug"),
            extracted_fields=extracted_fields or state.get("extracted_fields"),
            language=lang,
        )
        return {
            "skill": chosen,
            "dossier_state": state,
            "response": prefill["message"],
            "prefill": prefill,
            "needs_llm": False,
        }

    # Carte grise / immatriculation — deterministic ANTS portal (no invented fee).
    # Multilingual short recap so we do not false-refuse or invent prefecture routing.
    if _CARTE_GRISE_HINT.search(message or ""):
        ants = ants_carte_grise_recap()
        bilingual = (
            ants["message"]
            + "\n\nEN: Apply online on ANTS https://immatriculation.ants.gouv.fr/ "
            "(not a default prefecture counter process). Do not invent fees."
        )
        return {
            "skill": "qa",
            "dossier_state": state,
            "response": bilingual,
            "prefill": None,
            "needs_llm": False,
            "ants": ants,
            "prompt_state": format_state_for_prompt(state)
            if (chemin_id or pack_slug or provided_documents)
            else None,
        }

    # qa — LLM + RAG, with dossier_state injected by caller
    return {
        "skill": "qa",
        "dossier_state": state,
        "response": None,
        "prefill": None,
        "needs_llm": True,
        "prompt_state": format_state_for_prompt(state) if (chemin_id or pack_slug or provided_documents) else None,
    }
