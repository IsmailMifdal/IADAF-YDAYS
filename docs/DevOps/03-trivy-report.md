# 03 — Rapport Trivy

> **Résultats réels**, obtenus le 9 décembre 2026 entre 10 h 40 et 10 h 49 UTC. Aucun CVE n'a été ajouté à la main : tous les identifiants viennent des sorties de Trivy ([`reports/trivy/`](reports/trivy/)).
> **À lire avant les chiffres** : les images du projet analysées sont des **constructions locales du 28 octobre 2026**, **antérieures** au commit audité `c0c70d8` (12 novembre 2026). Elles ne représentent **pas** l'état de HEAD. Les images de base n'ont pas été analysées séparément : ces résultats portent sur les images **finales** telles qu'elles existaient localement.

## 1. Outil, bases et méthode

| Élément | Valeur |
|---|---|
| Outil | Trivy **0.74.0** (même version que la CI) |
| Image | `aquasec/trivy:0.74.0@sha256:62b1e65e8869bc4b4c6aa4fa2b21595256c7c2f6018a9d9ad61caf87187c1969` (épinglée par digest) |
| Base de vulnérabilités | v2, mise à jour le 2026-12-09 07:28 UTC |
| Base Java | v1, mise à jour le 2026-12-09 01:01 UTC |
| Cache | Répertoire temporaire hors dépôt ; aucune donnée du dépôt n'a été envoyée à un service tiers |
| Sources analysées | Configuration et secrets : export `git archive c0c70d8` (fichiers versionnés uniquement, **sans le `.env` local**). Images : démon Docker local, sans pull ni build ; Caddy seulement, tiré du registre (une image, `linux/amd64`) |

### Ce qui n'a pas été fait, et pourquoi

| Non fait | Raison |
|---|---|
| Construire les images à HEAD | Build lourd (ai-service ≈ 3 Go), exclu sans validation préalable |
| Tirer les 8 images GHCR (`:latest` du 29/10 ou `:<sha>`) | Pull massif, exclu sans validation préalable ; les `latest` sont de toute façon antérieures à HEAD |
| Scanner les images de base seules (`eclipse-temurin`, `python:3.12-slim`, `node:24-alpine`) | Elles ne sont pas présentes localement (pull nécessaire) ; leurs résultats ne seraient pas ceux des images finales |
| Scanner les fichiers Compose | Trivy 0.74 ne reconnaît pas `docker-compose*.yml` comme type de configuration : 0 fichier détecté |
| Scanner les dépendances du dépôt (`fs` : `pom.xml`, `package-lock.json`, `requirements.txt`) | Le premier essai a échoué : Maven Central a répondu **HTTP 429** (limitation de débit). Le scan de secrets a été relancé avec `--offline-scan` ; l'analyse des dépendances n'a pas été rejouée |

## 2. Analyse de configuration (`trivy config`)

| Dockerfile | Succès | Échecs | Règle |
|---|---|---|---|
| `ai-service/Dockerfile` | 26 | 1 | **DS-0002 (HIGH)** — « Image user should not be 'root' » : aucune instruction `USER` |
| `api-gateway`, `discovery-service`, `user-service`, `demarches-service`, `document-service`, `analytics-service` | 26 chacun | 1 chacun | DS-0026 (LOW) — pas de `HEALTHCHECK` dans l'image |
| `front/DockerFile` | 26 | 1 | DS-0026 (LOW) |

- **DS-0002** confirme **DOCK-03**. L'impact est atténué : l'entrypoint passe à l'UID 10001 (`setpriv`) avant de lancer l'application. Mais la règle a raison sur le fond : tout ce qui précède `setpriv` s'exécute en root.
- **DS-0026** correspond à **DOCK-09** : les healthchecks existent, mais seulement dans Compose. Risque faible.
- **Piège relevé** : `front/DockerFile` (casse non standard) **n'est pas détecté** par `trivy config`. Il a fallu `--file-patterns 'dockerfile:DockerFile'`. Une future étape de CI devra en tenir compte (CI-06).

