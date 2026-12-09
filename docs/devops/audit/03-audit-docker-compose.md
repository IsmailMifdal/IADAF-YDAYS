# 03 — Audit Docker Compose et infrastructure

> Branche `207-audit-docker-devops`, commit `c0c70d8`. Fichiers analysés : [`docker-compose.yml`](../../../docker-compose.yml), [`docker-compose.override.yml`](../../../docker-compose.override.yml), [`docker-compose.prod.yml`](../../../docker-compose.prod.yml), [`deploy/Caddyfile`](../../../deploy/Caddyfile), [`deploy/caddy.d/`](../../../deploy/caddy.d/), [`docker/postgres/`](../../../docker/postgres/).
> Le fichier Compose effectif n'a pas été résolu (`docker compose config` non exécuté) : l'analyse repose sur la lecture des fichiers et des règles de fusion de Compose.

## 1. Exposition des ports

| Service | Dev (base + override) | Prod (base + prod) |
|---|---|---|
| caddy | — | `0.0.0.0:80`, `0.0.0.0:443/tcp+udp` |
| frontend | `127.0.0.1:3000` | **aucun** (`ports: !reset []`, contrôlé en CI) |
| postgres, discovery, gateway, services, ai | `127.0.0.1:<port>` | aucun |
| mailpit | `127.0.0.1:8025` | absent |

