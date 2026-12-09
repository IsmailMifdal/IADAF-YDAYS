# 02 — Audit des Dockerfiles

> Branche `207-audit-docker-devops`, commit `c0c70d8`. Analyse statique, sans aucun build.
> **Taille des images, nombre de couches et résultats Trivy ou Hadolint : inconnus.** Aucun build ni scan n'a été exécuté pendant cet audit. Les commandes pour les obtenir figurent au § 6.
>
> *Mise à jour phase 2 : ces résultats sont désormais connus, voir la fin du § 6 et `docs/DevOps/`.*
> Le choix Alpine, Debian Slim ou Distroless n'est pas jugé ici : il fera l'objet du benchmark.

## 1. Inventaire

| # | Fichier | Contexte de build (Compose / CI) | `.dockerignore` effectif |
|---|---|---|---|
| D1 | [`discovery-service/Dockerfile`](../../../discovery-service/Dockerfile) | `.` (racine) | [`/.dockerignore`](../../../.dockerignore) |
| D2 | [`api-gateway/Dockerfile`](../../../api-gateway/Dockerfile) | `.` | `/.dockerignore` |
| D3 | [`user-service/Dockerfile`](../../../user-service/Dockerfile) | `.` | `/.dockerignore` |
| D4 | [`demarches-service/Dockerfile`](../../../demarches-service/Dockerfile) | `.` | `/.dockerignore` |
| D5 | [`document-service/Dockerfile`](../../../document-service/Dockerfile) | `.` | `/.dockerignore` |
| D6 | [`analytics-service/Dockerfile`](../../../analytics-service/Dockerfile) | `.` | `/.dockerignore` |
| D7 | [`ai-service/Dockerfile`](../../../ai-service/Dockerfile) | `ai-service/` | [`ai-service/.dockerignore`](../../../ai-service/.dockerignore) |
| D8 | [`front/DockerFile`](../../../front/DockerFile) (casse non standard `DockerFile`) | `front/` | [`front/.dockerignore`](../../../front/.dockerignore) |

Images tierces utilisées sans Dockerfile : `postgres:16-alpine`, `caddy:2.11.4-alpine`, `axllent/mailpit:v1.31.3` (Compose) ; `aquasec/trivy:0.74.0`, `koalaman/shellcheck:v0.11.0` (CI).

## 2. Tableau comparatif

