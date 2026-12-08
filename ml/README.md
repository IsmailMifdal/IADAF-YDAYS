# ML IADAF — v3.1 · **v5A/v5B** (Ministral 3) — aucun candidat prod validé

> **État au 2026-12-08.** Les scores enregistrés (v3.1 comme v5B stage-3b)
> ont été mesurés avec des questions `eval/gold` présentes dans le train :
> ils ne mesurent pas la généralisation. Avant tout passage en prod :
> 1. choisir **un** candidat (v3.1 Qwen3-8B ou v5B Ministral 14B) ;
> 2. le réentraîner — `train_qlora.py` écarte désormais toute question gold
>    ([`datasets/gold_guard.py`](datasets/gold_guard.py)) ;
> 3. l'évaluer à travers ai-service (RAG actif) sur des questions jamais vues ;
> 4. refaire les benchs de capacité avec un contexte de 8k (TRT était limité à 512).
>
> v5B par étapes : `.\ml\training\run_train_v5b_stage.ps1 -Stage stage2|stage3|stage3b`
> (un adapter `lora_v5b_<stage>` par étape, jamais écrasé). L'adapter local
> actuel `artifacts/lora_v5b` contient la sortie de stage-3b, déjà mélangée.
> llama.cpp écoute sur **8090** (8080 = api-gateway).

Guides : [`serving/LOCAL-V3.md`](serving/LOCAL-V3.md) · [`serving/LOCAL-V5.md`](serving/LOCAL-V5.md) · [`serving/ENGINES-V5.md`](serving/ENGINES-V5.md) · [`datasets/BRIEF-V5.md`](datasets/BRIEF-V5.md) · [`datasets/COMPARE-V5A-V5B.md`](datasets/COMPARE-V5A-V5B.md) · [`datasets/SCALE-CAPACITY-V5.md`](datasets/SCALE-CAPACITY-V5.md) · [`serving/RELEASE-V3.1.md`](serving/RELEASE-V3.1.md) · [`serving/TRTLLM-MONO-SCALE.md`](serving/TRTLLM-MONO-SCALE.md) · [`artifacts/README.md`](artifacts/README.md)

## Train v5 — double piste (souverain FR)

- **V5A** = Ministral **8B** → vitesse / ≥ 50–60 tok/s/user  
- **V5B** = Ministral **14B** → qualité  
- Mix SFT **commun** + docs-in-context (prêt / pas prêt admin FR)

```powershell
python ml/datasets/download_v5.py
.\ml\training\run_train_v5.ps1 -Variant A    # 8B
.\ml\training\run_train_v5.ps1 -Variant B    # 14B
# Smoke : .\ml\training\run_train_v5.ps1 -Variant A -MaxSteps 20 -SkipExport -AllowLowHit
```

Configs : [`configs/model_v5a.yaml`](configs/model_v5a.yaml) · [`configs/model_v5b.yaml`](configs/model_v5b.yaml). Serve : [`serving/LOCAL-V5.md`](serving/LOCAL-V5.md).

### Bench architecture multi-user (256 / 512)

Plan : [`eval/ARCH-SCALE-PLAN-V5.md`](eval/ARCH-SCALE-PLAN-V5.md) · engines : [`serving/ENGINES-V5.md`](serving/ENGINES-V5.md)

```powershell
$env:OPENAI_BASE_URL = "http://127.0.0.1:8000/v1"
.\ml\eval\run_arch_scale_matrix.ps1 -Track v5a -Engine vllm -Quant fp8
# Après plusieurs cellules :
python ml/eval/summarize_arch_scale.py
# → artifacts/results/current/arch_scale_summary.json
```

## Exploitation

```powershell
# Stack locale GGUF + Postgres embarqué + ai-service
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\ml\serving\start-local-v3_1.ps1

# Prod multi-user — TRT IADAF NVFP4 (WSL Ubuntu-24.04 ou 26.04)
wsl -d Ubuntu-26.04 -- bash ml/serving/_wsl_serve_iadaf_nvfp4.sh
# Laptop 16 Go : plafonner le batch si besoin
# $env:TRTLLM_MAX_BATCH=128; wsl -d Ubuntu-26.04 -- bash ml/serving/_wsl_serve_iadaf_nvfp4.sh
```

Capacité mesurée (RTX 5080 Laptop, TRT-LLM 1.4 NVFP4, ≥ 60 tok/s/user) : **3 users** — détail `artifacts/results/current/bench_capacity_60tps_summary.json`.

| Mode | Entrée | URL |
|------|--------|-----|
| Local qualité | `start-local-v3_1.ps1` / `llama-iadaf.ps1` | `http://127.0.0.1:8090/v1` → ai-service `:8086` |
| Multi-user | `_wsl_serve_iadaf_nvfp4.sh` | `http://127.0.0.1:8000/v1` |
| Env type | `configs/serving.env.example` | copier vers `ai-service/.env` |

Runtime local (logs, `pgdata`, `pg_uri.txt`) → **`ml/.tools/`** (gitignored). Postgres embarqué : `serving/keep_pgserver.py`.

Gates : `artifacts/results/current/phase_gates_v3.json`.

## Layout

| Dossier | Rôle |
|---------|------|
| `serving/` | Démarrage, export NVFP4, healthcheck |
| `eval/` | Qualité, scénarios, débit, smoke |
| `training/` | QLoRA + export GGUF (`run_train_v3_1.ps1`) |
| `datasets/` | Sources + builders SFT/RAG |
| `configs/` | `model_v3_1.yaml`, `serving.env.example` |
| `artifacts/` | Modèles / index / résultats (hors git sauf README) |

Artefacts lourds (privé HF) : [`iadaf/models-v3_1`](https://huggingface.co/iadaf/models-v3_1) · [`iadaf/datasets-v3_1`](https://huggingface.co/datasets/iadaf/datasets-v3_1) — commandes pull/push dans [`artifacts/README.md`](artifacts/README.md).

## Scripts actifs (`serving/`)

| Script | Usage |
|--------|--------|
| `start-local-v3_1.ps1` | Stack locale complète |
| `llama-iadaf.ps1` | llama-server seul (GGUF v3.1) |
| `keep_pgserver.py` | Postgres embarqué → `.tools/pg_uri.txt` |
| `healthcheck.py` | Probe OpenAI-compat |
| `_wsl_trtllm_env.sh` | Env TRT-LLM WSL (`source`) |
| `_wsl_serve_iadaf_nvfp4.sh` | Serve modèle IADAF NVFP4 |
| `_wsl_export_iadaf_nvfp4.sh` / `export_iadaf_nvfp4.py` | Rebuild NVFP4 |
| `_wsl_upgrade_trtllm.sh` | Upgrade package TRT-LLM |

## Eval (résumé)

Voir commandes détaillées dans [`serving/LOCAL-V3.md`](serving/LOCAL-V3.md).

```powershell
.\ml\.venv\Scripts\Activate.ps1
# puis run_rag_hit / run_skills / run_scenarios_reels / run_quality / bench_*
```

## Train v3.1

```powershell
.\ml\training\run_train_v3_1.ps1
```

Configs historiques (`model.yaml`, `model_v3.yaml`, VL) et scripts `run_train*.ps1` / `run_train_vl.ps1` restent pour rejouabilité — le chemin courant est **v3.1**.