## 3. Recherche de secrets (`trivy fs --scanners secret`)

| Résultat | Détail |
|---|---|
| **0 secret détecté** dans les fichiers versionnés de `c0c70d8` | Règles par défaut de Trivy ; fichier `.env` absent de l'export |

Le fichier [`reports/trivy/secrets-repo-redacted.json`](reports/trivy/secrets-repo-redacted.json) est une version **réduite**, sans les champs `Match` et `Code`. Il n'y avait rien à masquer.

Ce résultat ne couvre pas les **valeurs d'exemple** que Trivy ne reconnaît pas comme des secrets : `AUTH_SECRET` dans `.env.example`, secret client et mots de passe de démonstration dans `docker/keycloak/realm-export.json`. Ces valeurs ont été revues à la main : elles sont **fictives** (SEC-08 et SEC-09 dans [01-contre-audit.md](01-contre-audit.md)). Elles ne sont reproduites dans aucun rapport.

## 4. Analyse des images (`trivy image --scanners vuln`)

Pour chaque cellule, le premier nombre est le total et la parenthèse le nombre **corrigeable** (une version corrigée existe).

### 4.1 Images du projet — constructions locales du 28/10/2026, antérieures à HEAD

| Image | ID (sha256, 12 car.) | Construite | Utilisateur | Base | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|---|---|---|---|
| `iadaf-ydays-frontend:latest` | `af20b073a25c` | 2026-10-28 | `node` | Alpine 3.24.2 | 2 (2) | 8 (8) | 17 (17) | 10 (10) |
| `iadaf-ydays-ai-service:latest` | `f307bb003d20` | 2026-10-28 | **root** (vide) | Debian 13.7 | 11 (9) | 491 (397) | 2 667 (2 142) | 1 330 (465) |
| `iadaf-ydays-api-gateway:latest` | `f37f285aa39b` | 2026-10-28 | `app` | Alpine 3.24.3 | 0 | 17 (17) | 30 (30) | 16 (16) |
| `iadaf-ydays-discovery-service:latest` | `2e4035d863a5` | 2026-10-28 | `app` | Alpine 3.24.3 | 0 | 18 (18) | 30 (30) | 16 (16) |
| `iadaf-ydays-user-service:latest` | `a39285986a84` | 2026-10-28 | `app` | Alpine 3.24.3 | 0 | 17 (17) | 30 (30) | 16 (16) |
| `iadaf-ydays-demarches-service:latest` | `59b4cece7aed` | 2026-10-28 | `app` | Alpine 3.24.3 | 0 | 17 (17) | 30 (30) | 16 (16) |
| `iadaf-ydays-document-service:latest` | `073621671fdc` | 2026-10-28 | `app` | Alpine 3.24.3 | 0 | 17 (17) | 30 (30) | 16 (16) |
| `iadaf-ydays-analytics-service:latest` | `fb928221973a` | 2026-10-28 | `app` | Alpine 3.24.3 | 0 | 17 (17) | 30 (30) | 16 (16) |

L'ai-service a en plus 27 vulnérabilités UNKNOWN, aucune corrigeable.

**Lecture par image, avec l'état à HEAD :**

