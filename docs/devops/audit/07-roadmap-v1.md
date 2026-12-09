# 07 — Roadmap V1 DevOps & Sécurité

> **Version 2, après contre-audit** (9 décembre 2026). Elle porte sur les 66 constats actifs : les 61 de la phase 1, moins le faux positif CI-13 et le doublon CMP-11, plus 7 nouveaux constats issus de Hadolint, de Trivy et de l'API GitHub. Voir [`docs/DevOps/01-contre-audit.md`](../../DevOps/01-contre-audit.md).
> Rien n'est implémenté : ce document propose un découpage en tickets, sans créer d'issue. Les numéros T01 à T26 de la version 1 sont conservés pour la traçabilité ; T27 à T29 sont nouveaux.
> Échéances : présentation technique le **14 janvier 2027**, puis première mise en production sécurisée.

## 1. Synthèse par priorité

| Priorité | Nombre | Nature |
|---|---|---|
| **P0 — Critique** | 0 | Aucun après contre-audit. Les 3 P0 de la phase 1 étaient des contrôles non vérifiables, pas des failles (§ 7) |
| **P1 — Important** | 6 | **Go/No-Go** : sauvegardes prouvées (SEC-05) et AIPD (SEC-06). **Surface exposée** : durcissement des conteneurs et Caddy (CMP-01, CMP-15). **Exploitation** : supervision (SEC-03) et incidents (SEC-04) |
| **P2 — Amélioration** | 35 | Durcissement en profondeur (JWT, Eureka, réseau), chaîne de livraison, reproductibilité des images, dépendances vulnérables, logs, PostgreSQL, outillage CI |
| **P3 — Optionnel** | 25 | Hygiène, labels, healthchecks secondaires, exemples de secrets, organisation |
| **Total** | **66** | |

## 2. Répartition des responsabilités

| Pôle | Périmètre | Tickets |
|---|---|---|
| **DevOps** | Dockerfiles, Compose, Caddy, CI/CD, serveur, sauvegardes, supervision, documentation d'exploitation | T02, T04, T05, T08, T09, T10, T11, T12, T14, T15, T16 (Caddy), T17, T18, T20, T21, T22, T24, T25, T27 |
| **Backend Java** | Services Spring, gateway, Eureka | T06, T07 (vérification), T19 |
| **Frontend** | Next.js, Auth.js, signature des jetons internes | T07 (signature), T16 (lien de réinitialisation) |
| **AI service** | FastAPI, dépendances Python, analyse des pièces | T23, T28, T29 ; T15 (verrou Python) en appui |
| **Porteur du projet** | Réglages d'administration GitHub, RGPD, arbitrages d'architecture, acceptation de risque | T01, T03, T13 (validation), décisions du § 3 |

## 3. Décisions à faire valider par le porteur du projet

Ces points relèvent d'un choix d'architecture, d'organisation ou d'acceptation de risque. L'audit les signale ; il ne les tranche pas.

| # | Décision | Ticket | Options |
|---|---|---|---|
| DEC-1 | Signature des jetons internes | T07 | Garder HS256 en acceptant le risque (P2), ou passer à une clé asymétrique détenue par le seul frontend |
| DEC-2 | Registre de services | T06 | Authentifier Eureka, ou le remplacer par des routes statiques via le DNS Compose (cf. diagramme 03c, option « sans registre ») |
| DEC-3 | user-service | T19 | Le retirer de la production, ou le brancher et le migrer vers Flyway (ADR-0001, étape 1) |
| DEC-4 | Protections GitHub | T01 | Rendre les jobs « Image » (Trivy) obligatoires ; appliquer la protection aux administrateurs ; ajouter un second approbateur de production (SEC-15) |
| DEC-5 | Seuil Trivy | T08 | Bloquer les HIGH corrigeables, avec un `.trivyignore` justifié et daté |
| DEC-6 | Antivirus des pièces | T23 | Sidecar ClamAV, ou acceptation du risque tant que l'analyse des pièces reste désactivée |
| DEC-7 | Serveur unique | T25 | Acceptation écrite du RTO et du RPO, ou redondance |
| DEC-8 | Publication des rapports d'audit | — | Le dépôt est **public** : publier ces rapports avant correction contredit `CONTRIBUTING.md` § 8 (signalement privé). Options : dépôt privé, GitHub Security Advisory, ou publication après correction |
| DEC-9 | Langue de la documentation | — | `AGENTS.md` impose l'anglais ; la documentation d'exploitation et les rapports sont en français |

## 4. Actions par priorité

### P1 — avant toute ouverture au public

