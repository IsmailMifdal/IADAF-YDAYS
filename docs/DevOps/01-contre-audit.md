# 01 — Contre-audit des rapports de phase 1

> Relecture critique, le 9 décembre 2026, des 8 rapports de [`docs/devops/audit/`](../devops/audit/README.md), sur la branche `207-audit-docker-devops` (commit `c0c70d8`).
> Pour chaque constat, on a vérifié :
> - la correspondance avec le code, les chemins et les numéros de ligne ;
> - qu'il est toujours présent ;
> - les faux positifs et les doublons ;
> - la cohérence de la priorité ;
> - sa nature : vulnérabilité, risque potentiel, absence de durcissement ou simple amélioration.
>
> Les identifiants d'origine sont conservés.

## 1. Ce que la phase 2 a pu vérifier en plus

La phase 1 était purement statique. La phase 2 a ajouté les sources suivantes :

| Source | Apport |
|---|---|
| Hadolint 2.14.0, image épinglée par digest | 9 avertissements, 0 erreur — [02-hadolint-report.md](02-hadolint-report.md) |
| Trivy 0.74.0 `config` et `secret` sur un export `git archive` du commit (sans `.env`) | DS-0002 sur l'ai-service, DS-0026 sur 7 images ; aucun secret — [03-trivy-report.md](03-trivy-report.md) |
| Trivy 0.74.0 `image` sur les images **locales** (construites le 28/10, donc **antérieures** à HEAD) et les images tierces (PostgreSQL, Mailpit, Caddy de production) | Inventaire des vulnérabilités ; pour les images du projet, ce n'est pas l'état de HEAD — [03-trivy-report.md](03-trivy-report.md) |
| `docker image inspect` | Utilisateur effectif, taille, date de construction |
| API GitHub en lecture seule (`gh api`, droit WRITE, sans droit d'administration) | Protections de branches, rulesets, environnements, visibilité des paquets GHCR |
| Relecture ciblée du code | Healthchecks, jeton de réinitialisation, registre des ventes, export Keycloak, valeurs d'exemple des secrets |

## 2. Bilan

| Résultat | Nombre | Constats |
|---|---|---|
| Constats de phase 1 relus | 61 | |
| Confirmés, priorité inchangée | 45 | Tous les autres, dont 4 nuancés (ci-dessous) ; SEC-05 et SEC-06, non vérifiables, sont comptés parmi les reclassés |
| ↳ dont nuancés (portée réduite, priorité inchangée) | 4 | ARCH-02 (d), ARCH-04, SEC-07, CMP-05 |
| **Reclassés** (priorité modifiée) | **14** | DOCK-04, CMP-02, CI-01, CI-02, CI-03, CI-04, CI-05, CI-11, SEC-01, SEC-02, SEC-05, SEC-06, SEC-08, SEC-09 |
| **Faux positifs** (retirés) | **1** | CI-13 |
| Doublons (fusionnés) | 1 | CMP-11 → CMP-02 |
| **Non vérifiables** depuis le dépôt | **3** | SEC-05, SEC-06 ; CI-05 pour sa part résiduelle |
| **Nouveaux constats** | **7** | DOCK-13, CMP-12, CMP-13, CMP-14, CMP-15, CI-15, SEC-18 |
| Corrigés pendant la phase 2 (documentation) | 2 | ARCH-01, ARCH-02 (a, b, c) — voir [04-documentation-review.md](04-documentation-review.md) |
| **Constats actifs après contre-audit** | **66** | 61 − 1 faux positif − 1 doublon + 7 nouveaux |

Parmi les 66 constats actifs, **63 sont confirmés** (code, configuration, outil ou API GitHub) et 3 restent non vérifiables.

### Décompte après contre-audit

| | P0 | P1 | P2 | P3 | Total |
|---|---|---|---|---|---|
| ARCH | 0 | 0 | 3 | 4 | 7 |
| DOCK | 0 | 0 | 5 | 8 | 13 |
| CMP | 0 | 2 | 8 | 4 | 14 |
| CI | 0 | 0 | 11 | 3 | 14 |
| SEC | 0 | 4 | 8 | 6 | 18 |
| **Total** | **0** | **6** | **35** | **25** | **66** |

Phase 1 : 3 P0, 10 P1, 27 P2, 21 P3, soit 61 constats.

**Il ne reste aucun P0.** La phase 1 classait en P0 trois contrôles **non vérifiables** depuis le dépôt (CI-05, SEC-05, SEC-06). Un contrôle invisible n'est pas pour autant une vulnérabilité :
- **CI-05** s'est révélé en grande partie en place une fois vérifié (§ 4) ;
- **SEC-05** et **SEC-06** deviennent des **conditions Go/No-Go** de la mise en production (P1, marquées « Go/No-Go »). Ce ne sont pas des failles : ce sont des preuves à produire avant d'ouvrir au public.

## 3. Règles de classement appliquées

| Nature | Définition | Priorité type |
|---|---|---|
| **Vulnérabilité** | Exploitable directement, depuis Internet ou par un utilisateur authentifié | P0–P1 selon l'impact |
| **Risque potentiel** | Exploitable seulement dans un scénario plausible mais non démontré (dépendance compromise, mauvaise configuration future) | P2 |
| **Durcissement manquant** | Ne devient un problème qu'après une première compromission (*defense in depth*) | P2 ; P1 si peu coûteux et sur la surface exposée |
| **Amélioration** | Maintenabilité, reproductibilité, hygiène, documentation | P3 (P2 si elle trompe l'exploitant) |
| **Condition Go/No-Go** | Preuve opérationnelle hors dépôt (sauvegarde restaurée, AIPD, réglages) | P1 « Go/No-Go » |

La phase 1 classait en P1 plusieurs **durcissements manquants** qui exigent d'abord la compromission d'un conteneur (SEC-01, SEC-02, CMP-02). La phase 2 les ramène en P2. On ne garde en P1, côté infrastructure, que **CMP-01** et **CMP-15** : tous deux très peu coûteux, ils portent sur le seul conteneur exposé à Internet (Caddy, qui tourne en root — CMP-12 — et dont l'image a pris du retard).

## 4. Revue constat par constat

Légende du statut : ✅ confirmé · 🔁 reclassé · 🔎 nuancé · ❌ faux positif · ⧉ doublon · ❓ non vérifiable · ✏️ corrigé (documentation).

### 4.1 Architecture (ARCH)

| ID | Prio phase 1 → phase 2 | Statut | Vérification et justification |
|---|---|---|---|
| ARCH-01 | P2 → P2 | ✅ ✏️ | Confirmé (`DOCKER.md` : PostgreSQL 15, pgAdmin, 4 schémas). **Corrigé** en phase 2 (D-01 à D-06). |
| ARCH-02 | P2 → P2 | ✅ 🔎 ✏️ | Points (a), (b) et (c) confirmés et **corrigés** (D-13 à D-16). Pour (c), `billing.sales` n'a aucune clé étrangère vers `users.app_users`, donc l'affirmation « la cascade supprime les achats » est fausse. Le point (d) est nuancé : aucun **processus applicatif** ne tourne en root, mais l'entrypoint de l'ai-service, Caddy et PostgreSQL démarrent en root. |
| ARCH-03 | P3 → P3 | ✅ | L'en-tête de `docker-compose.yml` et `start-services.sh` listent toujours 5 services. Non corrigé : fichiers hors périmètre documentaire (N-01). |
| ARCH-04 | P3 → P3 | 🔎 | Le diagramme `03c` est **explicitement daté** (« today (dev_v1 f3e7328) ») et était exact à ce commit ; c'est le commit suivant, `c0c70d8`, qui retire les URL fixes. C'est un instantané à rafraîchir, pas une erreur. |
| ARCH-05 | P2 → P2 | ✅ | Confirmé : aucun appel au user-service hors des tests E2E admin (`tests/e2e`). Supprimer ou brancher le service est une décision du porteur (ADR-0001). |
| ARCH-06 | P3 → P3 | ✅ | Confirmé. |
| ARCH-07 | P3 → P3 | ✅ | Confirmé. |

### 4.2 Dockerfiles (DOCK)

| ID | Prio phase 1 → phase 2 | Statut | Vérification et justification |
|---|---|---|---|
| DOCK-01 | P2 → P2 | ✅ | Confirmé : aucun `FROM …@sha256`. Hadolint ne le détecte pas : il contrôle seulement l'absence de tag. Ce constat absorbe le volet « tag flottant de PostgreSQL » de CMP-05. |
| DOCK-02 | P3 → P3 | ✅ | Confirmé. Hadolint DL3008 et DL3018 en sont la conséquence directe (cf. [02](02-hadolint-report.md)). |
| DOCK-03 | P2 → P2 | ✅ | Confirmé par **Trivy DS-0002 (HIGH)** et par `docker inspect` (`Config.User` vide). Pas de vulnérabilité directe : l'application tourne sous l'UID 10001 après `setpriv`. Mais un défaut de l'entrypoint s'exécuterait en root. |
| DOCK-04 | P2 → **P3** | 🔁 | L'impact « un `.env` local copié dans l'image » ne concerne pas les images publiées : la CI construit depuis un checkout propre, où aucun `.env` n'existe. Il reste des fichiers de test dans l'image (hygiène). |
| DOCK-05 | P2 → P2 | ✅ | Confirmé et **aggravé par Trivy** : `filelock`, `oauthlib` et `dnspython` sont des dépendances transitives non épinglées, avec des HIGH corrigeables (image du 28/10). Sans verrou, leur version dépend du jour du build. |
| DOCK-06 | P2 → P2 | ✅ | Risque potentiel (scripts d'installation npm), inchangé. |
| DOCK-07 | P2 → P2 | ✅ | **Mesuré** : l'image ai-service locale fait **2,93 Go**, contre 350 à 470 Mo pour les autres. |
| DOCK-08 | P3 → P3 | ✅ | Confirmé ; aussi à l'origine de DL3008 et DL3018. |
| DOCK-09 | P3 → P3 | ✅ | Confirmé par Trivy DS-0026 (LOW) sur 7 images. Compose définit les healthchecks : risque faible. |
| DOCK-10 | P3 → P3 | ✅ | Confirmé : `docker inspect` ne montre que les labels Compose. |
| DOCK-11, DOCK-12 | P3 → P3 | ✅ | Confirmés. |
| **DOCK-13** | — → **P3** | 🆕 | **Hadolint DL3045** : `COPY requirements.txt .` sans `WORKDIR` dans l'étape `build` ([`ai-service/Dockerfile#L15`](../../ai-service/Dockerfile#L15)). Sans effet de sécurité. |

### 4.3 Compose (CMP)

| ID | Prio phase 1 → phase 2 | Statut | Vérification et justification |
|---|---|---|---|
| CMP-01 | P1 → P1 | ✅ | Confirmé : aucun `cap_drop`, `security_opt`, `read_only` ni `pids_limit` dans les 3 fichiers Compose. **Maintenu en P1** pour deux raisons : le coût est faible, et Caddy, exposé à Internet, tourne en root avec les capacités par défaut (CMP-12). C'est un durcissement, pas une vulnérabilité. |
| CMP-02 | P1 → **P2** | 🔁 | Le réseau unique `iadaf-network` est confirmé. Mais il ne sert qu'à un attaquant **déjà** dans un conteneur (Caddy ou frontend). Durcissement en profondeur, donc P2. **Absorbe CMP-11.** |
| CMP-03, CMP-04 | P2 → P2 | ✅ | Confirmés. |
| CMP-05 | P2 → P2 | 🔎 | Le volet « tag flottant » est un doublon de DOCK-01 et lui est **retiré**. Restent l'absence de `postgresql.conf` versionné et la journalisation. |
| CMP-06, CMP-07 | P2 → P2 | ✅ | Confirmés. Pour CMP-06, les manifestes GHCR `latest` existent et sont publics, ce qui confirme le repli possible sur `latest`. |
| CMP-08 | P3 → P3 | ✅ | Confirmé. Le numéro de ligne de phase 1 était faux et a été corrigé (`staging.caddy.example#L5`). |
| CMP-09, CMP-10 | P3 → P3 | ✅ | Confirmés. |
| CMP-11 | P3 → — | ⧉ | TLS PostgreSQL absent sur le réseau interne : fusionné dans CMP-02, car c'est la même hypothèse d'attaquant déjà présent sur le réseau. |
| **CMP-12** | — → **P2** | 🆕 | **Caddy tourne en root** : l'image officielle `caddy:2.11.4-alpine` n'a pas d'utilisateur (`Config.User` vide, constaté par `docker inspect`), et [`docker-compose.prod.yml#L36-L59`](../../docker-compose.prod.yml#L36-L59) ne définit ni `user:` ni `cap_drop`. C'est le **seul conteneur exposé à Internet**. Correction : `user:` non-root avec `cap_add: NET_BIND_SERVICE`, ou image avec `setcap`, dans le même lot que CMP-01. |
| **CMP-13** | — → **P3** | 🆕 | `db-provision` exécute `psql` en **root** dans le conteneur ([`docker-compose.yml#L55-L72`](../../docker-compose.yml#L55-L72)), car l'image `postgres` démarre en root et l'entrypoint ne rétrograde que le serveur. Le conteneur est éphémère, sans port, et lit un seul fichier en lecture seule : risque faible. Correction : `user: postgres`. |
| **CMP-14** | — → **P2** | 🆕 | **`/ai/health` répond toujours UP** ([`health.py#L14-L23`](../../ai-service/app/api/routes/health.py#L14-L23)), sans vérifier PostgreSQL, ChromaDB ni le LLM. Conséquence : `docker compose up --wait`, Eureka et le smoke test du déploiement considèrent l'ai-service disponible même s'il ne peut pas répondre. À comparer avec le frontend et les services Java, dont le healthcheck inclut la base. C'est un problème de **fiabilité**, pas de sécurité. |
| **CMP-15** | — → **P1** | 🆕 | **Image Caddy en retard de 5 correctifs** : `caddy:2.11.4-alpine` ([`docker-compose.prod.yml#L37`](../../docker-compose.prod.yml#L37)) date du 17/09/2026, et la 2.11.9 est publiée depuis le 13/11/2026. Trivy y relève **1 CRITICAL** (`brotli-libs`, une bibliothèque système que le binaire Go de Caddy n'utilise pas) et **40 HIGH**, dont 28 dans le binaire `caddy` lui-même (stdlib Go 1.26.3, `golang.org/x/net`, `go-jose`, `grpc`), presque tous corrigés. Le tag fixé ne reçoit plus de mises à jour, et la CI ne scanne que les 8 images construites, jamais les images tierces. **P1** : c'est le seul conteneur exposé à Internet, et la correction (monter le tag, idéalement épinglé par digest) tient en une ligne. L'exploitabilité de chaque CVE n'a pas été démontrée. |

### 4.4 CI/CD (CI)

| ID | Prio phase 1 → phase 2 | Statut | Vérification et justification |
|---|---|---|---|
| CI-01 | P1 → **P2** | 🔁 | Le comportement est confirmé : CRITICAL corrigeable bloquant, HIGH informatif, `--ignore-unfixed`. C'est une politique documentée et cohérente, pas une faille. Trivy confirme cependant l'enjeu : une CRITICAL **sans correctif** (chromadb, SEC-18) passe la CI, et les images déjà publiées ne sont jamais rescannées (les images locales du 28/10 cumulent des HIGH corrigés depuis). |
| CI-02 | P1 → **P2** | 🔁 | **Confirmé par observation** : les manifestes GHCR `latest` sont mono-architecture, sans attestation de provenance ni SBOM. L'exploitation suppose une compromission de GHCR ou du compte : durcissement de la chaîne d'approvisionnement, donc P2. |
| CI-03 | P1 → **P2** | 🔁 | Confirmé. La CI exige déjà 4 jeux de tests sur chaque PR ; l'E2E nocturne complète. Amélioration de processus, pas une faille. |
| CI-04 | P1 → **P2** | 🔁 | Confirmé. Le retour arrière manuel est documenté et la sauvegarde précède chaque déploiement. Le risque porte sur la disponibilité. |
| CI-05 | P0 → **P2** | 🔁 ❓ | **En grande partie vérifié** par l'API GitHub : les 3 branches sont protégées par 4 contrôles requis ; l'environnement `prod` exige l'approbation du porteur et n'accepte que `main` et `v*` ; un ruleset protège les tags `v*`. **Résiduel non vérifiable** sans droit d'administration : nombre d'approbations exigé, refus du force push, acteurs autorisés à contourner les règles, secret scanning et push protection. Les écarts **vérifiés** sont isolés dans CI-15. |
| CI-06 | P2 → P2 | ✅ | Confirmé. La phase 2 montre que Hadolint s'intègre sans effort (0 erreur, 9 avertissements). À noter : `trivy config` ne détecte pas `front/DockerFile` sans `--file-patterns`. |
| CI-07 à CI-10 | P2 → P2 | ✅ | Confirmés. Pour CI-09, [`ci.yml#L175`](../../.github/workflows/ci.yml#L175) lance `aquasec/trivy:0.74.0` sans digest. |
| CI-11 | P2 → **P3** | 🔁 | La sortie en succès quand `DEPLOY_HOST` est vide est **voulue et documentée**, pour qu'un dépôt sans serveur ne soit pas rouge. Il reste un risque de confusion : un avertissement visible (`::warning::`) suffirait. |
| CI-12 | P3 → P3 | ✅ | Confirmé. |
| CI-13 | P3 → — | ❌ | **Faux positif.** Le cache GitHub Actions écrit depuis une PR est limité à la référence de cette PR (`refs/pull/N/merge`). Les exécutions sur `develop` et `main` ne peuvent pas le lire. Une PR ne peut donc pas empoisonner le cache des builds publiés. |
| CI-14 | P3 → P3 | ✅ | Confirmé. |
| **CI-15** | — → **P2** | 🆕 | **Vérifié par l'API GitHub.** (1) Les jobs « Image … » (build et **scan Trivy**) ne font pas partie des contrôles requis : une PR peut être fusionnée avec un scan en échec, qui ne bloquera que la publication. (2) La protection est en `enforcement_level: non_admins` : un administrateur peut la contourner. Correction : ajouter les 8 jobs « Image » aux contrôles requis ; appliquer la protection aux administrateurs (décision du porteur). |

### 4.5 Sécurité (SEC)

| ID | Prio phase 1 → phase 2 | Statut | Vérification et justification |
|---|---|---|---|
| SEC-01 | P1 → **P2** | 🔁 | Techniquement exact : `NimbusJwtDecoder.withSecretKey`, HS256 ; quiconque peut vérifier peut aussi signer. Mais l'exploitation exige d'**abord** de compromettre un des 7 conteneurs. Les jetons sont courts (60 s), portent un `iss` et un `aud`, et la clé fait au moins 32 octets. C'est un durcissement (cloisonnement de l'impact), et la refonte en clé asymétrique est une **décision d'architecture** à soumettre au porteur. |
| SEC-02 | P1 → **P2** | 🔁 | Le registre Eureka sans authentification est confirmé. Mais il n'est joignable que depuis le réseau interne, le port n'étant pas publié en production. L'exploitation suppose un conteneur compromis, comme CMP-02. |
| SEC-03 | P1 → P1 | ✅ | Confirmé : aucune supervision ni alerte dans le dépôt. Maintenu en P1 : sans supervision, un incident ou une sauvegarde en échec passe inaperçu. Le correctif est léger (sonde externe, alerte sur le heartbeat de sauvegarde). |
| SEC-04 | P1 → P1 | ✅ | Confirmé. Obligation réglementaire : notification CNIL sous 72 h. |
| SEC-05 | P0 → **P1 Go/No-Go** | 🔁 ❓ | Non vérifiable depuis le dépôt : copie hors serveur, crons, restauration réelle. Les scripts existent et sont sérieux. C'est une **preuve à produire** avant l'ouverture, pas une faille. |
| SEC-06 | P0 → **P1 Go/No-Go** | 🔁 ❓ | Non vérifiable : AIPD en préparation. Condition réglementaire de mise en production, à valider par le porteur et le référent RGPD. |
| SEC-07 | P2 → P2 | 🔎 | **Caddy confirmé** : le jeton de réinitialisation passe en paramètre d'URL (`/reinitialiser-mot-de-passe?token=…`), et le format de log par défaut de Caddy inclut l'URI. **Gateway infirmé** : la gateway ne reçoit pas ces jetons, qui restent côté frontend. La portée est réduite à Caddy. |
| SEC-08 | P2 → **P3** | 🔁 | `docker/keycloak/realm-export.json` est **inutilisé**. Son secret client est un texte de remplacement manifeste, pas une clé active ; les 4 comptes de démonstration ont des mots de passe de test. Hygiène : supprimer le fichier. |
| SEC-09 | P2 → **P3** | 🔁 | La valeur d'exemple d'`AUTH_SECRET` est acceptée par l'application. Mais la production utilise `generate-secrets.sh`, qui tire une valeur aléatoire. Les deux autres valeurs d'exemple (`INTERNAL_JWT_SECRET`, `DOCUMENT_ENCRYPTION_KEY`) sont **refusées** au démarrage. Le risque se limite à un environnement monté à la main : il est documenté désormais dans STARTUP-GUIDE (D-07). |
| SEC-10 à SEC-13 | P2 → P2 | ✅ | Confirmés. Pour SEC-10, Trivy montre que les bibliothèques de lecture des pièces (Pillow, pypdf) cumulent des CVE de déni de service, ce qui renforce l'intérêt d'isoler l'analyse. |
| SEC-14, SEC-16, SEC-17 | P3 → P3 | ✅ | Confirmés. |
| SEC-15 | P3 → P3 | ✅ | **Vérifié par l'API GitHub** : l'environnement `prod` a un seul reviewer, et `prevent_self_review` vaut `false`. Le porteur peut donc approuver son propre déploiement. |
| **SEC-18** | — → **P2** | 🆕 | **Dépendances Python vulnérables encore épinglées à HEAD** ([`requirements.txt`](../../ai-service/requirements.txt)) :<br>• `chromadb==0.5.0` : Trivy signale 1 CRITICAL et 2 HIGH **sans correctif**. Son applicabilité est à vérifier : ChromaDB est utilisé **en mode embarqué** (`PersistentClient`, [`rag_service.py#L225`](../../ai-service/app/services/rag_service.py#L225)), sans serveur Chroma exposé, alors que les deux HIGH portent sur l'autorisation du serveur.<br>• `pypdf==6.21.2` : 7 HIGH de déni de service corrigés en 6.21.3 et 6.21.4. Ils sont atteignables seulement si `DOCUMENT_ANALYSIS_ENABLED=true` (désactivé par défaut en production, activé en développement).<br>La CI (`--ignore-unfixed`) ne bloque aucun des deux. Correction : monter pypdf ; suivre chromadb (version corrigée ou avis d'applicabilité). Détails dans [03](03-trivy-report.md). |

## 5. Corrections apportées aux rapports de phase 1

| Rapport | Correction |
|---|---|
| [`05-audit-securite.md`](../devops/audit/05-audit-securite.md) | Ancre `SecurityConfig.java#L108-L147` hors du fichier (85 lignes) → `#L45-L84` |
| [`03-audit-docker-compose.md`](../devops/audit/03-audit-docker-compose.md) | Ancre `staging.caddy.example#L17` → `#L5` ; `Caddyfile#L34` (ligne vide) → `#L35-L38` |
| Tous | Priorités reclassées, statut de contre-audit ajouté à chaque constat modifié ; historique des corrections en fin de README |
| [`README.md`](../devops/audit/README.md) | Décompte, résumé exécutif et principaux risques mis à jour |
| [`07-roadmap-v1.md`](../devops/audit/07-roadmap-v1.md) | Tickets re-priorisés, nouveaux constats ajoutés, séparation DevOps / applicatif, décisions du porteur identifiées |

Les 170 liens relatifs avec ancre de ligne des 8 rapports ont été vérifiés automatiquement. Seules les 3 ancres ci-dessus étaient fausses.
