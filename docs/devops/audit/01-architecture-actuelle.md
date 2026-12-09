# 01 — Architecture actuelle

> Audit DevOps & Sécurité IA-DAF. Branche analysée : `207-audit-docker-devops`, commit `c0c70d8`.
> Analyse statique uniquement : aucun conteneur n'a été lancé, aucun scan n'a été exécuté. *(Phase 1. La phase 2 a exécuté Hadolint et Trivy : voir [`docs/DevOps/`](../../DevOps/README.md).)*
> Liens relatifs à partir de `docs/devops/audit/`.

## 1. Inventaire des services

Inventaire établi à partir de [`docker-compose.yml`](../../../docker-compose.yml), [`docker-compose.prod.yml`](../../../docker-compose.prod.yml) et [`docker-compose.override.yml`](../../../docker-compose.override.yml).

| Service (Compose) | Conteneur | Technologie | Port interne | Image (dev → prod) | Rôle | Schéma / compte PostgreSQL |
|---|---|---|---|---|---|---|
| `caddy` | `iadaf-caddy` | Caddy 2.11.4 | 80, 443, 443/udp | `caddy:2.11.4-alpine` (**prod uniquement**) | Reverse proxy, TLS Let's Encrypt, en-têtes de sécurité | — |
| `frontend` | `iadaf-front` | Next.js 16, Node 24, Auth.js v5 | 3000 | build `front/DockerFile` → `ghcr.io/<owner>/iadaf-frontend:<sha>` | UI, authentification, paiement Stripe, proxy `/api/ai/*`, limitation de débit, signature des JWT internes | `users`, `billing`, `ratelimit`, `erasures` (`iadaf_frontend`) |
| `api-gateway` | `iadaf-gateway` | Spring Cloud Gateway (WebFlux), Java 17 | 8080 | build → GHCR | Routage `/api/{ai,users,demarches,documents,analytics}/**`, validation JWT, réécriture `X-User-Id` | — |
| `discovery-service` | `iadaf-discovery` | Spring Cloud Netflix Eureka | 8761 | build → GHCR | Registre de services | — |
| `user-service` | `iadaf-user` | Spring Boot 4, JPA | 8081 | build → GHCR | Fiches « profil » (routes admin) | `profiles` (`iadaf_profiles`) |
| `demarches-service` | `iadaf-demarches` | Spring Boot 4, JPA, Flyway | 8082 | build → GHCR | Démarches, étapes, dossiers de packs | `demarches` (`iadaf_demarches`) |
| `document-service` | `iadaf-document` | Spring Boot 4, Flyway | 8083 | build → GHCR | Pièces déposées, chiffrées AES-256-GCM, stockées en base | `documents` (`iadaf_documents`) |
| `analytics-service` | `iadaf-analytics` | Spring Boot 4, Flyway | 8085 | build → GHCR | Compteurs anonymes de pré-vérification | `analytics` (`iadaf_analytics`) |
| `ai-service` | `iadaf-ai` | Python 3.12, FastAPI, ChromaDB, sentence-transformers, torch CPU | 8086 | build `ai-service/Dockerfile` → GHCR | Chat RAG (LLM compatible OpenAI), traduction, pré-vérification des pièces | `ai` (`iadaf_ai`) + volume ChromaDB |
| `postgres` | `iadaf-postgres` | PostgreSQL 16 (Alpine) | 5432 | `postgres:16-alpine` | Base unique, un schéma par service | superutilisateur `POSTGRES_USER` |
| `db-provision` | `iadaf-db-provision` | `psql` (one-shot) | — | `postgres:16-alpine` | Crée les comptes par service, remet les mots de passe, rend la propriété des schémas ([`provision.sql`](../../../docker/postgres/provision.sql)) | superutilisateur |
| `mailpit` | `iadaf-mailpit` | Mailpit v1.31.3 | 1025, 8025 | **dev uniquement** | Capture des e-mails de développement | — |