| Action | Constats | Ticket | Pôle |
|---|---|---|---|
| Prouver la chaîne sauvegarde → copie distante → restauration ; clés au coffre | SEC-05 (Go/No-Go), SEC-17 | T02 | DevOps |
| AIPD validée, DPA archivés, prévérification désactivée sur le serveur | SEC-06 (Go/No-Go) | T03 | Porteur |
| Mettre Caddy à jour (2.11.9 ou plus récent, épinglé par digest) et l'exécuter sans root | CMP-15, CMP-12 | T27 | DevOps |
| Durcir les conteneurs de production (`cap_drop`, `no-new-privileges`, `read_only`, `pids_limit`) | CMP-01, DOCK-03 | T04 | DevOps |
| Supervision et alertes minimales | SEC-03 | T12 | DevOps |
| Runbook d'incident et notification CNIL | SEC-04 | T13 | DevOps + porteur |

### P2 — avant la V1 si possible, sinon Go conditionnel

| Action | Constats | Ticket |
|---|---|---|
| Rendre les jobs « Image » obligatoires ; compléter la vérification des réglages | CI-05, CI-15 | T01 |
| Monter pypdf ; statuer sur les avis chromadb | SEC-18 | T28 |
| Healthcheck de disponibilité réelle de l'ai-service | CMP-14 | T29 |
| Segmentation réseau (y compris TLS PostgreSQL, ex-CMP-11) | CMP-02 | T05 |
| Eureka authentifié ou supprimé | SEC-02 | T06 (DEC-2) |
| Jetons internes asymétriques | SEC-01 | T07 (DEC-1) |
| Trivy : HIGH, SARIF, scan planifié des images publiées et tierces | CI-01 | T08 |
| SBOM, provenance, signature, déploiement par digest | CI-02, CMP-06 | T09 |
| E2E bloquant et variante prod | CI-03 | T10 |
| Retour arrière automatique | CI-04 | T11 |

Les autres P2 sont couverts par T14 à T25 (§ 6).

## 5. Dépendances entre actions

```mermaid
flowchart LR
  T27["T27 Caddy à jour et non-root (P1)"] --> T04["T04 Durcissement (P1)"]
  T02["T02 Sauvegardes prouvées (P1 Go/No-Go)"] --> GO
  T03["T03 AIPD (P1 Go/No-Go)"] --> GO
  T12["T12 Supervision (P1)"] --> GO
  T13["T13 Runbook incident (P1)"] --> GO
  T04 --> GO{{"Go/No-Go V1"}}
  T17["T17 Secrets (P2)"] --> T04
  T10["T10 E2E bloquant (P2)"] --> T04
  T10 --> T07["T07 JWT asymétrique (P2, DEC-1)"]
  T04 --> T05["T05 Segmentation (P2)"]
  T05 --> T06["T06 Eureka (P2, DEC-2)"]
  T01["T01 Contrôles requis (P2, DEC-4)"] --> T08["T08 Trivy (P2)"]
  T08 --> T09["T09 SBOM/signature/digest (P2)"]
  T09 --> T11["T11 Rollback auto (P2)"]
  T12 --> T11
  T28["T28 pypdf / chromadb (P2)"] --> T08
  T15["T15 Images reproductibles (P2)"] --> T14["T14 Outillage CI (P2)"]
  T29["T29 Health ai-service (P2)"] --> T11
```

Lecture :
- T10 (E2E bloquant) précède les changements risqués (T04, T07), pour les valider automatiquement.
- T28 doit précéder un seuil Trivy plus strict (T08), sinon la CI devient rouge.
- Le déploiement par digest (T09) et un healthcheck fiable (T29) rendent possible un retour arrière automatique pertinent (T11).

## 6. Découpage en tickets GitHub proposé

Format de titre conforme aux conventions du dépôt (`type(scope): …`). Étiquettes suggérées : `devops`, `security`, `priority:P1…P3`. Colonne « Prio » : priorité après contre-audit ; une valeur barrée est celle de la version 1.

