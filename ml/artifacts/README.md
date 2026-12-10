# Artefacts ML IADAF

Les binaires (GGUF, LoRA, NVFP4, index, résultats) sont **hors git**.  
Orga Hugging Face privée : [iadaf](https://huggingface.co/iadaf).

| Repo HF | Contenu |
|---------|---------|
| [`iadaf/models-v3_1`](https://huggingface.co/iadaf/models-v3_1) | `gguf/`, `lora_v3_1/`, `iadaf_qwen3_8b_nvfp4/` (+ `rag_v3/`, `results/` si uploadés) |
| [`iadaf/datasets-v3_1`](https://huggingface.co/datasets/iadaf/datasets-v3_1) | `processed/instruct_train_v3_1.jsonl` (+ labels/VL si présents) — **pas** de `instruct_train_v3` |
| [`iadaf/datasets-v4`](https://huggingface.co/datasets/iadaf/datasets-v4) | **v4** : `processed/instruct_train_v4.jsonl` (+ meta) — à créer au 1er push |
| [`iadaf/models-v4`](https://huggingface.co/iadaf/models-v4) | **après train** : `lora_v4/`, GGUF, NVFP4 |
| [`iadaf/datasets-v5`](https://huggingface.co/datasets/iadaf/datasets-v5) | **v5** : `processed/instruct_train_v5.jsonl` (+ meta, docs-in-context) |
| [`iadaf/models-v5`](https://huggingface.co/iadaf/models-v5) | **après train** : `lora_v5a/` + `lora_v5b/`, GGUF 8B/14B, NVFP4 |

`datasets/curated/` et les builders restent dans git. `datasets/raw/` est régénérable via `download_*.py` (non poussé sur HF ; ~300 Mo locaux optionnels).

## Sync (pull)

Token **Write** (ou Read) avec droits orga `iadaf`, puis :

```powershell
pip install -U "huggingface_hub[cli]"
hf auth login

# Depuis la racine du repo
hf download iadaf/models-v3_1 --local-dir ml/artifacts
hf download iadaf/datasets-v3_1 --repo-type dataset --local-dir ml/datasets
```

Après pull, les chemins locaux attendus par `start-local-v3_1.ps1` / le train sont les mêmes (`ml/artifacts/gguf/…`, `ml/datasets/processed/…`).

## Sync (push) — propriétaire des artefacts

Toujours préciser `--repo-type dataset` pour le dataset (sinon HF crée un faux *model*).

```powershell
hf upload iadaf/models-v3_1 ml/artifacts/gguf gguf
hf upload iadaf/models-v3_1 ml/artifacts/lora_v3_1 lora_v3_1
hf upload iadaf/models-v3_1 ml/artifacts/iadaf_qwen3_8b_nvfp4 iadaf_qwen3_8b_nvfp4
hf upload iadaf/models-v3_1 ml/artifacts/rag_v3 rag_v3
hf upload iadaf/models-v3_1 ml/artifacts/results results

hf upload iadaf/datasets-v3_1 ml/datasets/processed processed --repo-type dataset

# --- Dataset SFT v4 (avant / pour machine de train) ---
# CLI récente : `hf repos` (pluriel), pas `hf repo`
hf repos create iadaf/datasets-v4 --type dataset --private --exist-ok
hf upload iadaf/datasets-v4 ml/datasets/processed/instruct_train_v4.jsonl processed/instruct_train_v4.jsonl --repo-type dataset
hf upload iadaf/datasets-v4 ml/datasets/processed/instruct_train_v4.meta.json processed/instruct_train_v4.meta.json --repo-type dataset

# Sur la machine de train (pull data seule) :
# hf download iadaf/datasets-v4 --repo-type dataset --local-dir ml/datasets

# --- Après train : pousser le LoRA ---
# hf repos create iadaf/models-v4 --type model --private --exist-ok
# hf upload iadaf/models-v4 ml/artifacts/lora_v4 lora_v4

# --- v5A / v5B Ministral-3 ---
# datasets-v5 déjà créé / poussé (instruct_train_v5 + meta + docs_in_context)
# hf download iadaf/datasets-v5 --repo-type dataset --local-dir ml/datasets
# Bases locales : ml/artifacts/base_models/ (+ prefetch_bases.py)
# Après train :
# hf repos create iadaf/models-v5 --type model --private --exist-ok
# hf upload iadaf/models-v5 ml/artifacts/lora_v5a lora_v5a
# hf upload iadaf/models-v5 ml/artifacts/lora_v5b lora_v5b
```

## Copie machine dédiée (train) → retour dev

Checklist à jour **v4 + v5a/v5b** : [`../datasets/TRAIN-PACK-V4-V5.md`](../datasets/TRAIN-PACK-V4-V5.md) (~725 Mo data + code).

**À emporter (léger si mixes déjà build) :**

| Élément | Obligatoire |
|---------|:-----------:|
| Git / code (`train_qlora.py`, `model_v4|v5a|v5b.yaml`, `run_train_v4|v5.ps1`) | oui |
| `processed/instruct_train_v4.jsonl` + `instruct_train_v5.jsonl` (+ meta) | oui |
| `raw/v4/` + `curated/` + `eval/gold/` + `artifacts/rag_v3/` | oui (recommandé offline) |
| Python CUDA + auth HF (Qwen3-8B / Ministral-3-8B / 14B) | oui sur la machine |
| `gguf` / `lora_v3_1` / NVFP4 | non pour le train |

**Retour sur la machine de dev :**

| Élément | |
|---------|--|
| `ml/artifacts/lora_v4/` | adapter entraîné |
| optionnel GGUF / NVFP4 | export local ou push `iadaf/models-v4` puis `hf download` |

## Modèles (racine `artifacts/`)

| Chemin | Rôle | Disque |
|--------|------|--------|
| `gguf/*-Q4_K_M.gguf` | Serve llama.cpp (prod laptop) | **garder** (~8–22 Go) |
| `lora_v4/` `lora_v5a/` `lora_v5b/` | Adapters finaux (`adapter_model.safetensors`) | **garder** (~0.5 Go) |
| `rag_v3/` | Index RAG | **garder** |
| `merged_*` | HF merge BF16 | **supprimer** après export GGUF |
| `base_models/*` BF16 / `*-text` | Prefetch train | **supprimer** hors machine de train |
| `lora_*/checkpoint-*` | Checkpoints intermédiaires | **supprimer** (save_total_limit=2) |
| `gguf/*-f16.gguf` | Intermédiaire quant | **supprimer** après Q4 |
| `iadaf_ministral3_14b_v5b_nvfp4_awq/` | TRT v5B (servi) | **garder** |
| `iadaf_*_nvfp4/` (sans `_awq`) / `iadaf_qwen3_8b_nvfp4/` | Anciens exports | **supprimer** (`cleanup_disk.ps1`) |

**Politique disque (après train) :** footprint cible **~17 Go** serve-ready (Q4+Q5 v5b + LoRA + rag).  
Cleanup train→dev : `.\ml\artifacts\pack_for_dev.ps1 -DropVenv` (voir [`COPY-TO-DEV.md`](COPY-TO-DEV.md)).  
Cleanup partiel : `.\ml\artifacts\cleanup_disk.ps1` · `-DropBases` · `-KeepOnlyV5b`.

Restore bases train : `python ml/artifacts/base_models/prefetch_bases.py` puis `export_ministral_text.py`.

## Résultats

| Dossier | Contenu |
|---------|---------|
| `results/current/` | Derniers benches / evals / gates / courbe |
| `results/archive/` | Comparatifs engines historiques (base NVFP4, llama C32) |

Index principal : `results/current/phase_gates_v3.json` · `results/current/bench_iadaf_nvfp4_summary.json`.
