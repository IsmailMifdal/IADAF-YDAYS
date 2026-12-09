# 05 — Quick wins

> Actions à fort rapport impact/effort, tirées du contre-audit, de Hadolint et de Trivy (9 décembre 2026, commit `c0c70d8`).
> **Aucune n'a été appliquée** : cette mission ne modifie ni Dockerfile, ni Compose, ni workflow. Chaque action passe par le circuit habituel : tâche Linear, branche depuis `dev_v1`, PR approuvée par un membre de l'équipe puis par le porteur (`CONTRIBUTING.md`).
>
> Difficulté : **Très faible** (< 30 min), **Faible** (< ½ j), **Moyenne** (1 à 3 j). Impact : effet sur le risque réel, pas sur le nombre d'alertes.

## Immédiat — moins d'une demi-journée, sans décision d'architecture

| ID | Action | Risque traité | Difficulté | Impact | Fichiers concernés | Validation |
|---|---|---|---|---|---|---|
| QW-01 | Monter Caddy de `2.11.4-alpine` à `2.11.9-alpine` (ou au dernier correctif), épinglé par digest, **dans les 3 fichiers à la fois** | CMP-15 : 1 CRITICAL, 40 HIGH dans l'image du seul conteneur exposé à Internet | Très faible | **Élevé** | `docker-compose.prod.yml#L37`, `.github/workflows/ci.yml#L129` et `#L133`, `deploy/caddy.d/staging.caddy.example#L5` | `trivy image` sur la nouvelle image : 0 CRITICAL, HIGH en baisse ; job CI « Deployment files » vert (`caddy validate`) ; certificat et smoke test OK en recette |
| QW-02 | Monter `pypdf` de 6.21.2 à ≥ 6.21.4 | SEC-18 : 7 HIGH de déni de service sur la lecture des PDF déposés | Très faible | Moyen | `ai-service/requirements.txt#L16` | `pytest -q` vert (tests de l'analyseur) ; Trivy sur l'image reconstruite : plus de HIGH `pypdf` |
| QW-03 | Ajouter `WORKDIR /build` avant `COPY requirements.txt .` | DOCK-13 (Hadolint DL3045) | Très faible | Faible | `ai-service/Dockerfile#L15` | Hadolint : DL3045 disparu ; build de l'image OK |
| QW-04 | Ajouter les 8 jobs « Image … » aux contrôles requis de `dev_v1`, `develop` et `main` | CI-15 : une PR peut être fusionnée avec un scan Trivy en échec | Très faible (**droit admin, porteur**) | **Élevé** | Réglages GitHub (aucun fichier) | `gh api repos/{owner}/{repo}/branches/main/protection/required_status_checks` liste les jobs « Image » ; une PR avec une image en échec n'est plus fusionnable |
| QW-05 | Exécuter `psql` de `db-provision` en utilisateur `postgres` (`user: postgres`) | CMP-13 : `psql` en root | Très faible | Faible | `docker-compose.yml#L55-L72` | `docker compose up -d --build --wait` OK ; tests E2E de cloisonnement PostgreSQL verts |
| QW-06 | Supprimer l'export Keycloak inutilisé | SEC-08 (hygiène, mots de passe de démonstration versionnés) | Très faible | Faible | `docker/keycloak/realm-export.json` ; mention dans `SECURITY.md` | `git grep -i keycloak` ne renvoie que l'historique ; CI verte |
| QW-07 | ✅ **Fait (non commité)** : documentation alignée sur le code | ARCH-01, ARCH-02 | — | Moyen | `DOCKER.md`, `SECURITY.md`, `DEPLOYMENT.md`, `README.md`, `STARTUP-GUIDE.md` | Relecture : [04-documentation-review.md](04-documentation-review.md) |

## Court terme — 1 à 3 jours, avant la V1

| ID | Action | Risque traité | Difficulté | Impact | Fichiers concernés | Validation |
|---|---|---|---|---|---|---|
| QW-08 | Reconstruire les 8 images à HEAD et les rescanner avec Trivy 0.74.0 ; consigner les résultats | CI-01 : les résultats actuels portent sur des images du 28/10 | Faible | **Élevé** (preuve) | Aucun (commandes de [03 § 6](03-trivy-report.md#6-reproduire)) | Tableau « image à HEAD » complété dans [03-trivy-report.md](03-trivy-report.md) |
| QW-09 | Caddy sans root : `user:` non-root, `cap_drop: [ALL]`, `cap_add: [NET_BIND_SERVICE]`, `no-new-privileges` | CMP-12, CMP-01 (surface exposée) | Moyenne (droits des volumes `caddy_data` et `caddy_config`) | **Élevé** | `docker-compose.prod.yml#L36-L59` | `docker inspect` : utilisateur non-root, `CapDrop=[ALL]` ; HTTPS et renouvellement ACME OK en recette ; smoke test 14/14 |
| QW-10 | Ancre `x-hardening` (`no-new-privileges`, `cap_drop: [ALL]`) sur les services applicatifs | CMP-01 | Moyenne | Élevé | `docker-compose.yml`, `docker-compose.prod.yml` | `docker compose up --wait` OK ; E2E vert ; `docker inspect` |
| QW-11 | Healthcheck réel de l'ai-service : PostgreSQL et ChromaDB ; LLM exclu (mode dégradé voulu) | CMP-14 | Faible | Moyen | `ai-service/app/api/routes/health.py`, tests | `pytest` : health en erreur quand la base est coupée ; `docker compose up --wait` OK |
| QW-12 | Job Hadolint en CI, image épinglée par digest, `front/DockerFile` listé explicitement, **sans exclusion globale** | CI-06 | Faible | Moyen | `.github/workflows/ci.yml` | Job vert ; un Dockerfile avec `FROM x:latest` le fait échouer |
| QW-13 | Scanner aussi Caddy et PostgreSQL en CI ; scan Trivy planifié (hebdomadaire) des images publiées | CI-01, CMP-15 | Faible | Moyen | `.github/workflows/ci.yml` ou nouveau workflow planifié | Exécution planifiée visible ; résultats archivés ou en SARIF |
| QW-14 | Retirer `token=` des logs d'accès Caddy (filtre de champ `request>uri`) | SEC-07 | Faible | Moyen | `deploy/Caddyfile` | Parcours de réinitialisation en recette ; `grep token= ` dans les logs Caddy : 0 |

## Plus tard — après la V1, ou après un arbitrage

| ID | Action | Risque traité | Difficulté | Impact | Fichiers concernés | Validation |
|---|---|---|---|---|---|---|
| QW-15 | Épingler toutes les images de base et tierces par digest ; Dependabot (Docker, Actions, Maven, pip, npm) pour les tenir à jour | DOCK-01, CI-08, CI-09 | Moyenne | Moyen | 8 Dockerfiles, 3 fichiers Compose, workflows, `.github/dependabot.yml` | Aucun `FROM` ni `image:` sans `@sha256` ; PR Dependabot reçues |
| QW-16 | Verrou Python avec hashes (`pip-compile --generate-hashes`), `pip install --require-hashes` | DOCK-05, SEC-18 (transitives) | Moyenne | Moyen | `ai-service/requirements*.txt`, `ai-service/Dockerfile` | Build reproductible ; Trivy stable d'un build à l'autre |
| QW-17 | ai-service avec `USER app` dans l'image (droits des volumes gérés autrement que par `chown` au démarrage) | DOCK-03 (Trivy DS-0002) | Moyenne | Moyen | `ai-service/Dockerfile`, `ai-service/docker-entrypoint.sh`, Compose | Trivy config : DS-0002 disparu ; volumes accessibles ; E2E vert |
| QW-18 | SBOM et attestation de provenance à la publication (`provenance`, `sbom` de `docker/build-push-action`, ou `actions/attest-build-provenance`) | CI-02 | Moyenne | Moyen | `.github/workflows/ci.yml` | `gh attestation verify` OK sur une image publiée |
| QW-19 | Statuer sur les CVE chromadb (note d'applicabilité au mode embarqué, ou montée de version) | SEC-18 | Moyenne | Moyen | `ai-service/requirements.txt`, note dans `SECURITY.md` | Décision tracée ; Trivy `.trivyignore` justifié et daté si accepté |

## Top 3 pour la présentation du 14 janvier 2027

Critères : risque réel traité, démontrable devant le jury par un avant/après mesuré, réalisable en moins d'une journée.

| # | Quick win | Pourquoi | Démonstration |
|---|---|---|---|
| 1 | **QW-01 — Caddy à jour, épinglé par digest** | Seul conteneur exposé à Internet ; correction d'une ligne par fichier | Trivy avant et après : 1 CRITICAL et 40 HIGH aujourd'hui (`caddy:2.11.4-alpine`), contre le résultat de la nouvelle image |
| 2 | **QW-04 — Scan Trivy obligatoire pour fusionner** | Le contrôle existe déjà ; le rendre bloquant ferme le contournement par fusion | Capture d'une PR bloquée par un job « Image » en échec ; sortie `gh api` des contrôles requis |
| 3 | **QW-02 + QW-08 — pypdf à jour, puis images reconstruites et rescannées à HEAD** | Ferme les dernières vulnérabilités corrigeables connues de l'ai-service ; remplace des résultats de démonstration par des résultats à HEAD | Tableau Trivy « 28/10 → HEAD » par image ; le reste justifié (chromadb sans correctif) |

Juste derrière : QW-03 (Hadolint, une ligne), QW-12 (Hadolint en CI) et QW-09 (Caddy sans root), à préparer en recette.