| Critère | D1–D6 (Java, identiques au module près) | D7 ai-service | D8 frontend |
|---|---|---|---|
| Image build | `maven:3.9-eclipse-temurin-17-alpine` | `python:3.12-slim` | `node:24.21.0-alpine3.24` |
| Image runtime | `eclipse-temurin:17-jre-alpine` | `python:3.12-slim` | `node:24.21.0-alpine3.24` |
| Distribution | Alpine (musl) | Debian (glibc), version selon le tag | Alpine 3.24 |
| Épinglage | Tag flottant (mineure ou majeure) | Tag flottant (mineure Python) | Version exacte, **sans digest** |
| Digest SHA-256 | ❌ | ❌ | ❌ |
| Multi-stage | ✅ 2 étapes | ✅ 2 étapes | ✅ 2 étapes |
| Compilateur dans le runtime | ❌ (JRE seul) ✅ | ❌ (`build-essential` reste dans l'étape build) ✅ | ❌ ✅ |
| Gestionnaire de paquets runtime | `apk` présent | `apt` présent | `apk` présent ; npm, corepack et yarn **retirés** ✅ |
| Paquets ajoutés au runtime | `curl` | `curl` | — |
| Mise à jour OS au build | `apk upgrade` | `apt-get upgrade -y` | `apk upgrade` |
| Utilisateur | `app` (système, non-root) ✅ | **root au démarrage**, puis `setpriv` vers `app` (uid 10001) | `node` (uid 1000) ✅ |
| `USER` dans le Dockerfile | ✅ | ❌ | ✅ |
| `ENTRYPOINT`/`CMD` forme exec | ✅ `java -jar` | ✅ entrypoint shell + `exec` | ✅ `node server.js` |
| `HEALTHCHECK` dans l'image | ❌ (défini dans Compose) | ✅ (et aussi dans Compose) | ❌ (défini dans Compose) |
| Cache BuildKit | ✅ `--mount=type=cache` sur `~/.m2` | ✅ cache pip | ❌ (cache GHA côté CI seulement) |
| Ordre des couches | POM parent, puis POM du module, puis sources ✅ | torch, puis requirements, puis code ✅ | `package*.json`, `npm ci`, puis sources ✅ |
| Labels OCI | ❌ | ❌ | ❌ |
| Secrets au build | Aucun ✅ | Aucun ✅ | Aucun (placeholders CI hors Dockerfile) ✅ |
| Tests au build | `-DskipTests` (tests exécutés dans le job CI `java`) | — | — |

## 3. Analyse individuelle

### D1 à D6 — Services Java (Spring Boot 4, Java 17)

Les six fichiers sont identiques, au nom du module près (`user-service` copie en plus `lombok.config`). Exemple : [`api-gateway/Dockerfile`](../../../api-gateway/Dockerfile).

- **L5** `FROM maven:3.9-eclipse-temurin-17-alpine AS build` : tag flottant (Maven 3.9.x, Temurin 17.x, Alpine x).
- **L9-L10** : copie et installation du POM parent (`install -N`), mises en cache. ✅
- **L10, L17** `mvn -B -q -U …` : `-U` force la vérification des mises à jour à chaque build (sans effet utile hors SNAPSHOT) ; `-q` masque les journaux de résolution, utiles en cas d'incident de supply chain.
- **L17** `-DskipTests` : acceptable, car les tests tournent dans le job `java` qui conditionne la construction des images ([`ci.yml#L141`](../../../.github/workflows/ci.yml#L141)). ✅
- **L20** `FROM eclipse-temurin:17-jre-alpine` : runtime JRE seul, sans JDK ni Maven. ✅ Tag flottant.
- **L22** `COPY --from=build …/target/*.jar app.jar` : fichier appartenant à root, en lecture seule pour `app`. C'est le comportement souhaité : le service ne peut pas réécrire son binaire. ✅
- **L25-L27** `apk upgrade` + `apk add curl` + création de l'utilisateur dans une seule couche. ✅ `curl` sert uniquement au healthcheck.
- **L28** `USER app` ✅. **L30** `ENTRYPOINT ["java","-jar","app.jar"]` : forme exec, Java en PID 1, signaux transmis. ✅ Pas de `-XX:MaxRAMPercentage` dans l'image (il est injecté par `docker-compose.prod.yml#L29`, mais pas en développement).
- Contexte `.` : le `.dockerignore` racine exclut `front/`, `ai-service/`, `docker/`, `tests/`, `**/.env` et `**/target`. ✅ Les dossiers `deploy/`, `docs/` et `.github/` sont envoyés au démon, mais jamais copiés.

### D7 — ai-service

[`ai-service/Dockerfile`](../../../ai-service/Dockerfile)

- **L4** `python:3.12-slim AS build` + **L6-L8** `build-essential` : compilateurs confinés à l'étape build. ✅ Choix documenté (Trivy, `linux-libc-dev`).
- **L12-L13** `torch==2.14.1` depuis l'index CPU : version épinglée, évite environ 6 Go de CUDA. ✅
- **L16-L17** `pip install -r requirements.txt` : dépendances directes épinglées sauf `pydantic-settings>=2.4.0` et `numpy<2.0`. Les dépendances transitives ne sont pas verrouillées et il n'y a pas de `--require-hashes` (DOCK-05).
- **L25-L27** `apt-get upgrade -y` + `curl` dans le runtime.
- **L31** `COPY --from=build /usr/local /usr/local` : copie tout Python et tous les paquets, y compris `pip` et `setuptools`. Méthode simple et correcte, mais image probablement volumineuse (torch, sentence-transformers, chromadb, onnxruntime). **Taille non mesurée.**
- **L33** `COPY . .` : copie `tests/`, `pytest.ini`, `requirements-dev.txt`, `alembic/` (nécessaire), le fichier vide `int` et tout fichier `.env.*` autre que `.env` et `.env.example` (DOCK-04).
- **L38-L42** : utilisateur `app` uid 10001, `chown -R app:app /app` (le code devient modifiable par le processus applicatif), normalisation CRLF de l'entrypoint. ✅ Bonne attention à la portabilité Windows.
- **Pas d'instruction `USER`** : le conteneur démarre en root ; [`docker-entrypoint.sh`](../../../ai-service/docker-entrypoint.sh) fait `chown -R` sur les volumes **à chaque démarrage**, puis `setpriv --reuid=app`. Le privilège est bien abandonné avant `uvicorn` ✅, mais (a) `docker exec` ouvre un shell root par défaut, (b) un `--entrypoint` ou un `command:` qui contourne le script fait tourner le service en root, (c) le `chown -R` sur environ 450 Mo de modèles rallonge chaque démarrage (DOCK-03).
- **L46-L47** `HEALTHCHECK`, redondant avec Compose (Compose l'emporte). Sans gravité.
- **L50-L51** : entrypoint et CMD en forme exec ; `uvicorn` sans `--proxy-headers` et sans `--workers` (un seul processus). Point fonctionnel, hors périmètre.

### D8 — frontend

[`front/DockerFile`](../../../front/DockerFile)

- **L2, L10** `node:24.21.0-alpine3.24` : version exacte et Alpine épinglée ✅, sans digest.
- **L5** `RUN npm ci` : installation reproductible depuis `package-lock.json` ✅, mais **les scripts `postinstall` des dépendances s'exécutent** (DOCK-06).
- **L6** `COPY . .` avec un `.dockerignore` qui exclut `node_modules`, `.next`, `.git` et `.env*`. ✅
- **L7** `ENV NEXT_PUBLIC_API_GATEWAY_URL=http://api-gateway:8080` : variable préfixée `NEXT_PUBLIC_`, donc inlinée dans tout bundle client qui la lirait. Elle n'est utilisée que dans `lib/aiService.ts` (côté serveur). Fuite d'information nulle aujourd'hui, mais piège à terme (DOCK-12).
- **L8** `npm run build` sans `NEXT_TELEMETRY_DISABLED=1` : la télémétrie Next.js est active pendant le build (CI comprise).
- **L16-L19** `apk upgrade` + suppression de npm, corepack et yarn ✅ (réduit la surface et le bruit des scanners).
- **L22-L25** sortie `standalone` + `static` + `public`, `--chown=node:node` ✅. Le serveur peut écrire dans ses propres fichiers (nécessaire pour `.next/cache`) : à combiner avec `read_only` + `tmpfs` côté Compose (CMP-01).
- **L26** `USER node` ✅. **L31** `HOSTNAME=0.0.0.0` (correctif documenté) ✅. **L35** forme exec ✅.

## 4. Bonnes pratiques déjà en place (Déjà traité)

- Multi-stage sur les 8 images ; aucun compilateur, JDK, Maven ou npm dans les images finales.
- Utilisateur non-root explicite pour 7 images sur 8 ; l'ai-service rétrograde ses privilèges avant de lancer l'application.
- Cache BuildKit (Maven, pip) et ordre des couches optimisé.
- Formes exec pour `ENTRYPOINT`/`CMD` (signaux et arrêt propre).
- Aucun secret passé en `ARG` ou `ENV` dans les Dockerfiles ; `.env*` exclus des contextes.
- Correctifs OS appliqués au build et versions sensibles épinglées (torch, setuptools, Pillow, pypdf ; Tomcat, BouncyCastle et Jackson dans le `pom.xml`).
- Scan Trivy bloquant (CRITICAL corrigeable) sur chaque image avant publication (voir 04).

## 5. Constats

| ID | Priorité | Composant | Problème | Preuve | Impact | Recommandation | Statut CSV |
|---|---|---|---|---|---|---|---|
| DOCK-01 | P2 | Toutes images | Images de base non épinglées par digest ; tags flottants pour Java (`maven:3.9-…`, `17-jre-alpine`), Python (`3.12-slim`) et PostgreSQL (`16-alpine`) | [`api-gateway/Dockerfile#L5`](../../../api-gateway/Dockerfile#L5), [`#L20`](../../../api-gateway/Dockerfile#L20), [`ai-service/Dockerfile#L4`](../../../ai-service/Dockerfile#L4), [`#L19`](../../../ai-service/Dockerfile#L19), [`front/DockerFile#L2`](../../../front/DockerFile#L2), [`docker-compose.yml#L28`](../../../docker-compose.yml#L28) | Builds non reproductibles : deux builds du même commit peuvent différer ; une image amont compromise ou cassée entre sans revue | Épingler `image:tag@sha256:…` ; mises à jour par Dependabot/Renovate (écosystème `docker`) avec PR et CI | Aucun CSV disponible |
| DOCK-02 | P3 | Toutes images | `apk upgrade` / `apt-get upgrade` au build : bon pour la sécurité, mais rend le contenu dépendant de la date du build | [`api-gateway/Dockerfile#L25`](../../../api-gateway/Dockerfile#L25), [`ai-service/Dockerfile#L25`](../../../ai-service/Dockerfile#L25), [`front/DockerFile#L16`](../../../front/DockerFile#L16) | Reproductibilité ; diff difficile entre deux images | Conserver tant que les bases ne sont pas épinglées ; une fois DOCK-01 traité, préférer des bases à jour et reconstruites régulièrement (build planifié) | Aucun CSV disponible |
| DOCK-03 | P2 | ai-service | Aucune instruction `USER` : démarrage en root, `chown -R` des volumes à chaque démarrage, puis `setpriv` | [`ai-service/Dockerfile#L35-L51`](../../../ai-service/Dockerfile#L35-L51), [`docker-entrypoint.sh#L9-L16`](../../../ai-service/docker-entrypoint.sh#L9-L16) | Phase root inutile en régime établi ; `docker exec` en root ; démarrages rallongés ; contradiction avec `SECURITY.md` (ARCH-02) | Migration unique des droits des volumes (job ponctuel ou script d'exploitation), puis `USER app` dans l'image ; ajouter `no-new-privileges` et `cap_drop` (CMP-01) | Aucun CSV disponible |
| DOCK-04 | ~~P2~~ **P3** | ai-service | `COPY . .` copie `tests/`, `pytest.ini`, `requirements-dev.txt`, `int` ; le `.dockerignore` n'exclut que `.env` et `.env.example` (pas `.env.local`, `.env.prod`…) | [`ai-service/Dockerfile#L33`](../../../ai-service/Dockerfile#L33), [`ai-service/.dockerignore#L6-L7`](../../../ai-service/.dockerignore#L6-L7) | Image plus lourde ; risque qu'un fichier de secrets local finisse dans une image publiée sur GHCR | Copier explicitement `app/`, `alembic/`, `alembic.ini` et l'entrypoint ; ajouter `.env*`, `tests/`, `*.ini` de test au `.dockerignore` | Aucun CSV disponible |
| DOCK-05 | P2 | ai-service | Dépendances Python non verrouillées : `pydantic-settings>=2.4.0`, `numpy<2.0`, dépendances transitives libres, pas de hash | [`ai-service/requirements.txt`](../../../ai-service/requirements.txt) | Builds non reproductibles ; une version transitive compromise ou cassée entre sans revue | Générer un lock (`pip-compile --generate-hashes` ou `uv pip compile`) et installer avec `--require-hashes` | Aucun CSV disponible |
| DOCK-06 | P2 | frontend | `npm ci` exécute les scripts de cycle de vie des dépendances ; télémétrie Next.js non désactivée | [`front/DockerFile#L5`](../../../front/DockerFile#L5), [`#L8`](../../../front/DockerFile#L8) | Un paquet npm compromis exécute du code dans le build (et dans le runner CI) | Évaluer `npm ci --ignore-scripts` (puis `npm rebuild` ciblé si un paquet natif l'exige) ; `ENV NEXT_TELEMETRY_DISABLED=1` | Aucun CSV disponible |
| DOCK-07 | P2 | ai-service | Image probablement très volumineuse (torch CPU, sentence-transformers, chromadb, copie de tout `/usr/local`) ; **taille non mesurée** | [`ai-service/Dockerfile#L12-L17`](../../../ai-service/Dockerfile#L12-L17), [`#L31`](../../../ai-service/Dockerfile#L31) | Pull lent au déploiement, scans plus longs, plus de CVE potentielles, disque du VPS | Mesurer (`docker image ls`, `dive`) ; à traiter dans le benchmark des images | Aucun CSV disponible |
| DOCK-08 | P3 | Java, ai-service | `curl` installé dans le runtime uniquement pour le healthcheck | [`api-gateway/Dockerfile#L26`](../../../api-gateway/Dockerfile#L26), [`ai-service/Dockerfile#L26`](../../../ai-service/Dockerfile#L26) | Outil d'exfiltration disponible après compromission ; CVE curl à suivre | Sur Alpine : `wget` de busybox (déjà présent) ; sinon un healthcheck applicatif (petit binaire ou script Python) | Aucun CSV disponible |
| DOCK-09 | P3 | Java, frontend | Pas de `HEALTHCHECK` dans les images (défini seulement dans Compose) | [`api-gateway/Dockerfile`](../../../api-gateway/Dockerfile), [`front/DockerFile`](../../../front/DockerFile) | Une image lancée hors Compose n'a pas de sonde | Acceptable tant que Compose est l'unique orchestrateur ; sinon ajouter `HEALTHCHECK` | Aucun CSV disponible |
| DOCK-10 | P3 | Toutes images | Aucun label OCI (`org.opencontainers.image.source`, `revision`, `version`, `created`, `licenses`) | Les 8 Dockerfiles | Traçabilité image ↔ commit plus difficile (GHCR, Trivy, audit) | `docker/metadata-action` en CI ou `LABEL` + `ARG` de révision | Aucun CSV disponible |
| DOCK-11 | P3 | Java | `mvn -U -q` : mises à jour forcées et journaux masqués | [`api-gateway/Dockerfile#L10`](../../../api-gateway/Dockerfile#L10), [`#L17`](../../../api-gateway/Dockerfile#L17) | Diagnostic difficile d'un problème de résolution | Retirer `-U` (pas de SNAPSHOT externe) ; remplacer `-q` par `-ntp` | Aucun CSV disponible |
| DOCK-12 | P3 | frontend | `NEXT_PUBLIC_API_GATEWAY_URL` (URL interne) définie au build sous un préfixe exposable au client | [`front/DockerFile#L7`](../../../front/DockerFile#L7), [`front/src/app/lib/aiService.ts#L15`](../../../front/src/app/lib/aiService.ts#L15) | Divulgation de topologie si un composant client la lit un jour | Renommer en variable serveur (`API_GATEWAY_URL`, déjà fournie par Compose) | Aucun CSV disponible |

## 6. Commandes proposées (non exécutées)

À lancer sur un poste de développement ou un runner CI, **jamais sur le serveur de production** :

```bash
# Lint des Dockerfiles
docker run --rm -i hadolint/hadolint < api-gateway/Dockerfile
docker run --rm -i hadolint/hadolint < ai-service/Dockerfile
docker run --rm -i hadolint/hadolint < front/DockerFile

# Taille et couches (après build local)
docker compose build
docker image ls --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep iadaf
docker history --no-trunc <image>

# Scan de vulnérabilités, de configuration et de secrets d'une image locale
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.74.0 \
  image --scanners vuln,secret,misconfig <image>

# Scan de configuration des Dockerfiles et du Compose (sans build)
docker run --rm -v "$PWD:/src" aquasec/trivy:0.74.0 config /src
```

Résultats de ces commandes : **inconnus à la date de l'audit**.

> **Phase 2** : Hadolint et Trivy ont été exécutés depuis (images épinglées par digest) — résultats dans [`docs/DevOps/02-hadolint-report.md`](../../DevOps/02-hadolint-report.md) et [`03-trivy-report.md`](../../DevOps/03-trivy-report.md). Tailles mesurées sur les images locales du 28/10 : ai-service 2,93 Go ; services Java 369 à 466 Mo ; frontend 350 Mo.

## Contre-audit (phase 2, 9 décembre 2026)

Relecture critique détaillée dans [`docs/DevOps/01-contre-audit.md`](../../DevOps/01-contre-audit.md). Les identifiants sont conservés ; une priorité barrée indique la valeur de phase 1.

| ID | Phase 1 | Phase 2 | Motif |
|---|---|---|---|
| DOCK-03 | P2 | P2 | Confirmé par Trivy DS-0002 (HIGH). |
| DOCK-04 | P2 | ~~P2~~ **P3** | Reclassé P3 : la CI construit depuis un checkout propre, sans `.env` ; reste l'hygiène (fichiers de test dans l'image). |
| DOCK-05 | P2 | P2 | Confirmé et renforcé par Trivy : transitives `filelock`, `oauthlib`, `dnspython` avec HIGH corrigeables. |
| DOCK-07 | P2 | P2 | Mesuré : 2,93 Go (image locale du 28/10). |

**Nouveaux constats** (preuves et recommandations dans le contre-audit) :

| ID | Priorité | Constat |
|---|---|---|
| DOCK-13 | P3 | Hadolint DL3045 : `COPY requirements.txt .` sans `WORKDIR` dans l'étape `build` ([`ai-service/Dockerfile#L15`](../../../ai-service/Dockerfile#L15)) |