| Ticket | Titre proposé | Prio | Pôle | Constats | Critères de validation (Definition of Done) |
|---|---|---|---|---|---|
| T01 | `chore(github): require image scan jobs and document branch, tag and environment protections` | ~~P0~~ P2 | Porteur (admin) + DevOps | CI-05, CI-15 | Les 8 jobs « Image … » sont des contrôles requis ; protection appliquée aux administrateurs (DEC-4) ; export `gh api` (admin) joint : approbations exigées, force push refusé, contournements, secret scanning et push protection actifs. *Fait le 09/12 en lecture seule : contrôles de test requis, environnement `prod` avec approbation, ruleset des tags `v*`* |
| T02 | `ops(backup): prove off-site backup and restore on staging` | ~~P0~~ P1 Go/No-Go | DevOps | SEC-05, SEC-17 | `BACKUP_RCLONE_REMOTE` configuré (bucket UE, cycle de vie 14 j) ; crons et heartbeats actifs ; `restore-test.sh` réussi **depuis la copie distante** (journal joint) ; clés dans le coffre (attestation de deux personnes) ; restauration sans dump en clair sur disque |
| T03 | `docs(rgpd): complete the DPIA before storing documents in production` | ~~P0~~ P1 Go/No-Go | Porteur | SEC-06 | AIPD PIA CNIL validée ; DPA hébergeur, SMTP, stockage, Stripe et LLM archivés ; `DOCUMENT_ANALYSIS_ENABLED=false` vérifié sur le serveur |
| T04 | `feat(docker): harden production containers` | P1 | DevOps | CMP-01, DOCK-03 | Ancre `x-hardening` appliquée : `cap_drop: [ALL]`, `no-new-privileges`, `read_only` + `tmpfs`, `pids_limit` ; ai-service avec `USER app` (Trivy DS-0002 vert) ; recette « healthy » ; E2E vert ; `docker inspect` montre `CapDrop=[ALL]` |
| T05 | `feat(docker): split edge, app and data networks` | ~~P1~~ P2 | DevOps | CMP-02 (dont ex-CMP-11) | Caddy ne résout plus `postgres` ni `discovery-service` (test `getent` depuis le conteneur) ; réseaux `app` et `data` en `internal: true` ; seuls frontend et ai-service sortent vers Internet ; TLS PostgreSQL évalué |
| T06 | `feat(discovery): authenticate Eureka registrations or drop the registry` | ~~P1~~ P2 | Backend + DevOps — **DEC-2** | SEC-02 | Enregistrement anonyme refusé (test E2E : `POST /eureka/apps/X` sans identifiants → 401), ou ADR qui adopte des routes statiques |
| T07 | `feat(security): sign internal tokens with an asymmetric key held by the frontend only` | ~~P1~~ P2 | Frontend + Backend — **DEC-1** | SEC-01 | Clé privée uniquement dans le frontend ; services et gateway avec la clé publique ; un jeton HS256 est refusé (tests) ; rotation (`kid`) documentée |
| T08 | `ci(security): block fixable HIGH vulnerabilities, scan third-party and published images, publish SARIF` | ~~P1~~ P2 | DevOps — **DEC-5** | CI-01 | Seuil HIGH,CRITICAL bloquant ; `.trivyignore` justifié et daté ; Caddy et PostgreSQL scannés ; résultats dans l'onglet Security ; scan planifié des images en production |
| T09 | `ci(supply-chain): SBOM, provenance, cosign signature and digest-based deploy` | ~~P1~~ P2 | DevOps | CI-02, CMP-06, DOCK-10 | SBOM et attestation sur chaque image publiée (`gh attestation verify` OK) et signature cosign ; `deploy.sh` déploie `@sha256` et vérifie la signature ; `IMAGE_TAG` sans repli sur `latest` ; labels OCI présents |
| T10 | `ci(e2e): run end-to-end checks before deploy and on the production overlay` | ~~P1~~ P2 | DevOps | CI-03 | `ship` dépend d'un E2E vert du même SHA ; job E2E sur `docker-compose.prod.yml` (Caddy en `localhost`) vert |
| T11 | `ops(deploy): automatic rollback and explicit failure` | ~~P1~~ P2 | DevOps | CI-04, CI-11 | Smoke test KO sans migration → version précédente redémarrée automatiquement (testé en recette) ; `DEPLOY_HOST` vide → avertissement visible ; alerte sur échec |
| T12 | `ops(monitoring): uptime, backup heartbeat, disk and container alerts` | P1 | DevOps | SEC-03 | Sonde externe `/api/health` et heartbeat de sauvegarde alertant l'équipe ; alerte disque à 80 % ; alerte de redémarrage de conteneur ; test d'alerte réalisé et tracé |
| T13 | `docs(security): incident response runbook and CNIL breach notification` | P1 | DevOps + porteur | SEC-04 | Runbook relu : contacts, matrice de rotation des secrets, conservation des logs, modèle de notification sous 72 h, registre des violations ; exercice sur table réalisé une fois |
| T14 | `ci(security): Hadolint, CodeQL, gitleaks and Dependabot` | P2 | DevOps | CI-06, CI-07, CI-08, CI-09 | 4 contrôles actifs sur les PR ; Hadolint épinglé par digest, avec `front/DockerFile` listé explicitement, sans exclusion globale ; `dependabot.yml` pour 5 écosystèmes ; images d'outils CI épinglées par digest |
| T15 | `build(docker): reproducible images` | P2 | DevOps (+ AI pour le verrou Python) | DOCK-01, DOCK-02, DOCK-04, DOCK-05, DOCK-06, DOCK-07, DOCK-13 | Bases épinglées par digest ; lock Python avec hashes ; `npm ci --ignore-scripts` évalué ; `COPY` explicite et `WORKDIR` dans l'ai-service (Hadolint DL3045 vert) ; tailles mesurées et consignées (entrée du benchmark) |
| T16 | `fix(logs): keep tokens and query strings out of access logs` | P2 | DevOps (Caddy) + Frontend | SEC-07 | Aucune occurrence de `token=` dans les logs Caddy après un parcours de réinitialisation (test) ; filtre de journalisation Caddy, ou jeton hors de l'URL |
| T17 | `chore(secrets): Docker secrets for critical keys, empty example secrets, remove Keycloak export` | P2 | DevOps | CMP-04 (P2), SEC-08 (~~P2~~ P3), SEC-09 (~~P2~~ P3) | `DOCUMENT_ENCRYPTION_KEY`, `INTERNAL_JWT_SECRET` et `POSTGRES_PASSWORD` absents de `docker inspect` ; `.env.example` sans valeur acceptée ; `docker/keycloak/` supprimé ; gitleaks vert |
| T18 | `chore(db): pin PostgreSQL, versioned config, read-only init, backup role, unprivileged provisioning` | P2 | DevOps | CMP-05, SEC-14, CMP-13 | Image épinglée par digest (avec DOCK-01) ; `postgresql.conf` versionné (journalisation) ; `init` en `:ro` ; `backup.sh` utilise un rôle `pg_read_all_data` ; `db-provision` avec `user: postgres` ; `restore-test.sh` vert |
| T19 | `refactor(user-service): remove from production or migrate to Flyway` | P2 | Backend — **DEC-3** | ARCH-05, SEC-12 | Décision tracée (ADR-0001, étape 1) ; plus de `ddl-auto: update` dans les images de prod |
| T20 | `ops(deploy): forced SSH command and fine-grained registry token` | P2 | DevOps | CI-10 | `authorized_keys` avec `command=…,restrict` ; une commande arbitraire via la clé CI échoue ; jeton GHCR à granularité fine, ou aucun jeton tant que les paquets restent publics |
| T21 | `perf(docker): CPU and PID limits validated by load test` | P2 | DevOps | CMP-03, CMP-09 | `cpus` et `pids_limit` fixés ; test k6 de DEPLOYMENT § 7 réussi ; temps de démarrage mesuré |
| T22 | `docs: align DOCKER.md and SECURITY.md with the code` | P2 | DevOps | ARCH-01, ARCH-02 | ✅ **Fait en phase 2** (non commité) : voir [`docs/DevOps/04-documentation-review.md`](../../DevOps/04-documentation-review.md). Reste : en-tête de `docker-compose.yml` et `start-services.sh` (ARCH-03, T26) |
| T23 | `feat(documents): antivirus scan and parser limits` | P2 | AI + DevOps — **DEC-6** | SEC-10 | ClamAV en sidecar sur un réseau isolé ; fichier EICAR refusé (test) ; limites Pillow et pypdf configurées |
| T24 | `feat(proxy): global rate limit at the edge` | P2 | DevOps | SEC-11 | Limite au niveau du proxy active même PostgreSQL arrêté (test en recette) |
| T25 | `ops(server): disk encryption and single-server risk acceptance` | P2 | DevOps + porteur — **DEC-7** | CMP-07, SEC-13 | Chiffrement de volume ou option fournisseur documenté ; RTO et RPO validés par le porteur ; snapshots du fournisseur activés |
| T26 | `chore: hygiene backlog` | P3 | Tous | ARCH-03, ARCH-04, ARCH-06, ARCH-07, DOCK-08, DOCK-09, DOCK-11, DOCK-12, CMP-08, CMP-10, SEC-15, SEC-16, CI-12, CI-14 | À découper au fil de l'eau. CI-13 retiré (faux positif) |
| **T27** | `fix(proxy): upgrade Caddy to the latest patch, pin it by digest and run it unprivileged` | **P1** | DevOps | CMP-15, CMP-12 | `caddy:2.11.9-alpine@sha256:…` (ou plus récent) dans `docker-compose.prod.yml` ; Trivy sur l'image : 0 CRITICAL, HIGH justifiés ; `user:` non-root avec `cap_add: [NET_BIND_SERVICE]` ; certificats renouvelés en recette ; smoke test vert |
| **T28** | `fix(ai): bump pypdf and assess chromadb advisories` | **P2** | AI | SEC-18 | `pypdf` ≥ 6.21.4 ; tests de l'analyse des pièces verts ; note d'applicabilité des CVE chromadb (mode embarqué) jointe, ou montée de version ; Trivy sur l'image à HEAD sans HIGH Python corrigeable |
| **T29** | `feat(ai): readiness health check covering PostgreSQL and the vector store` | **P2** | AI | CMP-14 | `/ai/health` (ou un `/ai/ready` utilisé par Compose) renvoie une erreur si PostgreSQL ou ChromaDB sont indisponibles ; test unitaire ; le LLM reste hors du healthcheck (mode dégradé voulu) |

