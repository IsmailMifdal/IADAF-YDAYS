"""Load the generic chemin registry (shared with ML / product)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

# Copy of the repository's chemins/registry.json shipped inside the image (the
# Docker build context is ai-service/ only). tests/test_chemins_registry.py
# fails when the two drift apart.
_REGISTRY = Path(__file__).resolve().parents[1] / "data" / "chemins" / "registry.json"


@lru_cache(maxsize=1)
def load_registry() -> Dict[str, Any]:
    """Load the registry; a missing or empty one is a deployment error.

    Without it every dossier would look complete (no required documents), so
    the service refuses to start rather than answer wrongly.
    """
    if not _REGISTRY.is_file():
        raise RuntimeError(f"Chemin registry not found: {_REGISTRY}")
    data = json.loads(_REGISTRY.read_text(encoding="utf-8"))
    if not data.get("chemins"):
        raise RuntimeError(f"Chemin registry is empty: {_REGISTRY}")
    return data


def list_chemins() -> List[Dict[str, Any]]:
    return list(load_registry().get("chemins") or [])


def by_chemin_id(chemin_id: str) -> Optional[Dict[str, Any]]:
    for c in list_chemins():
        if c.get("chemin_id") == chemin_id:
            return c
    return None


def by_pack_slug(slug: str) -> Optional[Dict[str, Any]]:
    for c in list_chemins():
        if c.get("pack_slug") == slug:
            return c
    return None


def resolve_chemin(chemin_id: Optional[str] = None, pack_slug: Optional[str] = None) -> Optional[Dict[str, Any]]:
    if chemin_id:
        found = by_chemin_id(chemin_id)
        if found:
            return found
    if pack_slug:
        return by_pack_slug(pack_slug)
    return None
