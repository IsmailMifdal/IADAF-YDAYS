# Audit DevOps & Sécurité — IA-DAF

> **Mis à jour par le contre-audit de phase 2** ([`docs/DevOps/`](../../DevOps/README.md)) : priorités reclassées, Hadolint et Trivy exécutés, 1 faux positif retiré, 7 nouveaux constats. L'historique est en fin de document.

> Pôle DevOps. Audit réalisé le 9 décembre 2026 sur la branche `207-audit-docker-devops` (commit `c0c70d8`), en préparation de la présentation technique du 14 janvier 2027 et de la première mise en production sécurisée.

## Résumé exécutif

IA-DAF dispose déjà d'une **base de sécurité nettement au-dessus de la moyenne d'un projet étudiant**. En production, seul Caddy est exposé (HTTPS automatique, en-têtes de sécurité), et un contrôle en CI le garantit. Chaque appel au backend porte un jeton interne court, revalidé par chaque service. Chaque service a son propre compte PostgreSQL limité à son schéma. Les pièces d'identité sont chiffrées en AES-256-GCM avant d'être écrites en base. Les sauvegardes sont chiffrées, et un script teste la restauration. La CI teste, scanne et publie les images sur GHCR, avec des actions épinglées par SHA, puis déploie après approbation.

Les risques restants, après contre-audit, se répartissent en cinq groupes :

1. **Des preuves opérationnelles à apporter** (P1, conditions Go/No-Go) : sauvegarde hors serveur et restauration réussie, AIPD. Tout est prévu dans la documentation, mais rien n'est vérifiable depuis le dépôt. Les réglages GitHub ont été vérifiés en phase 2 et sont en grande partie en place (CI-05 → P2).
2. **La surface exposée** (P1) : Caddy, seul conteneur exposé à Internet, tourne en root, sans durcissement (CMP-01, CMP-12). Son image a 5 correctifs de retard ; Trivy y relève 1 CRITICAL et 40 HIGH (CMP-15).
3. **L'exploitation** (P1) : ni supervision, ni procédure d'incident dans le dépôt (SEC-03, SEC-04).
4. **Le confinement après une première compromission** (P2, durcissement en profondeur) : clé HS256 partagée par 7 conteneurs, registre Eureka ouvert, réseau Docker plat.
5. **La chaîne de livraison** (P2) : ni SBOM ni signature ; scan Trivy hors des contrôles requis ; images publiées et images tierces jamais rescannées ; deux dépendances Python vulnérables encore épinglées (SEC-18).

**Aucune vulnérabilité critique n'est confirmée dans le code**, et il ne reste **aucun P0** après contre-audit. Les 2 CRITICAL de l'image frontend locale (Next.js) sont déjà corrigées à HEAD.

## Périmètre et méthode

- **Périmètre** : 8 Dockerfiles, 3 fichiers Compose, Caddy, scripts `deploy/`, provisionnement PostgreSQL, 5 workflows GitHub Actions, configuration de sécurité des services (gateway, Spring, FastAPI, Next.js), documentation (`README`, `DEPLOYMENT`, `SECURITY`, `DOCKER`, `docs/architecture`, `docs/rgpd`).
- **Méthode (phase 1)** : lecture statique, en lecture seule, de tous les fichiers versionnés. Aucun conteneur lancé, aucun build, aucun scan exécuté, aucun accès serveur ni GitHub Settings. **Phase 2** : Hadolint et Trivy exécutés, réglages GitHub lus par API (voir `docs/DevOps/`). TLS du serveur toujours non testé. Le fichier `.env` local n'a pas été lu.
- **Niveaux de preuve** : *Confirmé dans le code*, *Risque potentiel*, *Non vérifiable statiquement*, *Déjà traité*.
- **Priorités** : P0 critique (bloque une mise en production sécurisée), P1 important (avant la V1), P2 amélioration, P3 optionnel.
- **Hors périmètre** : benchmark des distributions et images (Alpine, Debian Slim, Distroless), implémentation des corrections, amélioration de la CI/CD.
- **CSV de problèmes connus** : **aucun CSV trouvé** dans le dépôt, son historique ou le poste. Voir [06](06-comparaison-csv.md).

## État actuel du projet