**Couverture** : les 66 constats actifs sont rattachés à un ticket. DOCK-10 relève de T09, DOCK-07 de T15 (entrée du benchmark des images) et CMP-13 de T18.

## 7. Calendrier indicatif

| Période | Objectif | Tickets |
|---|---|---|
| **Jusqu'au 14 janvier 2027** (≈ 5 semaines, congés compris) | Présenter un état des lieux factuel et outillé ; corriger les quick wins démontrables (voir [`docs/DevOps/05-quick-wins.md`](../../DevOps/05-quick-wins.md)) | T27, T28, T01 (contrôles requis), T22 (fait), T17 (Keycloak, `.env.example`), DL3045 de T15 ; reconstruction et rescan des 8 images à HEAD ; conception de T04 en recette |
| Janvier – février 2027 | Socle de la V1 | T02, T04, T12, T13, T08, T10, T29 ; arbitrages DEC-1 à DEC-3 |
| Avant ouverture au public | Fermeture des P1 et des conditions Go/No-Go | T03, puis Go/No-Go |
| Après la V1 | Durcissement en profondeur et industrialisation | T05, T06, T07, T09, T11, T14, T15 (benchmark des images), T16, T18 à T21, T23 à T26 |

## 8. Critères Go/No-Go production

**No-Go si un seul de ces critères n'est pas rempli :**