- **frontend** : 2 CRITICAL (exécution de code à distance non authentifiée, `GHSA-2464-fhr4-w9xw` et `GHSA-673q-mjm6-r5xr`) et 1 HIGH, tous dans `next` 16.3.8. **Corrigé à HEAD** : `package-lock.json` verrouille `next` en **16.4.3** (commit `2e25d87`, 29/10), alors que le correctif est en 16.4.1. Les 7 HIGH restants sont des paquets Alpine (`busybox`, `libcrypto3`, `libssl3`, `ssl_client`), corrigés par `apk upgrade` à la prochaine construction.
- **ai-service** : les volumes viennent surtout de deux sources.
  - **`linux-libc-dev` : 333 CRITICAL et HIGH**, en-têtes du noyau. **Corrigé à HEAD** par ISM-115 (`3aba2cd`, 05/11) : l'image finale ne reçoit plus que `/usr/local`.
  - **Python : 6 CRITICAL et 39 HIGH.** Pillow 12.3.0 est **corrigé à HEAD** (13.0.0, `f3e7328`). Restent à HEAD :
    - `chromadb==0.5.0` : 1 CRITICAL et 2 HIGH, **sans version corrigée** ;
    - `pypdf==6.21.2` : 7 HIGH de déni de service, corrigés en 6.21.3 et 6.21.4 (l'image locale embarquait 6.19.0) ;
    - les dépendances transitives non épinglées `filelock`, `oauthlib` et `dnspython` (1 HIGH chacune) : leur version à HEAD dépend du jour du build (DOCK-05).

  → nouveau constat **SEC-18**.
- **6 services Java** : **aucune CRITICAL**. 17 HIGH Alpine identiques sur les 6 images, tous corrigeables (`busybox`, `openssl`/`libssl3`/`libcrypto3`, `libexpat`, `sqlite-libs`, `libfontenc`, apportés par l'image JRE). Il faut y ajouter 1 HIGH `guava` 33.0.0 dans le seul discovery-service (dépendance transitive d'Eureka, corrigée en 33.7.2). Côté Java, seules 2 MEDIUM par image. Une reconstruction avec `apk upgrade` corrige les paquets Alpine ; Guava est à vérifier à HEAD (`mvn dependency:tree`).

### 4.2 Images tierces, utilisées telles quelles (sans reconstruction)

| Image | Digest du dépôt (12 car.) | Créée | Utilisateur | Usage | CRITICAL | HIGH | MEDIUM | LOW |
|---|---|---|---|---|---|---|---|---|
| `caddy:2.11.4-alpine` (distante, amd64) | `6aeddd44c307` | 2026-09-17 | **root** | **Production, exposée à Internet** | 1 (1) | 40 (39) | 45 (43) | 60 (60) |
| `postgres:16-alpine` (locale) | `0cefaabd882e` | 2026-10-21 | root → `postgres` | Toutes | 1 (1) | 58 (58) | 52 (52) | 16 (16) |
| `axllent/mailpit:v1.31.3` (locale) | `ed9b00c609e7` | 2026-09-27 | root | Développement uniquement | 0 | 16 (16) | 26 (26) | 11 (11) |

- **Caddy** :
  - la CRITICAL est dans `brotli-libs` (écriture hors limites dans le décodeur Brotli), un paquet système. Le binaire `caddy`, compilé en Go, n'utilise pas cette bibliothèque : l'exposition passe plutôt par d'autres outils du conteneur ;
  - **28 HIGH portent sur le binaire `caddy`** (stdlib Go 1.26.3 ×15, `golang.org/x/net` ×4, `grpc` ×3, `x/text` ×2, `x/crypto`, `go-jose` v3 et v4, `klauspost/compress`). La stdlib et `x/net` comprennent la pile HTTP et TLS ;
  - le tag `2.11.4` ne reçoit plus de mises à jour : **2.11.9** est publiée depuis le 13/11/2026.

  → nouveau constat **CMP-15 (P1)**. L'exploitabilité de chaque CVE dans la configuration du projet n'a **pas** été démontrée.
- **PostgreSQL** :
  - la CRITICAL (`CVE-2025-68121`, validation de certificat TLS à la reprise de session) et 25 HIGH sont dans la stdlib Go de `gosu`. Cet utilitaire ne sert qu'à changer d'utilisateur au démarrage : il ne fait aucun appel réseau. Risque **très faible** ;
  - les 33 HIGH Alpine (`krb5-libs` ×16, `libxml2`, `libxslt`, `openssl`, `busybox`) sont corrigés dans une version plus récente du tag `16-alpine`. La copie locale date du 21/10, et un `docker compose pull` la rafraîchit en production, faute de digest (DOCK-01).

  Base non exposée : risque faible.
- **Mailpit** : développement uniquement, jamais déployé. Informatif.

### 4.3 Ce que ces résultats ne disent pas

- Ils ne disent **pas** ce que la CI publierait aujourd'hui. Une construction à HEAD appliquerait `apk upgrade` / `apt-get upgrade`, Next 16.4.3, Pillow 13.0.0 et ISM-115 : la plupart des chiffres de 4.1 tomberaient. Restent **à HEAD**, d'après les fichiers de dépendances : chromadb, pypdf et, potentiellement, les transitives Python et Guava.
- Une CVE listée n'est pas une CVE exploitable. Trivy détecte une **version** de paquet ; il ne vérifie pas que le code vulnérable est appelé (exemples : `brotli-libs` dans Caddy, `gosu` dans PostgreSQL).
- La CI bloque seulement les CRITICAL **corrigeables** des 8 images construites (`--ignore-unfixed`). Elle ne voit donc :
  - **ni** la CRITICAL sans correctif de chromadb ;
  - **ni** les images tierces (Caddy, PostgreSQL) ;
  - **ni** les images déjà publiées quand une nouvelle CVE sort (CI-01).

## 5. Recommandations

| # | Recommandation | Constat |
|---|---|---|
| 1 | Monter Caddy en 2.11.9 (ou dernier correctif), épinglé par digest | CMP-15, DOCK-01 |
| 2 | Monter `pypdf` en ≥ 6.21.4 ; documenter l'applicabilité de la CVE chromadb (mode embarqué) et suivre sa correction | SEC-18 |
| 3 | Reconstruire, puis rescanner les 8 images à HEAD, avant la démonstration et avant la mise en production | CI-01 |
| 4 | Ajouter au workflow un scan des images tierces (Caddy, PostgreSQL), et un scan planifié hebdomadaire des images publiées | CI-01, CMP-15 |
| 5 | Verrouiller les dépendances Python (`pip-compile --generate-hashes`) | DOCK-05, SEC-18 |
| 6 | Rejouer `trivy fs` (dépendances du dépôt) quand Maven Central ne limite plus le débit | — |

## 6. Reproduire

```bash
S=$(mktemp -d)
T="aquasec/trivy:0.74.0@sha256:62b1e65e8869bc4b4c6aa4fa2b21595256c7c2f6018a9d9ad61caf87187c1969"
mkdir -p "$S/src" && git archive c0c70d8 | tar -x -C "$S/src"   # fichiers versionnés seulement, sans .env

# Configuration (les Dockerfiles ; DockerFile du front à part)
docker run --rm -v "$S/src:/src:ro" -v "$S/cache:/root/.cache/trivy" $T config --quiet --format json /src
docker run --rm -v "$S/src:/src:ro" -v "$S/cache:/root/.cache/trivy" $T config --quiet --format json \
  --file-patterns 'dockerfile:DockerFile' /src/front

# Secrets (hors ligne : n'interroge pas Maven Central)
docker run --rm -v "$S/src:/src:ro" -v "$S/cache:/root/.cache/trivy" $T fs --quiet --scanners secret \
  --offline-scan --format json /src

# Une image locale (aucun pull)
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$S/cache:/root/.cache/trivy" $T image \
  --quiet --scanners vuln --image-src docker --format json iadaf-ydays-api-gateway:latest

# Caddy, image distante
docker run --rm -v "$S/cache:/root/.cache/trivy" $T image --quiet --scanners vuln --image-src remote \
  --platform linux/amd64 --format json caddy:2.11.4-alpine
```

Sorties : [`reports/trivy/config-dockerfiles.json`](reports/trivy/config-dockerfiles.json), [`config-front-DockerFile.json`](reports/trivy/config-front-DockerFile.json), [`secrets-repo-redacted.json`](reports/trivy/secrets-repo-redacted.json), et [`images-summary.json`](reports/trivy/images-summary.json). Ce dernier est une synthèse par image : métadonnées, totaux par sévérité, corrigeables et non corrigeables, liste des CRITICAL et HIGH. Les JSON bruts complets (jusqu'à 18 Mo pour l'ai-service) ne sont pas versionnés.