**Déjà traité** : en prod, seul Caddy est publié ; l'override de dev n'est jamais chargé grâce à `COMPOSE_FILE` dans le `.env` généré ([`generate-secrets.sh#L36`](../../../deploy/generate-secrets.sh#L36)). La documentation rappelle que Docker contourne `ufw` ([`DEPLOYMENT.md#L83-L85`](../../../DEPLOYMENT.md#L83-L85)).

## 2. Réseau

Un seul réseau `iadaf-network` (bridge, non `internal`) pour les 12 conteneurs ([`docker-compose.yml#L390-L392`](../../../docker-compose.yml#L390-L392), [`docker-compose.prod.yml#L55-L56`](../../../docker-compose.prod.yml#L55-L56)).

Conséquences (**Confirmé dans le code**) :
- Caddy, seul conteneur exposé à Internet, peut joindre directement `postgres:5432`, `discovery-service:8761` et chaque service métier.
- L'ai-service, qui analyse des fichiers non fiables (Pillow, pypdf), peut joindre Eureka et s'y enregistrer sous n'importe quel nom (voir SEC-02).
- Tous les conteneurs ont un accès sortant illimité à Internet (seuls l'ai-service, le frontend et Caddy en ont besoin).

Segmentation proposée :

```mermaid
flowchart LR
  subgraph edge["edge (bridge)"]
    Caddy
  end
  subgraph app["app (internal: true)"]
    Front[frontend]
    GW[api-gateway]
    Eureka[discovery]
    Svc["user / demarches / document / analytics / ai"]
  end
  subgraph data["data (internal: true)"]
    PG[(postgres)]
    Prov[db-provision]
  end
  subgraph egress["egress (bridge)"]
    AIout["ai-service (LLM, HF)"]
    FrontOut["frontend (Stripe, SMTP, Google)"]
  end
  Caddy --- Front
  Front --- GW
  GW --- Svc
  Svc --- Eureka
  Front --- PG
  Svc --- PG
  Prov --- PG
  AIout -.- Svc
  FrontOut -.- Front
```

## 3. Volumes

| Volume | Contenu | Sensibilité | Sauvegardé |
|---|---|---|---|
| `postgres_data` (ou `POSTGRES_DATA_PATH`) | Toute la base (pièces chiffrées, comptes, conversations) | **Élevée** | Oui, par `pg_dump` ([`backup.sh`](../../../deploy/backup.sh)) |
| `ai_vectorstore` | Index ChromaDB (fiches publiques) | Faible | Non (reconstruit) |
| `ai_model_cache` | Modèles Hugging Face (~450 Mo) | Faible | Non (retéléchargé) |
| `caddy_data` / `caddy_config` | Certificats et clé de compte ACME | Moyenne | Non (redemandés ; limite de débit Let's Encrypt) |
| Bind `./docker/postgres/init` | Scripts d'init | Faible | Dépôt git |
| Bind `./deploy/caddy.d` (`:ro`) | Basic auth de la recette (hash) | Moyenne | **Non versionné, non sauvegardé** |

Le bind `./docker/postgres/init` est monté **en lecture-écriture** ([`docker-compose.yml#L40`](../../../docker-compose.yml#L40)), contrairement à `provision.sql` (`:ro`, [`#L71`](../../../docker-compose.yml#L71)).

## 4. Durcissement des conteneurs

Recherche dans tout le dépôt de `cap_drop`, `security_opt`, `no-new-privileges`, `read_only`, `tmpfs`, `pids_limit` et `cpus` : **aucune occurrence** (Confirmé dans le code).

| Contrôle | État | Commentaire |
|---|---|---|
| Utilisateur non-root | ✅ 7/8 images ; ai-service rétrograde au démarrage | voir DOCK-03 |
| `cap_drop: [ALL]` | ❌ | Capacités par défaut de Docker conservées (`CHOWN`, `SETUID`, `NET_RAW`…) |
| `security_opt: [no-new-privileges:true]` | ❌ | |
| `read_only: true` + `tmpfs` | ❌ | Faisable pour les JVM (tmpfs `/tmp`), le frontend (`.next/cache`) et Caddy |
| `pids_limit` | ❌ | Pas de protection contre une fork bomb |
| Limites mémoire | ✅ prod uniquement ([`docker-compose.prod.yml#L30-L33`](../../../docker-compose.prod.yml#L30-L33)) | Total ≈ 6,6 Go pour un VPS de 8 Go |
| Limites CPU | ❌ | Contention documentée au démarrage (jusqu'à ~370 s) |
| Logs plafonnés | ✅ prod (json-file 10 Mo × 5) | Dev non plafonné (acceptable) |

## 5. Secrets

- **Déjà traité** : variables critiques exigées (`:?`) : `INTERNAL_JWT_SECRET`, `AUTH_SECRET`, `DOCUMENT_ENCRYPTION_KEY` partout ; en prod, en plus `POSTGRES_PASSWORD`, les six `*_DB_PASSWORD`, `OPENAI_API_KEY`, Stripe, SMTP, `DOMAIN` ([`docker-compose.prod.yml#L69`](../../../docker-compose.prod.yml#L69), [`#L80-L85`](../../../docker-compose.prod.yml#L80-L85), [`#L124`](../../../docker-compose.prod.yml#L124), [`#L140-L143`](../../../docker-compose.prod.yml#L140-L143)). Le `.env` est généré aléatoirement avec les droits 600 ([`generate-secrets.sh`](../../../deploy/generate-secrets.sh)).
- **Confirmé** : tous les secrets passent par des variables d'environnement (aucun `secrets:` Compose, aucun `*_FILE`). Ils sont lisibles par `docker inspect`, `/proc/<pid>/environ` et les processus enfants.
- **Confirmé** : `INTERNAL_JWT_SECRET` est injecté dans 7 conteneurs ([`docker-compose.yml#L115`](../../../docker-compose.yml#L115), [`#L165`](../../../docker-compose.yml#L165), [`#L211`](../../../docker-compose.yml#L211), [`#L243`](../../../docker-compose.yml#L243), [`#L278`](../../../docker-compose.yml#L278), [`#L313`](../../../docker-compose.yml#L313), [`#L355`](../../../docker-compose.yml#L355)). Voir SEC-01.
- En dev, les valeurs par défaut (`iadaf_password`, `dev-*-db`) sont acceptables car tous les ports sont sur la loopback.

## 6. Healthchecks, redémarrage et dépendances

- **Déjà traité** : healthcheck sur chaque service long, `restart: unless-stopped`, `depends_on` avec `service_healthy` / `service_completed_successfully`, `db-provision` en `restart: "no"`.
- `start_period` de 300 à 360 s ([`docker-compose.yml#L141`](../../../docker-compose.yml#L141), [`#L200`](../../../docker-compose.yml#L200)) : choix documenté, mais un service qui plante en boucle pendant cette fenêtre reste « starting » sans alerte.
- Caddy n'a pas de healthcheck ([`docker-compose.prod.yml#L36-L65`](../../../docker-compose.prod.yml#L36-L65)).
- La gateway ne dépend pas des services métier (choix assumé : préchargement LB).

## 7. PostgreSQL

- **Déjà traité** : un compte par service (`NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS`), propriétaire de son seul schéma, `REVOKE ALL ON SCHEMA … FROM PUBLIC`, `REVOKE CREATE ON DATABASE` (y compris aux comptes historiques), `lock_timeout`, rejoué de façon idempotente ([`provision.sql#L46-L126`](../../../docker/postgres/provision.sql#L46-L126)). Vérifié par [`tests/e2e/security.sh`](../../../tests/e2e/security.sh) (lecture croisée refusée, `COPY … TO PROGRAM` refusé).
- Image `postgres:16-alpine` à tag flottant : `docker compose pull` lors de chaque déploiement ([`deploy.sh#L64`](../../../deploy/deploy.sh#L64)) peut monter la version mineure sans décision explicite.
- Aucune configuration serveur versionnée (`postgresql.conf`, `log_connections`, `log_min_duration_statement`, `max_connections`, `ssl`). PostgreSQL 16 utilise `scram-sha-256` par défaut (**Non vérifiable statiquement** : dépend de l'initialisation du volume).
- Pas de TLS entre services et base : acceptable sur un hôte unique et un réseau interne, à réévaluer si la base sort du serveur.
- Valeur par défaut `iadaf_password` dans le fichier de base ([`docker-compose.yml#L33`](../../../docker-compose.yml#L33), [`#L61`](../../../docker-compose.yml#L61)), neutralisée en prod par `:?` (**Déjà traité** en prod).

## 8. Reverse proxy Caddy, HTTPS et en-têtes

| Contrôle | État | Preuve |
|---|---|---|
| TLS automatique Let's Encrypt, redirection HTTP → HTTPS (308) | ✅ | [`Caddyfile`](../../../deploy/Caddyfile), contrôle par [`smoke-test.sh#L35-L37`](../../../deploy/smoke-test.sh#L35-L37) |
| HTTP/3 (443/udp) | ✅ | [`docker-compose.prod.yml#L42`](../../../docker-compose.prod.yml#L42) |
| HSTS 1 an + `includeSubDomains` (sans `preload`) | ✅ | [`Caddyfile#L22`](../../../deploy/Caddyfile#L22) |
| nosniff, Referrer-Policy, Permissions-Policy, `-Server`, `-X-Powered-By` | ✅ | [`Caddyfile#L21-L33`](../../../deploy/Caddyfile#L21-L33) |
| CSP de secours (`?`) sans écraser la CSP à nonce du frontend | ✅ | [`Caddyfile#L30`](../../../deploy/Caddyfile#L30) |
| Limite du corps de requête 12 Mo | ✅ | [`Caddyfile#L17-L19`](../../../deploy/Caddyfile#L17-L19) |
| `X-Forwarded-For` réécrit (limitation de débit fiable) | ✅ (comportement par défaut de Caddy) | [`Caddyfile#L35-L38`](../../../deploy/Caddyfile#L35-L38) |
| Accès restreint à la recette (basic auth, `noindex`) | ✅ exemple versionné, validé en CI | [`staging.caddy.example`](../../../deploy/caddy.d/staging.caddy.example), [`ci.yml#L124-L137`](../../../.github/workflows/ci.yml#L124-L137) |
| Logs d'accès JSON incluant l'URI complète (query string) | ⚠️ | [`Caddyfile#L40-L43`](../../../deploy/Caddyfile#L40-L43) : voir SEC-07 |
| Limitation de débit au niveau du proxy | ❌ | uniquement applicative (SEC-11) |
| Version TLS minimale / suites | Défauts Caddy (TLS 1.2+) | **Non vérifiable statiquement**, à contrôler (`testssl.sh`) |

## 9. Différences développement / production

| Aspect | Dev | Prod |
|---|---|---|
| Images | build local | GHCR, `IMAGE_TAG` = SHA (fallback `latest`) |
| Ports | loopback | 80/443 Caddy |
| TLS | aucun | Let's Encrypt |
| Secrets | défauts `dev-*` acceptés | exigés |
| Limites mémoire / logs | aucune | oui |
| Pré-vérification des pièces | activée | désactivée par défaut (AIPD) |
| Profil Spring | aucun | **aucun non plus** (ARCH-07) |
| SMTP | Mailpit | fournisseur réel |

## 10. Risques liés au serveur unique

Documentés par l'équipe ([`DEPLOYMENT.md#L416-L423`](../../../DEPLOYMENT.md#L416-L423)) : pas de haute disponibilité, RTO d'environ 15 min plus le démarrage (~6 min), RPO de 24 h (sauvegarde quotidienne). S'y ajoutent :
- les sauvegardes locales sur le même disque tant que `BACKUP_RCLONE_REMOTE` n'est pas défini ;
- les mises à jour système (`unattended-upgrades`) et le redémarrage du démon Docker coupent tout le service ;
- la saturation du disque (pièces en base, logs, images de plusieurs Go) arrête PostgreSQL ;
- le compte `deploy`, membre du groupe `docker`, équivaut à root : une compromission de la clé SSH de la CI donne le serveur entier (voir CI-10).

## 11. Constats

Légende : **S** = faille de sécurité potentielle, **F** = fiabilité, **B** = bonne pratique.

| ID | Priorité | Composant | Problème | Preuve | Impact | Recommandation | Statut CSV |
|---|---|---|---|---|---|---|---|
| CMP-01 | P1 | Tous conteneurs (S) | Aucun durcissement runtime : ni `cap_drop`, ni `no-new-privileges`, ni `read_only`, ni `pids_limit` (Confirmé dans le code) | [`docker-compose.yml`](../../../docker-compose.yml), [`docker-compose.prod.yml`](../../../docker-compose.prod.yml) (aucune occurrence) | Une RCE dans un conteneur (ex. parsing de PDF dans l'ai-service) dispose de toutes les capacités par défaut et d'un système de fichiers modifiable ; escalade facilitée | Ancre `x-hardening` dans la surcouche prod : `cap_drop: [ALL]`, `security_opt: [no-new-privileges:true]`, `read_only: true` + `tmpfs: [/tmp]`, `pids_limit: 256` ; ré-ajouter seulement les capacités nécessaires (Caddy : `NET_BIND_SERVICE` ; ai-service : `CHOWN`, `SETUID`, `SETGID` tant que DOCK-03 n'est pas traité ; postgres : à valider). Tester en recette | Aucun CSV disponible |
| CMP-02 | ~~P1~~ **P2** | Réseau (S) | Réseau unique plat : le proxy exposé joint directement PostgreSQL, Eureka et tous les services ; sortie Internet ouverte pour tous | [`docker-compose.yml#L390-L392`](../../../docker-compose.yml#L390-L392) | Aucun confinement latéral après compromission de Caddy, du frontend ou de l'ai-service | Réseaux `edge`, `app` (`internal: true`), `data` (`internal: true`) comme au § 2 ; sortie Internet réservée aux conteneurs qui en ont besoin | Aucun CSV disponible |
| CMP-03 | P2 | Ressources (F) | Aucune limite CPU ni PID ; limites mémoire en prod seulement | [`docker-compose.prod.yml#L30-L33`](../../../docker-compose.prod.yml#L30-L33) | Un service emballé (LLM, embeddings, JVM en GC) affame les autres ; démarrage à froid très long | `cpus:` par service (ex. 1,0 pour l'ai-service, 0,5–0,75 pour les JVM), `pids_limit`, réservations mémoire ; valider avec le test de charge k6 documenté | Aucun CSV disponible |
| CMP-04 | P2 | Secrets (S) | Secrets passés en variables d'environnement, sans `secrets:` Compose ni `*_FILE` | [`docker-compose.yml#L113-L126`](../../../docker-compose.yml#L113-L126), etc. | Exposition via `docker inspect`, `/proc/*/environ`, dumps et diagnostics ; secrets du superutilisateur présents dans `db-provision` | Migrer progressivement vers `secrets:` (fichiers montés dans `/run/secrets`) pour `DOCUMENT_ENCRYPTION_KEY`, `INTERNAL_JWT_SECRET`, `POSTGRES_PASSWORD` ; Spring : `spring.config.import=configtree:/run/secrets/` | Aucun CSV disponible |
| CMP-05 | P2 | PostgreSQL (F/B) | Tag flottant tiré à chaque déploiement ; aucun `postgresql.conf` versionné (journalisation, connexions) ; dossier `init` monté en écriture | [`docker-compose.yml#L28`](../../../docker-compose.yml#L28), [`#L40`](../../../docker-compose.yml#L40), [`deploy.sh#L64`](../../../deploy/deploy.sh#L64) | Montée de version mineure non maîtrisée ; peu de traces en cas d'incident | Épingler `postgres:16.x-alpine@sha256` ; monter `init` en `:ro` ; versionner un fichier de configuration (`log_connections`, `log_disconnections`, `log_min_duration_statement`, `max_connections`) | Aucun CSV disponible |
| CMP-06 | P2 | Images prod (F/S) | `IMAGE_TAG` retombe sur `latest` s'il est vide ; `generate-secrets.sh` le laisse vide ; `latest` est poussé depuis `main` **avant** l'approbation de prod | [`docker-compose.prod.yml#L94-L135`](../../../docker-compose.prod.yml#L94-L135), [`generate-secrets.sh#L46`](../../../deploy/generate-secrets.sh#L46), [`ci.yml#L194-L197`](../../../.github/workflows/ci.yml#L194-L197) | Un `docker compose pull` manuel déploie une image non approuvée | Remplacer `${IMAGE_TAG:-latest}` par `${IMAGE_TAG:?…}` ; déplacer `latest` dans le job de déploiement prod ou le supprimer | Aucun CSV disponible |
| CMP-07 | P2 | Hôte unique (F) | Point unique de défaillance ; RPO 24 h ; sauvegarde locale sur le même disque tant qu'aucun remote n'est configuré | [`DEPLOYMENT.md#L416-L423`](../../../DEPLOYMENT.md#L416-L423), [`backup.sh#L67-L72`](../../../deploy/backup.sh#L67-L72) | Indisponibilité ou perte de données en cas de panne disque ou serveur | Accepté pour la V1 si : remote hors serveur obligatoire (SEC-05), snapshots du fournisseur, RTO et RPO formalisés et testés | Aucun CSV disponible |
| CMP-08 | P3 | Caddy (F/B) | Pas de healthcheck ; configuration de sécurité de la recette hors git (non sauvegardée) ; hash du mot de passe généré avec `--plaintext` (historique du shell) | [`docker-compose.prod.yml#L36-L65`](../../../docker-compose.prod.yml#L36-L65), [`staging.caddy.example#L5`](../../../deploy/caddy.d/staging.caddy.example#L5) | Panne silencieuse du proxy ; mot de passe d'équipe dans `~/.bash_history` | Healthcheck (`wget` sur l'endpoint admin ou `/`) ; saisir le mot de passe sans le passer en argument (variable lue par `read -s`) | Aucun CSV disponible |
| CMP-09 | P3 | Healthchecks (F) | `start_period` de 300 à 360 s | [`docker-compose.yml#L141`](../../../docker-compose.yml#L141), [`#L200`](../../../docker-compose.yml#L200) | Détection tardive des crash loops | Revoir après les limites CPU (CMP-03) et une éventuelle optimisation du démarrage des JVM (CDS, lazy init) | Aucun CSV disponible |
| CMP-10 | P3 | Frontend (S) | `AUTH_TRUST_HOST=true` codé en dur | [`docker-compose.yml#L357`](../../../docker-compose.yml#L357) | Sûr derrière Caddy (un seul site) ; dangereux si le frontend était exposé autrement | Documenter la dépendance ; garder `AUTH_URL` explicite (déjà fait) | Aucun CSV disponible |
| CMP-11 | ~~P3~~ **doublon** | PostgreSQL (S) | Connexions SQL sans TLS | [`docker-compose.yml#L164`](../../../docker-compose.yml#L164), [`#L210`](../../../docker-compose.yml#L210), [`#L353`](../../../docker-compose.yml#L353) | Faible sur un hôte unique ; sniffable par un conteneur compromis du même réseau | Réglé en grande partie par CMP-02 ; TLS si la base est déportée | Aucun CSV disponible |

## 12. Commandes de vérification proposées (non exécutées)

```bash
# Compose effectif de prod, sans démarrer de conteneur (avec un .env de test, jamais celui de prod)
docker compose -f docker-compose.yml -f docker-compose.prod.yml config > /tmp/compose-prod.yml
# Contrôle de configuration (Trivy misconfig / Checkov) sur le Compose effectif
docker run --rm -v /tmp:/src aquasec/trivy:0.74.0 config /src/compose-prod.yml
# TLS du domaine de recette (depuis un poste externe)
docker run --rm drwetter/testssl.sh recette.<domaine>
```

## Contre-audit (phase 2, 9 décembre 2026)

Relecture critique détaillée dans [`docs/DevOps/01-contre-audit.md`](../../DevOps/01-contre-audit.md). Les identifiants sont conservés ; une priorité barrée indique la valeur de phase 1.

| ID | Phase 1 | Phase 2 | Motif |
|---|---|---|---|
| CMP-02 | P1 | ~~P1~~ **P2** | Reclassé P2 : durcissement en profondeur, exploitable seulement depuis un conteneur déjà compromis. Absorbe CMP-11. |
| CMP-05 | P2 | P2 | Nuancé : le volet « tag flottant » est un doublon de DOCK-01 et lui est rattaché. |
| CMP-11 | P3 | ~~P3~~ **doublon** | Fusionné dans CMP-02 (même hypothèse : attaquant déjà présent sur le réseau interne). |

**Nouveaux constats** (preuves et recommandations dans le contre-audit) :

| ID | Priorité | Constat |
|---|---|---|
| CMP-12 | P2 | Caddy, seul conteneur exposé à Internet, tourne en root (image officielle sans `USER`, aucun `user:` ni `cap_drop`) |
| CMP-13 | P3 | `db-provision` exécute `psql` en root (conteneur éphémère, sans port) |
| CMP-14 | P2 | `/ai/health` répond toujours UP, sans vérifier PostgreSQL, ChromaDB ni le LLM : `--wait`, Eureka et le smoke test peuvent déclarer sain un ai-service inutilisable |
| CMP-15 | P1 | Image Caddy `2.11.4-alpine` en retard de 5 correctifs (2.11.9 publiée le 13/11) : Trivy relève 1 CRITICAL (paquet système) et 40 HIGH, dont 28 dans le binaire `caddy` |