1. ☐ Protections GitHub : `main` protégée, environnement `prod` avec approbation, tags `v*` protégés. *Vérifié en lecture seule le 9 décembre 2026 ; à confirmer par un administrateur (T01).*
2. ☐ `restore-test.sh` réussi depuis la **copie hors serveur**, moins de 30 jours avant l'ouverture ; clés `DOCUMENT_ENCRYPTION_KEY` et `BACKUP_PASSPHRASE` au coffre, vérifiées par deux personnes (T02).
3. ☐ AIPD validée et DPA archivés ; `DOCUMENT_ANALYSIS_ENABLED=false` sauf décision post-AIPD (T03).
4. ☐ Pipeline vert sur le SHA candidat : tests, Trivy sans CRITICAL **ni HIGH non justifié** sur les 8 images **et sur Caddy**, E2E vert (T08, T10, T27).
5. ☐ Smoke test de prod à 14/14 ; certificat valide ; seuls les ports 22, 80 et 443 ouverts (scan externe `nmap` du VPS).
6. ☐ Sonde de disponibilité et heartbeat des sauvegardes actifs, alerte testée (T12).
7. ☐ Runbook d'incident publié dans l'équipe (T13).
8. ☐ Retour arrière testé en recette au moins une fois, avec mesure du temps (T11, ou procédure manuelle chronométrée).

**Go conditionnel**, accepté par écrit par le porteur avec une date de correction : P2 non fermés parmi SEC-01, SEC-02, CMP-02, CI-02 et SEC-18. Leur risque n'est exploitable qu'après une première compromission, ou n'est pas atteignable dans la configuration de production (SEC-18 : analyse des pièces désactivée, ChromaDB embarqué). Il est réduit dès que T04 est en place.

## 9. Historique

| Version | Date | Changement |
|---|---|---|
| 1 | 2026-12-09 | Roadmap initiale : 61 constats, 26 tickets, 3 P0 |
| 2 | 2026-12-09 | Contre-audit : priorités reclassées (0 P0) ; T27 à T29 ajoutés (Caddy, dépendances Python, healthcheck de l'ai-service) ; CI-15 ajouté à T01, CMP-13 à T18, DOCK-13 à T15 ; CI-13 retiré de T26 ; CMP-11 fusionné dans T05 ; T22 fait ; répartition par pôle (§ 2) et décisions du porteur (§ 3) |
