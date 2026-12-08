# Comparatif **V4 / V5A / V5B** (+ stage-2 / stage-3b)

Même evals laptop (`llama.cpp`, `:8080`). Hardware : RTX 5080 16 Go. Mesures **2026-12-06 → 2026-12-07**.
Snapshots : `ml/artifacts/results/weekend_2026-12-06/` (`v5b_stage2/`, `v5b_stage3b_q5/`).

## Matrice de décision

| Critère | Seuil | V4 | V5A | V5B | s2 Q4 | s2 Q5 | **s3b Q5** | Gagnant |
|---------|-------|----|-----|-----|-------|-------|------------|---------|
| Qualité gold FR | ≥ 0.90 | 88 % **KO** | **98,1 %** | 97,2 % | 94,4 % | 95,4 % | **98,2 %** | **V5B s3b ≈ V5A** |
| Docs | ≥ 0.85 | 82,9 % **KO** | 82,9 % **KO** | 88,6 % | 94,3 % | **97,1 %** | **91,4 %** | s2 Q5 / s3b OK |
| Skills | 22/22 | 22 | 22 | 22 | 22 | — | **22** | égal |
| Multilang | ≥ 90 % | 92 % | 77 % | 92 % | 98 % | — | **100 %** (92/92) | **V5B s3b** |
| AR | ≥ 18/23 | 20 | 10 | 18 | 22 | — | **23/23** | **V5B s3b** |
| tok/s court @1 | ≥ 50 | **161** | **151** | 101 | 100 | — | ~100 | V4/V5A |
| Artefact | — | ~5 Go | ~5 Go | ~8 Go | 7,7 | 9,0 | **Q4 7,7 / Q5 9,0** | — |

### Multilang s3b

| Lang | Score |
|------|------:|
| FR / EN / ES / AR | **23/23** |
| Total | **92/92 (100 %)** |

Fix RAG (2026-12-08) : overlay `scan_flou` + `renouvellement` ES/FR/EN + topic-expand anti-récépissé sur questions scan flou.

## Opti qualité (cumul)

1. **Stage-2** : KO docs / carte-grise / AR (4000 ex)
2. **Stage-3 / 3b** : patch gold quality FR + docs + stick ES/AR · lr ↓ · anchors docs
3. RAG overlay ANEF / VLS-TS / urgences / rétention / anti-Vitale / scan_flou / renouvellement multilang
4. GGUF **Q4_K_M** + **Q5_K_M**

## Verdict

**Ship V5B stage-3b.**  
- Machine **dev / prod laptop** : `iadaf-ministral3-14b-v5b-Q5_K_M.gguf` (qualité max) ou Q4 si disque serré.  
- Cleanup copie : `.\ml\artifacts\pack_for_dev.ps1 -DropVenv`

```powershell
.\ml\serving\llama-iadaf.ps1 `
  -ModelPath ml\artifacts\gguf\iadaf-ministral3-14b-v5b-Q5_K_M.gguf `
  -Parallel 2 -CtxSize 24576
```

## Scale reporté

vLLM FP8 / NVFP4 / C=256 — [`../eval/ARCH-SCALE-PLAN-V5.md`](../eval/ARCH-SCALE-PLAN-V5.md).
