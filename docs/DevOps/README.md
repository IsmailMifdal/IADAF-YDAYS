# DevOps — Phase 2 : contre-audit, Hadolint, Trivy et quick wins

> Pôle DevOps, 9 décembre 2026. Branche `207-audit-docker-devops`, commit `c0c70d8`.
> Prolonge l'audit de phase 1 ([`docs/devops/audit/`](../devops/audit/README.md)), dont les 8 rapports sont conservés et annotés.

> ⚠️ **Casse des dossiers** : `docs/DevOps/` (ce dossier) et `docs/devops/` (phase 1) sont deux dossiers distincts sous Linux, mais **un seul** sous Windows et macOS. Avant tout commit, les fusionner ou renommer l'un d'eux. Les liens entre les deux devront alors être mis à jour.

> ⚠️ **Dépôt public** : ces rapports décrivent des faiblesses non encore corrigées. Leur publication relève du porteur du projet (`CONTRIBUTING.md` § 8, décision DEC-8 de la roadmap).

## Résultats en bref

| Indicateur | Valeur |
|---|---|
| Constats de phase 1 relus | 61 |
| Confirmés (phase 1 + nouveaux) | 63 sur 66 actifs |
| Reclassés | 14 (plus aucun P0) |
| Faux positifs | 1 (CI-13) |
| Doublons | 1 (CMP-11 → CMP-02) |
| Non vérifiables depuis le dépôt | 3 (SEC-05, SEC-06 ; CI-05 en partie) |
| Nouveaux constats | 7 (DOCK-13, CMP-12, CMP-13, CMP-14, CMP-15, CI-15, SEC-18) |
| Décompte final | 0 P0 · 6 P1 · 35 P2 · 25 P3 = **66** |
| Hadolint 2.14.0 | 0 erreur, 9 avertissements (DL3018 ×6, DL3008 ×2, DL3045 ×1) ; `front/DockerFile` : 0 |
| Trivy 0.74.0 — configuration | 1 HIGH (DS-0002, ai-service en root), 7 LOW (DS-0026) |
| Trivy 0.74.0 — secrets | 0 |
| Trivy 0.74.0 — images | 11 images scannées. Les 8 images du projet sont **antérieures à HEAD**. Constats majeurs : Caddy (1 CRITICAL, 40 HIGH) ; chromadb et pypdf toujours épinglés à HEAD |
| Documentation corrigée | `DOCKER.md`, `STARTUP-GUIDE.md`, `SECURITY.md`, `DEPLOYMENT.md`, `README.md` (20 corrections) |

## Documents

| Document | Contenu |
|---|---|
| [01-contre-audit.md](01-contre-audit.md) | Revue des 61 constats : confirmés, reclassés, faux positifs, doublons, nouveaux ; règles de classement |
| [02-hadolint-report.md](02-hadolint-report.md) | Résultats Hadolint par Dockerfile, règle, ligne, risque réel et correction |
| [03-trivy-report.md](03-trivy-report.md) | Trivy : configuration, secrets, images (référence, digest, date, sévérités, corrigeables) ; limites ; commandes |
| [04-documentation-review.md](04-documentation-review.md) | Corrections apportées à la documentation générale, incohérences signalées non corrigées, vérifications GitHub |
| [05-quick-wins.md](05-quick-wins.md) | 19 actions classées en Immédiat, Court terme et Plus tard ; top 3 pour le 14 janvier |
| [06-synthese-presentation.md](06-synthese-presentation.md) | Trame de présentation |
| [`reports/`](reports/) | Sorties structurées des outils (JSON), sans secret |

Mises à jour de la phase 1 : priorités annotées dans chaque rapport, décompte et historique dans le [README](../devops/audit/README.md), [roadmap v2](../devops/audit/07-roadmap-v1.md) (66 constats, 29 tickets, répartition par pôle, décisions du porteur).

## Contenu de `reports/`

| Fichier | Contenu |
|---|---|
| `hadolint/<service>_Dockerfile.json` | Sortie JSON brute de Hadolint, un fichier par Dockerfile |
| `trivy/config-dockerfiles.json` | `trivy config` sur les 7 `Dockerfile` |
| `trivy/config-front-DockerFile.json` | `trivy config` sur `front/DockerFile` (`--file-patterns`) |
| `trivy/secrets-repo-redacted.json` | Résultat du scan de secrets, réduit (sans `Match` ni `Code`) : 0 trouvaille |
| `trivy/images-summary.json` | Synthèse des 11 scans d'images (métadonnées, totaux, liste des CRITICAL et HIGH), générée à partir des JSON bruts, non versionnés car trop volumineux |

## Garanties de la mission

- Aucun commit, aucun push, aucun changement de branche.
- Aucun Dockerfile, fichier Compose, workflow, script ni fichier applicatif modifié. Seules la documentation et les rapports d'audit sont touchés.
- Le fichier `.env` local n'a jamais été lu. Les scans de dépôt portent sur un `git archive` du commit.
- Aucune valeur de secret dans les rapports. Les valeurs d'exemple (`.env.example`, export Keycloak) sont fictives et ne sont pas reproduites.
- Aucun build, aucun pull massif. Une seule image tirée, Caddy, en lecture.
- Aucune CVE inventée : tous les identifiants viennent des sorties Trivy versionnées dans `reports/`.
- Aucune exclusion ajoutée pour obtenir un résultat vert.

## Reproduire

Voir [02 § 1](02-hadolint-report.md#1-outil-et-méthode) et [03 § 6](03-trivy-report.md#6-reproduire).
