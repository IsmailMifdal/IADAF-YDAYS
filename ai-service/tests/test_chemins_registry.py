"""The chemin registry shipped in the image must match the repository's."""

import json
from pathlib import Path

import pytest

from app.skills import chemins

REPO_REGISTRY = Path(__file__).resolve().parents[2] / "chemins" / "registry.json"


def test_registry_is_bundled_and_not_empty():
    assert chemins.list_chemins()


@pytest.mark.skipif(not REPO_REGISTRY.is_file(), reason="outside the repository")
def test_bundled_copy_matches_repository_registry():
    bundled = json.loads(chemins._REGISTRY.read_text(encoding="utf-8"))
    canonical = json.loads(REPO_REGISTRY.read_text(encoding="utf-8"))
    assert bundled == canonical, (
        "ai-service/app/data/chemins/registry.json is out of date: "
        "copy chemins/registry.json over it"
    )