| Domaine | État |
|---|---|
| Architecture | 12 conteneurs : Caddy, Next.js, gateway Spring Cloud, Eureka, 4 services Spring Boot 4, ai-service FastAPI, PostgreSQL 16, provisionnement, Mailpit (dev) ; serveur unique |
| Images | Multi-stage partout, non-root (l'ai-service rétrograde au démarrage), sans compilateur, sans digest |
| Compose | Séparation dev et prod nette, secrets exigés en prod, limites mémoire et logs ; aucun durcissement noyau, réseau unique |
| CI/CD | Tests (Java, Python, TS), audit npm, Trivy CRITICAL bloquant, shellcheck, validation Compose et Caddy, GHCR par SHA, déploiement SSH avec approbation, sauvegarde préalable, smoke test |
| Sécurité applicative | JWT interne double validation, CSP à nonce, rate limiting, chiffrement des pièces, effacement RGPD rejouable |
| Exploitation | Runbook complet ; sauvegarde et restauration scriptées ; supervision et incidents à construire |

## Décompte des constats

Après contre-audit (phase 2) :

| | P0 | P1 | P2 | P3 | Total |
|---|---|---|---|---|---|
| [01 Architecture](01-architecture-actuelle.md) (ARCH) | 0 | 0 | 3 | 4 | 7 |
| [02 Dockerfiles](02-audit-dockerfiles.md) (DOCK) | 0 | 0 | 5 | 8 | 13 |
| [03 Compose](03-audit-docker-compose.md) (CMP) | 0 | 2 | 8 | 4 | 14 |
| [04 CI/CD](04-audit-cicd.md) (CI) | 0 | 0 | 11 | 3 | 14 |
| [05 Sécurité](05-audit-securite.md) (SEC) | 0 | 4 | 8 | 6 | 18 |
| **Total** | **0** | **6** | **35** | **25** | **66** |

Phase 1 : 3 P0, 10 P1, 27 P2, 21 P3, soit 61 constats. Passage de 61 à 66 : −1 faux positif (CI-13), −1 doublon (CMP-11), +7 nouveaux (DOCK-13, CMP-12 à CMP-15, CI-15, SEC-18). SEC-05 et SEC-06 sont comptés en P1, comme conditions Go/No-Go.

## Principaux risques

| # | ID | Prio | Risque |
|---|---|---|---|
| 1 | SEC-05 | P1 Go/No-Go | Sauvegarde hors serveur et restauration réelle non prouvées : risque de perte définitive de pièces et de comptes |
| 2 | CMP-15 / CMP-12 / CMP-01 | P1 | Caddy, seul conteneur exposé à Internet : image en retard (1 CRITICAL, 40 HIGH), exécution en root, aucun durcissement |
| 3 | SEC-03 / SEC-04 | P1 | Ni supervision ni procédure d'incident : une panne, une sauvegarde en échec ou une violation de données passe inaperçue (notification CNIL sous 72 h) |
| 4 | SEC-06 | P1 Go/No-Go | AIPD non finalisée, alors que le projet la déclare lui-même requise |
| 5 | SEC-18 / CI-15 / CI-01 | P2 | Dépendances vulnérables encore épinglées (chromadb, pypdf) ; scan Trivy non requis pour fusionner ; images publiées jamais rescannées |

À suivre ensuite (P2, durcissement en profondeur) : SEC-01 (clé HS256 partagée), CMP-02 et SEC-02 (réseau plat, Eureka ouvert), CI-02 (SBOM et signature), CMP-14 (healthcheck de l'ai-service superficiel).

## Points déjà correctement implémentés

- Exposition minimale : seul Caddy (80/443) est publié en prod, frontend non publié, contrôlé par la CI ; ports de dev limités à `127.0.0.1`.
- HTTPS automatique, HSTS, nosniff, Referrer-Policy, Permissions-Policy, CSP stricte à nonce testée dans un vrai navigateur, limite de 12 Mo.
- Jetons internes courts (60 s), algorithme imposé, iss/aud/exp vérifiés deux fois, `X-User-Id` réécrit, clé de 32 octets minimum exigée au démarrage.
- PostgreSQL : un compte par service sans privilège, schémas cloisonnés, `REVOKE CREATE`, vérifié en E2E.
- Pièces chiffrées AES-256-GCM avec AAD, clé hors base ; sauvegardes chiffrées GnuPG ; test de restauration automatisable ; rejeu des effacements RGPD.
- Images multi-stage, non-root, sans compilateur ni npm, correctifs OS appliqués ; Trivy bloquant sur CRITICAL.
- Actions GitHub épinglées par SHA, permissions minimales, concurrence maîtrisée, approbation de prod, sauvegarde avant déploiement, smoke test externe.
- Secrets de prod générés aléatoirement (`umask 077`), exigés au démarrage, jamais versionnés.
- Documentation d'exploitation et RGPD (registre, sous-traitants, préparation de l'AIPD) très complète.

## Rapports

| Document | Contenu |
|---|---|
| [01-architecture-actuelle.md](01-architecture-actuelle.md) | Inventaire, schéma Mermaid, flux, environnements, incohérences doc/code |
| [02-audit-dockerfiles.md](02-audit-dockerfiles.md) | Analyse des 8 Dockerfiles, tableau comparatif, commandes de scan |
| [03-audit-docker-compose.md](03-audit-docker-compose.md) | Ports, réseau, volumes, durcissement, secrets, PostgreSQL, Caddy, dev/prod |
| [04-audit-cicd.md](04-audit-cicd.md) | Workflows, contrôles de sécurité, supply chain, tags et digests, déploiement |
| [05-audit-securite.md](05-audit-securite.md) | Authentification interservices, secrets, chiffrement, sauvegardes, logs, supervision, incidents |
| [06-comparaison-csv.md](06-comparaison-csv.md) | Recherche du CSV (absent), comparaison avec les limites documentées par l'équipe |
| [07-roadmap-v1.md](07-roadmap-v1.md) | Actions P0 à P3, dépendances, 26 tickets proposés, critères Go/No-Go |

## Prochaines actions recommandées

0. **Phase 2 faite** : réglages GitHub vérifiés en lecture seule (CI-05 → P2), Hadolint et Trivy exécutés, documentation corrigée. Voir [`docs/DevOps/`](../../DevOps/README.md) et les quick wins ([05-quick-wins.md](../../DevOps/05-quick-wins.md)).
1. **T01** : un administrateur complète la vérification des protections GitHub (approbations, force push, contournements) et rend les jobs « Image » obligatoires (CI-15).
2. **T02** : configurer le remote de sauvegarde et réussir `restore-test.sh` depuis la copie distante, en recette.
3. **T08 + T16 + T17** : gains rapides démontrables le 14 janvier (Trivy HIGH et SARIF, filtrage des jetons dans les logs, suppression de l'export Keycloak et des secrets d'exemple).
4. **T04 + T05** : prototyper le durcissement et la segmentation sur la recette, validés par l'E2E.
5. Faire arbitrer par le porteur **T07** (JWT asymétrique) et **T06** (Eureka) : changements transverses qui touchent le backend et le frontend.
6. Préparer le **benchmark des images** à partir des mesures de T15 (tailles, CVE, temps de démarrage).

## Historique des corrections

| Date | Version | Changement |
|---|---|---|
| 2026-12-09 | Phase 1 | Audit statique initial : 61 constats (3 P0, 10 P1, 27 P2, 21 P3) |
| 2026-12-09 | Phase 2 — contre-audit | Exécution de Hadolint 2.14.0 et Trivy 0.74.0 ; vérification des réglages GitHub par API en lecture seule |
| 2026-12-09 | Phase 2 — priorités | 14 constats reclassés : plus aucun P0 ; durcissements en profondeur ramenés de P1 à P2 ; SEC-05 et SEC-06 deviennent des conditions Go/No-Go (P1) |
| 2026-12-09 | Phase 2 — retraits | CI-13 retiré (faux positif) ; CMP-11 fusionné dans CMP-02 ; volet « tag PostgreSQL » de CMP-05 rattaché à DOCK-01 |
| 2026-12-09 | Phase 2 — nuances | ARCH-02 (d), ARCH-04, SEC-07 (gateway infirmée), CMP-05 |
| 2026-12-09 | Phase 2 — ajouts | DOCK-13, CMP-12, CMP-13, CMP-14, CMP-15, CI-15, SEC-18 |
| 2026-12-09 | Phase 2 — ancres | 3 liens de ligne corrigés (05 : `SecurityConfig.java` ; 03 : `staging.caddy.example`, `Caddyfile`) |
| 2026-12-09 | Phase 2 — documentation | ARCH-01 et ARCH-02 (a, b, c) corrigés dans `DOCKER.md`, `SECURITY.md`, `DEPLOYMENT.md`, `README.md`, `STARTUP-GUIDE.md` |
| 2026-12-09 | Phase 2 — méthode | La mention « aucun scan exécuté » ci-dessus décrit la phase 1 ; les résultats réels sont dans `docs/DevOps/02-hadolint-report.md` et `03-trivy-report.md` |