**Volumes nommés** : `postgres_data`, `ai_vectorstore`, `ai_model_cache` (base) ; `caddy_data`, `caddy_config` (prod).
**Réseau** : un seul réseau bridge `iadaf-network` pour tous les services ([`docker-compose.yml#L390-L392`](../../../docker-compose.yml#L390-L392)).

## 2. Schéma d'architecture (production)

```mermaid
flowchart LR
  subgraph Internet
    U["Navigateur / PWA"]
    Stripe["Stripe (webhook, Checkout)"]
  end

  subgraph VPS["VPS unique (Docker Compose, réseau bridge unique iadaf-network)"]
    Caddy["caddy :80/:443<br/>TLS Let's Encrypt, HSTS, CSP de secours"]
    Front["frontend :3000<br/>Next.js + Auth.js<br/>signe les JWT internes HS256"]
    GW["api-gateway :8080<br/>valide le JWT, réécrit X-User-Id"]
    Eureka["discovery-service :8761<br/>Eureka, sans authentification"]
    AI["ai-service :8086<br/>FastAPI, RAG, ChromaDB"]
    User["user-service :8081"]
    Dem["demarches-service :8082"]
    Doc["document-service :8083<br/>AES-256-GCM"]
    Ana["analytics-service :8085"]
    PG[("postgres :5432<br/>1 schéma / 1 compte par service")]
    Prov["db-provision (one-shot)"]
    VolPG[("volume postgres_data")]
    VolAI[("volumes ai_vectorstore,<br/>ai_model_cache")]
  end

  subgraph Externes["Services externes"]
    LLM["Fournisseur LLM<br/>(API compatible OpenAI)"]
    HF["Hugging Face<br/>(modèles au 1er démarrage)"]
    SMTP["SMTP transactionnel"]
    Google["Google OAuth (optionnel)"]
    OCR["OCR tiers (désactivé par défaut)"]
    GHCR["GHCR (images)"]
    S3["Stockage objet UE (rclone, optionnel)"]
  end

  U -- HTTPS --> Caddy
  Stripe -- "HTTPS webhook" --> Caddy
  Caddy -- HTTP --> Front
  Front -- "SQL (iadaf_frontend)" --> PG
  Front -- "HTTP + Bearer JWT 60 s" --> GW
  Front -- HTTPS --> Stripe
  Front -- SMTP --> SMTP
  Front -- OIDC --> Google
  GW -- "lb:// via registre" --> AI & User & Dem & Doc & Ana
  GW -. "fetch registre" .-> Eureka
  AI & User & Dem & Doc & Ana -. "register" .-> Eureka
  AI -- "HTTP via gateway (jeton de l'appelant)" --> GW
  AI -- HTTPS --> LLM
  AI -- HTTPS --> HF
  AI -. "si OCR_PROVIDER" .-> OCR
  AI & User & Dem & Doc & Ana -- SQL --> PG
  Prov -- "SQL superutilisateur" --> PG
  PG --- VolPG
  AI --- VolAI
  VPS -. "docker compose pull" .-> GHCR
  PG -. "deploy/backup.sh (gpg)" .-> S3
```

## 3. Flux réseau et flux de données

| # | Source → destination | Protocole | Authentification | Données | Preuve |
|---|---|---|---|---|---|
| F1 | Internet → Caddy | HTTPS (TLS auto, HTTP/3), HTTP → redirection 308 | — | Tout le trafic | [`deploy/Caddyfile`](../../../deploy/Caddyfile), [`docker-compose.prod.yml#L39-L42`](../../../docker-compose.prod.yml#L39-L42) |
| F2 | Caddy → frontend:3000 | HTTP clair (réseau Docker) | — | Requêtes, pièces (≤ 12 Mo) | [`Caddyfile#L38`](../../../deploy/Caddyfile#L38) |
| F3 | Frontend → PostgreSQL | TCP 5432, sans TLS | Mot de passe `iadaf_frontend` | Comptes, droits, ventes, compteurs | [`docker-compose.yml#L353`](../../../docker-compose.yml#L353) |
| F4 | Frontend → gateway | HTTP clair | JWT HS256 60 s signé par le frontend (`INTERNAL_JWT_SECRET`) | Chat, pièces, démarches | [`SecurityConfig.java`](../../../api-gateway/src/main/java/com/iadaf/gateway/config/SecurityConfig.java) |
| F5 | Gateway → services | HTTP clair, résolution Eureka (`lb://`) | Même JWT, revalidé par chaque service | idem | [`GatewayConfig.java`](../../../api-gateway/src/main/java/com/iadaf/gateway/config/GatewayConfig.java) |
| F6 | Services → Eureka | HTTP clair | **Aucune** | Enregistrement d'instances | [`discovery-service/pom.xml#L22`](../../../discovery-service/pom.xml#L22) (pas de starter security) |
| F7 | ai-service → gateway | HTTP | Jeton de l'appelant | Contenu d'une pièce, statistiques anonymes | [`document_analysis.py#L59`](../../../ai-service/app/api/routes/document_analysis.py#L59), [`stats.py#L25`](../../../ai-service/app/documents/stats.py#L25) |
| F8 | ai-service → LLM | HTTPS | Clé API | Messages des utilisateurs (transfert hors UE possible selon fournisseur) | [`docker-compose.yml#L154-L160`](../../../docker-compose.yml#L154-L160) |
| F9 | Services Java / ai-service → PostgreSQL | TCP, sans TLS | Un compte par service | Données métier | [`provision.sql`](../../../docker/postgres/provision.sql) |
| F10 | Serveur → GHCR | HTTPS | Jeton GitHub `read:packages` (doc) | Images | [`DEPLOYMENT.md` § 4](../../../DEPLOYMENT.md) |
| F11 | GitHub Actions → serveur | SSH | Clé ed25519 + `known_hosts` | `git checkout <sha>` + `deploy/deploy.sh` | [`.github/workflows/deploy.yml#L62-L64`](../../../.github/workflows/deploy.yml#L62-L64) |
| F12 | Serveur → stockage objet | HTTPS (rclone) | Selon remote | Dumps chiffrés GnuPG AES-256 | [`deploy/backup.sh`](../../../deploy/backup.sh) |

**Données sensibles traitées** : pièces d'identité, titres de séjour, avis d'imposition (données hautement personnelles, public vulnérable, voir [`docs/rgpd/aipd-preparation.md`](../../rgpd/aipd-preparation.md)), comptes et mots de passe (bcrypt), conversations IA, registre des ventes.

## 4. Ordre de démarrage

```mermaid
flowchart TD
  PG["postgres (healthy: pg_isready)"] --> Prov["db-provision (completed_successfully)"]
  Disc["discovery-service (healthy, start_period 120 s)"] --> GW["api-gateway (healthy, start_period 300 s)"]
  Disc --> Svc["ai / user / demarches / document / analytics<br/>(healthy, start_period 300–360 s)"]
  PG --> Svc
  Prov --> Svc
  GW --> Front["frontend (healthy)"]
  PG --> Front
  Prov --> Front
  Front --> Caddy["caddy (prod)"]
```

La gateway ne dépend pas des services métier : elle démarre dès qu'Eureka est sain et précharge les clients de load-balancing ([`docker-compose.yml#L126`](../../../docker-compose.yml#L126)). Premier démarrage documenté : environ 6 minutes (6 JVM et environ 450 Mo de modèles).

## 5. Environnements

| Environnement | Fichiers Compose | Images | Ports publiés | Spécificités |
|---|---|---|---|---|
| **Local / dev** | `docker-compose.yml` + `docker-compose.override.yml` (chargé automatiquement) | Construites localement | `127.0.0.1` uniquement : 3000, 5432, 8761, 8080–8086, 8025 | Mailpit, `DOCUMENT_ANALYSIS_ENABLED=true`, mots de passe DB par défaut `dev-*` |
| **CI E2E** | idem dev | Construites dans le job | loopback du runner | Secrets jetables générés à chaque exécution ([`e2e.yml`](../../../.github/workflows/e2e.yml)) |
| **Staging (recette)** | `docker-compose.yml` + `docker-compose.prod.yml` via `COMPOSE_FILE` | GHCR, SHA de `develop` | 80/443 (Caddy) | Serveur distinct, basic auth Caddy (`deploy/caddy.d/staging.caddy`, non versionné), Stripe test, `DEPLOY_BACKUP=0` |
| **Production** | idem staging | GHCR, SHA de `main` | 80/443 (Caddy) | Approbation GitHub Environment `prod`, sauvegarde avant mise à jour, smoke test |

Flux de branches documenté ([`DEPLOYMENT.md` § 8](../../../DEPLOYMENT.md)) : `feature` → `dev_v1` (intégration, sans serveur) → `develop` (staging) → `main` (prod) ; tags `vX.Y.Z` via [`release.yml`](../../../.github/workflows/release.yml).

**À noter** : aucun profil Spring n'est activé (`SPRING_PROFILES_ACTIVE` absent de tout le dépôt). Les sections `on-profile: prod` des `application.yml` ne s'appliquent donc jamais (voir ARCH-07).

## 6. Mécanismes de sécurité déjà implémentés (vue d'ensemble)

| Mécanisme | Preuve |
|---|---|
| Seul Caddy publie des ports en prod ; frontend non publié ; contrôle CI | [`docker-compose.prod.yml#L137`](../../../docker-compose.prod.yml#L137), [`ci.yml#L120-L123`](../../../.github/workflows/ci.yml#L120-L123) |
| JWT interne validé deux fois (gateway + chaque service), `alg` imposé, iss/aud/exp vérifiés, clé ≥ 32 octets | [`SecurityConfig.java`](../../../api-gateway/src/main/java/com/iadaf/gateway/config/SecurityConfig.java), [`security.py`](../../../ai-service/app/core/security.py) |
| `X-User-Id` forgé supprimé et réécrit par la gateway | [`UserIdentityFilter.java`](../../../api-gateway/src/main/java/com/iadaf/gateway/filter/UserIdentityFilter.java) |
| Un compte PostgreSQL par service, sans superutilisateur, `REVOKE CREATE` | [`provision.sql`](../../../docker/postgres/provision.sql), testé par [`tests/e2e/security.sh`](../../../tests/e2e/security.sh) |
| Pièces chiffrées AES-256-GCM avec AAD, clé hors base | [`DocumentCipher.java`](../../../document-service/src/main/java/com/iadaf/document/storage/DocumentCipher.java) |
| HTTPS, HSTS, nosniff, Referrer-Policy, Permissions-Policy, CSP à nonce (frontend) | [`Caddyfile#L21-L33`](../../../deploy/Caddyfile#L21-L33), [`front/src/proxy.ts`](../../../front/src/proxy.ts) |
| Limitation de débit persistante (PostgreSQL, clés HMAC) | [`rateLimit.ts`](../../../front/src/app/lib/rateLimit.ts) |
| Sauvegardes chiffrées et test de restauration scriptés | [`backup.sh`](../../../deploy/backup.sh), [`restore-test.sh`](../../../deploy/restore-test.sh) |
| Actuator réduit à `health,info`, sans détail ; découverte automatique de routes désactivée | [`api-gateway/.../application.yml#L47-L54`](../../../api-gateway/src/main/resources/application.yml#L47-L54) |

## 7. Points forts

- Architecture de production **déjà pensée pour la sécurité** : point d'entrée unique, secrets exigés (`:?`) en prod, cloisonnement SQL par service, chiffrement applicatif des pièces.
- Chaîne de livraison complète et documentée : CI → GHCR (tag SHA) → déploiement SSH avec approbation → smoke test.
- Documentation d'exploitation riche (runbook [`DEPLOYMENT.md`](../../../DEPLOYMENT.md), [`SECURITY.md`](../../../SECURITY.md), registre RGPD).
- Tests de sécurité de bout en bout scriptés (`tests/e2e/security.sh`, test CSP en navigateur réel).

## 8. Limites structurelles

- **Un seul serveur, un seul réseau Docker** : aucune segmentation entre le proxy exposé, les services et la base (CMP-02).
- **Clé de signature symétrique partagée** par 7 conteneurs (SEC-01) et **registre Eureka ouvert** (SEC-02).
- **6 JVM sur 8 Go** : budget mémoire tendu (~6,6 Go de limites cumulées), démarrages jusqu'à ~370 s mesurés par l'équipe.
- Aucune supervision embarquée (métriques, alertes, logs centralisés) (SEC-03).

## 9. Incohérences entre documentation et implémentation

| ID | Priorité | Composant | Problème | Preuve | Impact | Recommandation | Statut CSV |
|---|---|---|---|---|---|---|---|
| ARCH-01 | P2 | Docs Docker | `DOCKER.md` décrit PostgreSQL 15, pgAdmin, 4 schémas et des identifiants par défaut ; la stack réelle utilise PostgreSQL 16, aucun pgAdmin, 9 schémas et des comptes par service | [`DOCKER.md#L13-L14`](../../../DOCKER.md#L13-L14), [`DOCKER.md#L116-L120`](../../../DOCKER.md#L116-L120) vs [`docker-compose.yml#L28`](../../../docker-compose.yml#L28) | Nouveaux arrivants induits en erreur ; incite à réutiliser des identifiants faibles | Réécrire `DOCKER.md` ou le remplacer par un renvoi vers `README.md` et `DEPLOYMENT.md` | Aucun CSV disponible |
| ARCH-02 | P2 | `SECURITY.md` | (a) « images publiées que depuis `main` » alors que la CI publie aussi depuis `develop` ; (b) « aucune page » de politique de confidentialité ou de mentions légales alors que `confidentialite/`, `mentions-legales/` et `cgv/` existent ; (c) le registre des ventes est dit « conservé » puis « supprimé par la cascade » ; (d) « aucun service ne tourne en root » alors que l'entrypoint de l'ai-service démarre en root avant de rétrograder | [`SECURITY.md#L539-L540`](../../../SECURITY.md#L539-L540), [`ci.yml#L184`](../../../.github/workflows/ci.yml#L184), [`SECURITY.md#L463`](../../../SECURITY.md#L463), [`SECURITY.md#L426-L427`](../../../SECURITY.md#L426-L427), [`SECURITY.md#L464-L466`](../../../SECURITY.md#L464-L466), [`SECURITY.md#L547`](../../../SECURITY.md#L547), [`docker-entrypoint.sh#L9-L16`](../../../ai-service/docker-entrypoint.sh#L9-L16) | Document de référence de sécurité partiellement faux : risque de décision erronée lors d'un audit externe ou de la soutenance | Corriger les 4 passages ; vérifier fonctionnellement le point (c) | Aucun CSV disponible |
| ARCH-03 | P3 | Compose, scripts | L'en-tête de `docker-compose.yml` et `start-services.sh` ne listent que 5 services (sans user, demarches, document, analytics) | [`docker-compose.yml#L3-L8`](../../../docker-compose.yml#L3-L8), [`start-services.sh#L3`](../../../start-services.sh#L3) | Confusion | Mettre à jour les commentaires | Aucun CSV disponible |
| ARCH-04 | P3 | Docs architecture | Le diagramme « today » de `03c` montre analytics → demarches par URL fixe, alors que l'agrégateur et les variables `*_SERVICE_URL` ont été supprimés sur cette branche | [`03c-component-gateway-discovery.md#L49`](../../architecture/diagrams/architecture/03c-component-gateway-discovery.md) vs `git diff main...HEAD -- docker-compose.yml` | Diagramme obsolète présenté au jury | Mettre à jour le diagramme | Aucun CSV disponible |
| ARCH-05 | P2 | user-service | Service déployé (512 Mo, compte DB) sans appelant dans le frontend : seules des routes `admin` existent, et « aucun jeton ne porte » ce scope. L'ADR-0001 prévoit sa suppression | Aucun appel `/api/users` dans `front/src` ; [`SECURITY.md#L164`](../../../SECURITY.md#L164) ; [ADR-0001#L130](../../architecture/decisions/0001-adopt-proportional-clean-architecture.md) | Surface d'attaque et mémoire consommées sans usage ; `ddl-auto: update` (SEC-12) | Décider avant la V1 : retirer le service du Compose de prod ou le documenter comme « dormant » | Aucun CSV disponible |
| ARCH-06 | P3 | Vestiges | `discovery-service/.../application-cluster.yml` (peers inutilisés), fichier vide `ai-service/int`, description FastAPI « LangChain + Mistral » alors que LangChain a été retiré ; export Keycloak (voir SEC-08) | [`application-cluster.yml`](../../../discovery-service/src/main/resources/application-cluster.yml), [`ai-service/int`](../../../ai-service/int), [`main.py#L130-L133`](../../../ai-service/app/main.py#L130-L133) | Bruit, confusion | Supprimer ou documenter | Aucun CSV disponible |
| ARCH-07 | P3 | Spring | Le profil `prod` n'est jamais activé : Eureka garde `enable-self-preservation: false` et `com.iadaf.discovery` reste en `DEBUG` en production | [`discovery-service/.../application.yml#L19-L20`](../../../discovery-service/src/main/resources/application.yml#L19-L20), [`#L43`](../../../discovery-service/src/main/resources/application.yml#L43), [`#L45-L60`](../../../discovery-service/src/main/resources/application.yml#L45-L60) ; aucune occurrence de `SPRING_PROFILES_ACTIVE` | Configuration de prod écrite mais morte ; logs plus verbeux | Ajouter `SPRING_PROFILES_ACTIVE=prod` dans `docker-compose.prod.yml` (ancre `x-java`) **ou** supprimer les blocs `prod` | Aucun CSV disponible |

> Non vérifiable statiquement : [`DEPLOYMENT.md#L253`](../../../DEPLOYMENT.md#L253) indique que `dev_v1` est la branche par défaut, alors que la copie locale indique `origin/HEAD → main` (peut-être une référence locale non rafraîchie). À confirmer dans GitHub → Settings.

## Contre-audit (phase 2, 9 décembre 2026)

Relecture critique détaillée dans [`docs/DevOps/01-contre-audit.md`](../../DevOps/01-contre-audit.md). Les identifiants sont conservés ; une priorité barrée indique la valeur de phase 1.

| ID | Phase 1 | Phase 2 | Motif |
|---|---|---|---|
| ARCH-01 | P2 | P2 | Corrigé en phase 2 (`DOCKER.md`, D-01 à D-06). |
| ARCH-02 | P2 | P2 | (a), (b) et (c) corrigés en phase 2 (D-13 à D-16) ; (d) nuancé : aucun processus applicatif en root, mais l'entrypoint de l'ai-service, Caddy et PostgreSQL démarrent en root. |
| ARCH-04 | P3 | P3 | Nuancé : le diagramme est explicitement daté (f3e7328) et exact à ce commit ; instantané à rafraîchir. |
