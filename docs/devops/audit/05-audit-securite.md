# 05 — Audit sécurité et exploitation

> Branche `207-audit-docker-devops`, commit `c0c70d8`. Analyse statique du code, des configurations et de la documentation.
> Aucun test d'intrusion, aucun accès serveur, aucun accès aux réglages GitHub. Les éléments qui en dépendent sont marqués **Non vérifiable statiquement**.
> Contexte de données : pièces d'identité, titres de séjour, avis d'imposition et données de santé d'un public vulnérable ([`docs/rgpd/aipd-preparation.md`](../../rgpd/aipd-preparation.md)).

## 1. Authentification et autorisation entre services

### Modèle implémenté (Déjà traité, solide)

- L'authentification des personnes est portée par le frontend (Auth.js v5, sessions JWT 7 jours, bcrypt 12 tours, révocation via `sessions_revoked_at`).
- Pour chaque appel au backend, le frontend signe un **JWT HS256 de 60 s** (`iss=iadaf-frontend`, `aud=iadaf-backend`, `sub`, `scope`) ([`front/src/app/lib/aiService.ts`](../../../front/src/app/lib/aiService.ts)).
- La gateway valide la signature, `iss`, `aud` et `exp` ; l'algorithme est imposé (HS256) ; une clé de moins de 32 octets empêche le démarrage ([`SecurityConfig.java#L45-L84`](../../../api-gateway/src/main/java/com/iadaf/gateway/config/SecurityConfig.java#L45-L84)).
- Chaque service revalide le jeton (Spring Resource Server, PyJWT avec `algorithms=["HS256"]`, `require exp/iss/aud`) ([`security.py#L36-L52`](../../../ai-service/app/core/security.py#L36-L52)).
- `X-User-Id` envoyé par l'appelant est supprimé, puis réécrit à partir du `sub` ([`UserIdentityFilter.java`](../../../api-gateway/src/main/java/com/iadaf/gateway/filter/UserIdentityFilter.java)).
- Scopes dédiés : `account:erase` (lié au `sub`), `admin`, `analytics:read`.
- Tests : jeton absent, signature forgée, expiré, mauvais émetteur ou audience, `alg: none`, `X-User-Id` forgé ([`tests/e2e/security.sh`](../../../tests/e2e/security.sh), tests unitaires `TestTokens`).

### Faiblesses

- **Clé symétrique partagée (SEC-01)** : la même clé `INTERNAL_JWT_SECRET` sert à **signer et à vérifier**, et elle est injectée dans 7 conteneurs. N'importe lequel peut donc **émettre** un jeton valide pour n'importe quel utilisateur et n'importe quel scope (`account:erase`, `admin`). Il suffit donc de compromettre l'ai-service, qui analyse des fichiers fournis par les utilisateurs, pour usurper n'importe quel compte auprès des autres services. `SECURITY.md` décrit le frontend comme la frontière de confiance ([`#L189-L191`](../../../SECURITY.md#L189-L191)), mais pas cette conséquence.
- **Registre Eureka ouvert (SEC-02)** : `discovery-service` n'embarque pas Spring Security ([`pom.xml#L22`](../../../discovery-service/pom.xml#L22)) ; tout conteneur du réseau peut enregistrer une instance `DEMARCHES-SERVICE` ou `DOCUMENT-SERVICE`. La gateway lui transmettrait alors des requêtes porteuses de jetons valides (rejouables pendant 60 s) et de pièces. Exploitation conditionnée à une première compromission sur le réseau Docker (**Risque potentiel**).

## 2. Secrets et variables d'environnement

| Secret | Porteurs (conteneurs) | Génération | Commentaire |
|---|---|---|---|
| `INTERNAL_JWT_SECRET` | frontend, gateway, ai, user, demarches, document, analytics | `openssl rand -hex 32` | Voir SEC-01 |
| `AUTH_SECRET` | frontend | `openssl rand -base64 32` | Valeur d'exemple de longueur acceptable dans `.env.example` (SEC-09) |
| `DOCUMENT_ENCRYPTION_KEY` | document-service seul ✅ | `openssl rand -base64 32` | À conserver hors serveur (documenté) |
| `POSTGRES_PASSWORD` (superutilisateur) | postgres, db-provision | `openssl rand -hex 24` | Utilisé aussi par les sauvegardes |
| `*_DB_PASSWORD` (6) | un service chacun ✅ | `openssl rand -hex 24` | Rotation = changer le `.env` et redémarrer (documenté) |
| `OPENAI_API_KEY` | ai-service seul ✅ | fournisseur | Plafond de dépense recommandé (documenté) |
| `STRIPE_*`, `SMTP_URL`, `AUTH_GOOGLE_*` | frontend seul ✅ | fournisseurs | |
| `BACKUP_PASSPHRASE` | hôte (scripts) | `openssl rand -base64 32` | À conserver hors serveur |
| `DEPLOY_SSH_KEY`, `DEPLOY_KNOWN_HOSTS` | GitHub Environments | `ssh-keygen` | CI-10 |

**Déjà traité** : `.env`, `*.env` et `deploy/caddy.d/*.caddy` sont ignorés par git ([`.gitignore`](../../../.gitignore)) ; `generate-secrets.sh` ne remplace jamais un `.env` existant et applique `umask 077` ; les secrets sont exigés en prod ; les `.dockerignore` excluent `.env`.

**Constaté** : un export Keycloak inutilisé (Keycloak a été retiré) est versionné avec un secret client par défaut et des identifiants de test en clair ([`docker/keycloak/realm-export.json#L84`](../../../docker/keycloak/realm-export.json#L84)). Les valeurs ne sont pas reproduites ici (SEC-08).

Aucun secret réel n'a été trouvé dans les fichiers versionnés examinés. Le fichier `.env` local présent sur le poste (ignoré par git) **n'a pas été lu**.

## 3. Comptes et permissions PostgreSQL

**Déjà traité, au-delà de l'état de l'art pour un projet de cette taille** : un rôle par service, sans privilège d'administration, propriétaire de son seul schéma ; `REVOKE` sur `public` et sur `CREATE DATABASE` ; vérifications automatisées (lecture croisée, `COPY … TO PROGRAM`, superutilisateur non utilisé par les services) ([`provision.sql`](../../../docker/postgres/provision.sql), [`security.sh`](../../../tests/e2e/security.sh)).

Points restants :
- `user-service` en `ddl-auto: update` : Hibernate modifie le schéma `profiles` au démarrage, hors de toute migration versionnée ([`user-service/.../application.yml#L11`](../../../user-service/src/main/resources/application.yml#L11)) (SEC-12). Les autres services utilisent Flyway avec `validate` ou `none`.
- Sauvegarde, restauration et rejeu des effacements utilisent le **superutilisateur** ([`backup.sh#L37`](../../../deploy/backup.sh#L37), [`#L55`](../../../deploy/backup.sh#L55)) (SEC-14).
- Valeurs par défaut `iadaf_user` / `iadaf_password` dans les `application.yml` et dans [`front/src/app/lib/db.ts#L10-L12`](../../../front/src/app/lib/db.ts#L10-L12) : sans effet en Compose (surchargées), mais à retirer pour éviter un démarrage silencieux avec des identifiants faibles hors Compose.

## 4. Chiffrement des données

| Donnée | En transit | Au repos |
|---|---|---|
| Trafic utilisateur | TLS (Caddy) ✅ | — |
| Pièces déposées | HTTP interne | **AES-256-GCM applicatif**, IV aléatoire, AAD = id du document, SHA-256 vérifié ✅ |
| Comptes, conversations IA, démarches, ventes | HTTP et SQL internes, sans TLS | **En clair** dans le volume PostgreSQL ; chiffrement du disque du VPS **non vérifiable** |
| Sauvegardes | rclone en HTTPS | GnuPG AES-256 symétrique ✅ (+ pièces doublement chiffrées) |
| Mots de passe | — | bcrypt 12 ✅ ; jetons de réinitialisation : SHA-256 seul stocké ✅ |
| Clés de limitation de débit (IP, e-mail) | — | HMAC ✅ |

## 5. Sauvegardes et restauration

**Implémenté (Déjà traité)** : [`backup.sh`](../../../deploy/backup.sh) (pg_dump custom → gpg AES-256 via descripteur de fichier, sans clair sur disque, contrôle de taille, SHA-256, rétention 14 jours, copie rclone optionnelle) ; [`restore-test.sh`](../../../deploy/restore-test.sh) (restauration dans un PostgreSQL jetable `--network none`, contrôle des tables, des migrations Flyway et des pièces orphelines) ; [`replay-erasures.sh`](../../../deploy/replay-erasures.sh) (rejeu RGPD des suppressions de comptes après restauration) ; sauvegarde automatique avant chaque déploiement.

**Non vérifiable statiquement** : présence des crons, du remote hors serveur et des sondes de heartbeat ; résultat d'un `restore-test.sh` réel ; conservation des clés `DOCUMENT_ENCRYPTION_KEY` et `BACKUP_PASSPHRASE` dans un coffre (SEC-05).

**Points d'attention** :
- La copie hors serveur est **facultative** dans le script ([`backup.sh#L67`](../../../deploy/backup.sh#L67)) : sans elle, la sauvegarde partage le disque du serveur.
- La procédure de restauration écrit le dump **déchiffré** dans `/tmp/restore.dump` avant `shred` ([`DEPLOYMENT.md#L383-L388`](../../../DEPLOYMENT.md#L383-L388)) : des données personnelles en clair sur le disque pendant l'opération (SEC-17).
- `caddy_data` et le dossier `deploy/caddy.d/` ne sont pas sauvegardés (choix documenté pour le premier).

## 6. Journaux et risques de fuite

| Source | Contenu à risque | Preuve |
|---|---|---|
| Caddy (JSON, stdout) | URI complète avec query string : **jeton de réinitialisation de mot de passe** (`/reinitialiser-mot-de-passe?token=…`), jeton de désinscription, adresses IP | [`Caddyfile#L40-L43`](../../../deploy/Caddyfile#L40-L43), [`passwordReset.ts#L82`](../../../front/src/app/lib/passwordReset.ts#L82) |
| api-gateway `LoggingFilter` (INFO) | URI complète de chaque requête et réponse, query string comprise | [`LoggingFilter.java#L20-L27`](../../../api-gateway/src/main/java/com/iadaf/gateway/filter/LoggingFilter.java#L20-L27) |
| frontend | `console.error(…, error)` sur les erreurs de mot de passe : objets d'erreur bruts (pas de mot de passe ni d'e-mail repérés) | [`password/route.ts#L66`](../../../front/src/app/api/account/password/route.ts#L66) |
| Rétention | json-file 10 Mo × 5 par conteneur, local, sans centralisation ni contrôle d'accès dédié | [`docker-compose.prod.yml#L16-L21`](../../../docker-compose.prod.yml#L16-L21) |

Le jeton de réinitialisation est à usage unique et valable 30 min : le risque reste limité (**Risque potentiel**). Les logs sont toutefois une donnée personnelle (IP) à intégrer au registre des traitements.

## 7. Supervision, monitoring et alerting

- **Dans le dépôt** : healthchecks Docker, `/api/health` public (DB seulement), smoke test, Actuator `health` sans détail. Aucun export de métriques (Prometheus, Micrometer), aucun agrégateur de logs, aucune règle d'alerte, aucun tableau de bord (**Confirmé**).
- **Dans la documentation** : sonde externe sur `/api/health`, heartbeat des sauvegardes, alerte disque à 80 %, e-mails Let's Encrypt ([`DEPLOYMENT.md#L213-L221`](../../../DEPLOYMENT.md#L213-L221)) (**Non vérifiable statiquement**).
- Pas de détection d'anomalies de sécurité : pics de 401 ou 429, tentatives de connexion, erreurs de signature JWT.

## 8. Gestion des incidents et continuité

- Le dépôt ne contient **aucune procédure de réponse à incident de sécurité** : qualification, confinement (rotation de `INTERNAL_JWT_SECRET`, `AUTH_SECRET`, clés tierces), conservation des preuves, **notification à la CNIL sous 72 h** (art. 33 RGPD) et information des personnes (art. 34) (**Confirmé** : recherche sans résultat dans `docs/`, `SECURITY.md`, `DEPLOYMENT.md`, `TROUBLESHOOTING.md`).
- Continuité : reprise documentée (DEPLOYMENT § 9, RTO d'environ 15 min plus le démarrage), serveur unique (CMP-07). [`TROUBLESHOOTING.md`](../../../TROUBLESHOOTING.md) couvre des pannes techniques.
- Organisation : un seul `CODEOWNERS` pour tout le dépôt ([`.github/CODEOWNERS`](../../../.github/CODEOWNERS)) : point de défaillance humain pour les approbations de prod et l'accès au coffre (SEC-15).

## 9. Mise à jour des dépendances

**Déjà traité** : politique documentée « versions mûres », socle récent (Spring Boot 4.0.8, Spring Cloud 2025.1.3, Node 24 LTS, FastAPI 0.142), épinglages correctifs (Tomcat, BouncyCastle, Jackson, Pillow, pypdf), LangChain retiré, `npm audit` en CI.
**Manquant** : automatisation (CI-08), verrouillage Python (DOCK-05), re-scan des images en production (CI-01).

## 10. Services exposés publiquement

| Point exposé | Protection |
|---|---|
| `https://<DOMAIN>/*` (Next.js) | CSP à nonce, protection des routes (`proxy.ts`), limitation de débit applicative, Zod côté serveur |
| `/api/stripe/webhook` | Signature HMAC Stripe, idempotence (exclu de la basic auth en recette) |
| `/api/health` | Aucune information divulguée, `no-store` |
| `/api/ai/*` (proxy) | Liste blanche de chemins, en-têtes filtrés, quotas anonyme et connecté, plafond global quotidien |
| Upload de pièces | Taille ≤ 10 Mo (12 Mo au proxy), type réel par magic bytes, chiffrement, cloisonnement par utilisateur ; **pas d'antivirus** (documenté) |
| SSH 22 | Clé uniquement, root interdit (documenté, non vérifiable) |

Swagger et ReDoc de l'ai-service sont actifs ([`main.py#L134-L135`](../../../ai-service/app/main.py#L134-L135)) mais ne sont pas routés par la gateway (`/docs` est hors de `/ai/**`) : joignables seulement depuis le réseau Docker (SEC-16).

## 11. Constats

| ID | Priorité | Composant | Problème | Preuve | Impact | Recommandation | Statut CSV |
|---|---|---|---|---|---|---|---|
| SEC-05 | ~~P0~~ **P1 Go/No-Go** | Sauvegardes | **Non vérifiable statiquement** : copie hors serveur (facultative dans le script), crons, heartbeat, `restore-test.sh` réussi, clés dans un coffre | [`backup.sh#L67-L72`](../../../deploy/backup.sh#L67-L72), [`DEPLOYMENT.md#L190-L202`](../../../DEPLOYMENT.md#L190-L202), [`#L408-L410`](../../../DEPLOYMENT.md#L408-L410) | Perte définitive de données personnelles et de pièces en cas de sinistre | Go/No-Go : preuve d'un `restore-test.sh` réussi depuis la copie distante, remote configuré, crons et heartbeats actifs, clés dans le coffre de l'équipe | Aucun CSV disponible |
| SEC-06 | ~~P0~~ **P1 Go/No-Go** | Conformité RGPD | **Non vérifiable statiquement** : l'AIPD est en préparation, alors que le projet la déclare lui-même requise avant l'ouverture du stockage des pièces (pas seulement de leur analyse) | [`SECURITY.md#L300-L302`](../../../SECURITY.md#L300-L302), [`aipd-preparation.md#L1-L7`](../../rgpd/aipd-preparation.md#L1-L7), [`DEPLOYMENT.md#L404-L406`](../../../DEPLOYMENT.md#L404-L406) | Mise en production non conforme d'un traitement à risque élevé | Go/No-Go : AIPD formelle (outil PIA de la CNIL) validée, DPA archivés, `DOCUMENT_ANALYSIS_ENABLED=false` vérifié sur le serveur | Aucun CSV disponible |
| SEC-01 | ~~P1~~ **P2** | Jetons internes | Clé HS256 unique, partagée par 7 conteneurs qui peuvent tous signer pour n'importe quel utilisateur ou scope | [`docker-compose.yml#L115`](../../../docker-compose.yml#L115), [`#L165`](../../../docker-compose.yml#L165), [`#L211`](../../../docker-compose.yml#L211), [`#L243`](../../../docker-compose.yml#L243), [`#L278`](../../../docker-compose.yml#L278), [`#L313`](../../../docker-compose.yml#L313), [`#L355`](../../../docker-compose.yml#L355) | La compromission d'un seul service (ex. ai-service via un fichier piégé) donne l'accès à tous les comptes, l'effacement et l'administration | Signature asymétrique (EdDSA ou ES256) : clé privée dans le frontend seul, clé publique dans la gateway et les services ; `kid` et procédure de rotation ; à terme, audiences distinctes par service | Aucun CSV disponible |
| SEC-02 | ~~P1~~ **P2** | Eureka | Registre sans authentification sur un réseau plat | [`discovery-service/pom.xml#L22`](../../../discovery-service/pom.xml#L22), [`docker-compose.yml#L390-L392`](../../../docker-compose.yml#L390-L392) | Détournement de trafic (jetons, pièces) par l'enregistrement d'une fausse instance | Authentification sur Eureka (Spring Security + identifiants par service), segmentation (CMP-02) ; ou routes statiques sans registre (alternative documentée dans `03c`) | Aucun CSV disponible |
| SEC-03 | P1 | Supervision | Aucune métrique, aucune alerte, aucune centralisation de logs dans le dépôt ; sondes externes seulement documentées | [`DEPLOYMENT.md#L213-L221`](../../../DEPLOYMENT.md#L213-L221) | Incidents (panne, saturation, attaque) détectés par les utilisateurs ; traces perdues après 50 Mo | Minimum V1 : sonde externe et heartbeat avec alertes vers l'équipe, alerte disque, `docker events` ou cAdvisor ; ensuite Prometheus/Grafana ou équivalent léger, logs centralisés avec rétention définie | Aucun CSV disponible |
| SEC-04 | P1 | Incidents | Pas de procédure de réponse à incident ni de notification de violation (CNIL 72 h) | Recherche sans résultat (§ 8) | Retard ou absence de notification légale ; confinement improvisé | Runbook d'incident : contacts, rotation de secrets, conservation des logs, modèle de notification CNIL, registre des violations | Aucun CSV disponible |
| SEC-07 | P2 | Journaux | Jetons de réinitialisation et de désinscription, et URI complètes, dans les logs Caddy et gateway | [`Caddyfile#L40-L43`](../../../deploy/Caddyfile#L40-L43), [`LoggingFilter.java#L20-L27`](../../../api-gateway/src/main/java/com/iadaf/gateway/filter/LoggingFilter.java#L20-L27) | Réutilisation d'un lien valide par quiconque lit les logs | Caddy : `log { format filter { request>uri query { delete token } } }` (ou `request>uri` remplacé ; syntaxe de l'encodeur `filter` à valider avec `caddy validate` sur la 2.11) ; gateway : journaliser le chemin sans query, passer en `DEBUG` | Aucun CSV disponible |
| SEC-08 | ~~P2~~ **P3** | Dépôt | Export Keycloak inutilisé, versionné avec un secret client et des identifiants de test | [`docker/keycloak/realm-export.json#L84`](../../../docker/keycloak/realm-export.json#L84) | Faux positifs des scanners de secrets, risque de réutilisation | Supprimer le fichier (il reste dans l'historique) ; vérifier qu'aucune valeur n'est réutilisée ailleurs | Aucun CSV disponible |
| SEC-09 | ~~P2~~ **P3** | Configuration | `.env.example` (racine et front) contient pour `AUTH_SECRET` une valeur descriptive assez longue pour être acceptée ; `cp .env.example .env` est la procédure de démarrage documentée | [`.env.example#L42`](../../../.env.example#L42), [`front/.env.example#L10`](../../../front/.env.example#L10), [`STARTUP-GUIDE.md`](../../../STARTUP-GUIDE.md) | Si un environnement partagé (démo, recette montée à la main) est lancé ainsi, des sessions peuvent être forgées avec une clé publique | Laisser `AUTH_SECRET=` vide (le Compose échoue alors avec `:?`) ou rejeter au démarrage toute valeur connue | Aucun CSV disponible |
| SEC-10 | P2 | Pièces déposées | Pas d'antivirus ; fichiers non fiables analysés dans le même processus que l'API (Pillow, pypdf) | [`SECURITY.md#L300-L302`](../../../SECURITY.md#L300-L302), [`ai-service/app/documents/`](../../../ai-service/app/documents/) | Fichier malveillant retéléchargé par l'utilisateur ; exploitation d'une faille de parseur (amplifiée par SEC-01) | ClamAV en sidecar sur un réseau isolé ; limites de décompression et de pixels (Pillow `MAX_IMAGE_PIXELS`) ; à terme, analyse dans un worker isolé | Aucun CSV disponible |
| SEC-11 | P2 | Limitation de débit | Uniquement applicative, en « échec ouvert » si PostgreSQL ne répond pas ; rien au niveau du proxy | [`SECURITY.md#L270-L271`](../../../SECURITY.md#L270-L271) | Pendant un incident DB, aucune limite sur la connexion, l'inscription ni le LLM (coût) | Limite globale au niveau de Caddy (module `rate_limit`, image personnalisée) ou fail2ban sur les logs ; plafond de dépense chez le fournisseur LLM (documenté) | Aucun CSV disponible |
| SEC-12 | P2 | user-service | `ddl-auto: update` en production | [`user-service/.../application.yml#L11`](../../../user-service/src/main/resources/application.yml#L11) | Schéma modifié sans revue, ni migration, ni retour arrière | Flyway + `validate` comme les autres services, ou retrait du service (ARCH-05) | Aucun CSV disponible |
| SEC-13 | P2 | Données au repos | Données personnelles hors pièces (comptes, conversations, démarches) en clair dans le volume ; chiffrement disque du VPS non documenté | [`DEPLOYMENT.md#L31-L41`](../../../DEPLOYMENT.md#L31-L41) | Exposition en cas d'accès au disque ou au snapshot chez l'hébergeur | Chiffrement de volume (LUKS) ou option fournisseur ; documenter dans l'AIPD | Aucun CSV disponible |
| SEC-14 | P3 | PostgreSQL | Sauvegardes et restauration avec le superutilisateur | [`backup.sh#L37`](../../../deploy/backup.sh#L37), [`#L55`](../../../deploy/backup.sh#L55) | Privilège plus large que nécessaire pour un dump | Rôle `iadaf_backup` avec `pg_read_all_data` (PG ≥ 14) | Aucun CSV disponible |
| SEC-15 | P3 | Organisation | Un seul propriétaire de code et un seul approbateur de prod | [`.github/CODEOWNERS`](../../../.github/CODEOWNERS) | Blocage des mises en prod et des correctifs urgents en son absence | Suppléant désigné pour l'environnement `prod` et pour le coffre | Aucun CSV disponible |
| SEC-16 | P3 | ai-service | Swagger et ReDoc actifs (réseau interne) | [`main.py#L134-L135`](../../../ai-service/app/main.py#L134-L135) | Cartographie de l'API facilitée après une intrusion | `docs_url=None` en prod (variable d'environnement) | Aucun CSV disponible |
| SEC-17 | P3 | Restauration | Dump déchiffré écrit dans `/tmp` | [`DEPLOYMENT.md#L383-L388`](../../../DEPLOYMENT.md#L383-L388) | Données personnelles en clair sur le disque (et `shred` inefficace sur certains systèmes de fichiers) | Déchiffrer vers un `tmpfs` dédié, ou vérifier l'intégrité (`gpg --verify` via `--decrypt > /dev/null`) puis restaurer en flux | Aucun CSV disponible |

## Contre-audit (phase 2, 9 décembre 2026)

Relecture critique détaillée dans [`docs/DevOps/01-contre-audit.md`](../../DevOps/01-contre-audit.md). Les identifiants sont conservés ; une priorité barrée indique la valeur de phase 1.

| ID | Phase 1 | Phase 2 | Motif |
|---|---|---|---|
| SEC-05 | P0 | ~~P0~~ **P1 Go/No-Go** | Reclassé en condition Go/No-Go : preuve opérationnelle à produire, pas une vulnérabilité. |
| SEC-06 | P0 | ~~P0~~ **P1 Go/No-Go** | Reclassé en condition Go/No-Go réglementaire. |
| SEC-01 | P1 | ~~P1~~ **P2** | Reclassé P2 : exact techniquement, mais exige d'abord la compromission d'un conteneur ; jetons de 60 s avec `iss` et `aud`. Clé asymétrique = décision d'architecture du porteur. |
| SEC-02 | P1 | ~~P1~~ **P2** | Reclassé P2 : registre non publié en production, exploitable seulement depuis le réseau interne. |
| SEC-07 | P2 | P2 | Nuancé : confirmé pour Caddy (jeton de réinitialisation en paramètre d'URL, URI journalisée) ; infirmé pour la gateway, qui ne reçoit pas ces jetons. |
| SEC-08 | P2 | ~~P2~~ **P3** | Reclassé P3 : export inutilisé ; secret client = texte de remplacement manifeste, comptes de démonstration. Hygiène. |
| SEC-09 | P2 | ~~P2~~ **P3** | Reclassé P3 : la production utilise `generate-secrets.sh` ; les valeurs d'exemple d'`INTERNAL_JWT_SECRET` et `DOCUMENT_ENCRYPTION_KEY` sont refusées au démarrage. |
| SEC-15 | P3 | P3 | Vérifié par l'API GitHub : un seul reviewer pour `prod`, `prevent_self_review: false`. |

**Nouveaux constats** (preuves et recommandations dans le contre-audit) :

| ID | Priorité | Constat |
|---|---|---|
| SEC-18 | P2 | Dépendances Python vulnérables encore épinglées à HEAD : `chromadb==0.5.0` (1 CRITICAL, 2 HIGH sans correctif ; mode embarqué, applicabilité à vérifier), `pypdf==6.21.2` (7 HIGH de déni de service, corrigés en 6.21.4) |
