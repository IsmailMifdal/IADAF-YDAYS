# 04 — Revue de la documentation

> Comparaison, le 9 décembre 2026 (commit `c0c70d8`), entre la documentation générale et la configuration réelle du dépôt et de GitHub.
> Principe : corrections **ciblées**, sourcées par un fichier de configuration ou par l'API GitHub, en conservant le style, la langue et l'organisation de chaque document. Aucune information métier n'a été supprimée.

## 1. Documents relus

| Document | Résultat |
|---|---|
| [`DOCKER.md`](../../DOCKER.md) | **Largement obsolète** → corrigé |
| [`STARTUP-GUIDE.md`](../../STARTUP-GUIDE.md) | Erreurs bloquantes pour un nouvel arrivant → corrigé |
| [`SECURITY.md`](../../SECURITY.md) | 4 passages inexacts → corrigés |
| [`DEPLOYMENT.md`](../../DEPLOYMENT.md) | 2 passages inexacts ou incomplets → corrigés |
| [`README.md`](../../README.md) | 2 passages inexacts → corrigés |
| [`docs/architecture/README.md`](../architecture/README.md) | Conforme, aucune correction |
| [`docs/architecture/diagrams/architecture/03c-…`](../architecture/diagrams/architecture/03c-component-gateway-discovery.md) | Instantané daté (« today (dev_v1 f3e7328) ») : historique, non modifié |

## 2. Corrections effectuées

| # | Document | Avant | Après | Source de vérité |
|---|---|---|---|---|
| D-01 | `DOCKER.md` § Architecture | PostgreSQL **15** + **pgAdmin 4**, 4 schémas | PostgreSQL 16, db-provision, services réels, Mailpit (dev) ; pgAdmin signalé comme retiré ; distinction override/prod | [`docker-compose.yml#L28`](../../docker-compose.yml#L28), [`docker-compose.override.yml`](../../docker-compose.override.yml) |
| D-02 | `DOCKER.md` § Variables | Exemple `.env` avec mot de passe par défaut et variables `PGADMIN_*` inexistantes | Renvoi à `.env.example`, secrets exigés, comptes PostgreSQL par service | [`.env.example`](../../.env.example), [`docker-compose.yml`](../../docker-compose.yml) (`:?`) |
| D-03 | `DOCKER.md` § Démarrer, Logs | « PostgreSQL et pgAdmin », `logs pgadmin` | `up -d --build --wait`, exemple de logs sur un service réel | idem |
| D-04 | `DOCKER.md` § Accès, pgAdmin | Identifiants pgAdmin et procédure de connexion pgAdmin | Accès PostgreSQL limité au dev (loopback), mot de passe lu dans `.env`, note « pgAdmin n'est plus fourni » | [`docker-compose.override.yml#L17-L19`](../../docker-compose.override.yml#L17-L19) |
| D-05 | `DOCKER.md` § Structure de la base | 4 schémas ; `users` attribué au user-service | 9 schémas et leur compte propriétaire | [`01-init.sql`](../../docker/postgres/init/01-init.sql), [`provision.sql`](../../docker/postgres/provision.sql) |
| D-06 | `DOCKER.md` § Dépannage, commandes, fichiers, liens | Dépannage pgAdmin, `\dt` sur 4 schémas, arborescence d'un seul Compose | Section pgAdmin retirée, `\dt` complété, renvoi vers `deploy/backup.sh` pour un serveur, arborescence réelle | idem, [`deploy/`](../../deploy/) |
| D-07 | `STARTUP-GUIDE.md` § Configurer | Minimum : `OPENAI_API_KEY`, `AUTH_SECRET`, `POSTGRES_PASSWORD` | Ajout d'`INTERNAL_JWT_SECRET` et de `DOCUMENT_ENCRYPTION_KEY` (exigées), avertissement sur les valeurs d'exemple | `:?` dans [`docker-compose.yml#L115`](../../docker-compose.yml#L115), [`#L279`](../../docker-compose.yml#L279) ; rejet au démarrage ([`DocumentCipher.java#L36-L47`](../../document-service/src/main/java/com/iadaf/document/storage/DocumentCipher.java#L36-L47), contrôle des 32 octets) |
| D-08 | `STARTUP-GUIDE.md` § Vérifier, checklist | « les 5 services doivent être healthy » | Tous les services « healthy », sauf `db-provision` (terminé) et `mailpit` | [`docker-compose.yml`](../../docker-compose.yml), [`docker-compose.override.yml`](../../docker-compose.override.yml) |
| D-09 | `STARTUP-GUIDE.md` § Ports | 5 ports | 10 ports, publiés sur 127.0.0.1 en dev ; seul Caddy (80/443) en prod | idem, [`docker-compose.prod.yml#L39-L42`](../../docker-compose.prod.yml#L39-L42) |
| D-10 | `STARTUP-GUIDE.md` § Eureka | « ~30 s » ; Eureka liste 2 services | Durées documentées dans Compose (~85 s Eureka, ~370 s JVM) ; 6 applications attendues | [`docker-compose.yml#L99-L102`](../../docker-compose.yml#L99-L102), [`#L138-L141`](../../docker-compose.yml#L138-L141) |
| D-11 | `STARTUP-GUIDE.md` § Identifiants | « Régénérer `AUTH_SECRET` et `POSTGRES_PASSWORD` » | Ne jamais mettre en ligne avec ce `.env` ; utiliser `deploy/generate-secrets.sh` | [`generate-secrets.sh`](../../deploy/generate-secrets.sh) |
| D-12 | `SECURITY.md` (scope `admin`) | fiches `users.users` | fiches `profiles.users` | [`User.java#L16`](../../user-service/src/main/java/com/iadaf/user/entity/User.java#L16), [`provision.sql#L66-L68`](../../docker/postgres/provision.sql#L66-L68) |
| D-13 | `SECURITY.md` § Reste à faire | « aucune page n'existe » (mentions légales, confidentialité) | Pages existantes ; informations de l'éditeur à compléter dans `legalInfo.ts` | `front/src/app/(app)/{mentions-legales,cgv,confidentialite}/`, [`legalInfo.ts`](../../front/src/app/lib/legalInfo.ts) |
| D-14 | `SECURITY.md` § Reste à faire | « la cascade supprime aujourd'hui les achats » | Barré et marqué traité : `billing.sales` n'a pas de clé vers le compte et est conservé 10 ans | [`entitlements.ts#L31`](../../front/src/app/lib/entitlements.ts#L31), [`#L46-L63`](../../front/src/app/lib/entitlements.ts#L46-L63) |
| D-15 | `SECURITY.md` § Chaîne d'approvisionnement | Images publiées « que depuis `main` » | `develop` et `main` ; le scan Trivy n'est pas un contrôle requis pour fusionner | [`ci.yml#L184`](../../.github/workflows/ci.yml#L184), API GitHub (§ 4) |
| D-16 | `SECURITY.md` § Images | « aucun service ne tourne en root » | « aucun processus applicatif » ; précision sur l'entrypoint de l'ai-service et les images officielles Caddy et PostgreSQL | [`docker-entrypoint.sh#L9-L16`](../../ai-service/docker-entrypoint.sh#L9-L16), inspection des images (`Config.User` vide) |
| D-17 | `DEPLOYMENT.md` § 4 | Images construites sur `main` ; jeton obligatoire pour des « paquets GHCR privés » | `develop` et `main`, `latest` suit `main` ; paquets publics au 09/12/2026, jeton seulement s'ils deviennent privés | [`ci.yml#L184-L197`](../../.github/workflows/ci.yml#L184-L197) ; lecture anonyme des manifestes GHCR réussie |
| D-18 | `DEPLOYMENT.md` § 8 | Règles de branches décrites sans preuve | Encadré « constaté par l'API GitHub » : contrôles requis, environnements, ruleset de tags, et ce qui reste invisible sans droit d'administration | API GitHub (§ 4) |
| D-19 | `README.md` § User Service | fiches `users.users` | fiches `profiles.users` | comme D-12 |
| D-20 | `README.md` § Variables | `SMTP_URL` : « en dev, le lien s'affiche dans les logs » | Mailpit avec `docker compose`, logs avec `npm run dev` sans SMTP | [`docker-compose.override.yml#L53-L67`](../../docker-compose.override.yml#L53-L67) |

## 3. Incohérences signalées, non corrigées

Ces points sont hors du périmètre documentaire, ou relèvent d'une décision de l'équipe :

| # | Incohérence | Pourquoi non corrigée | Qui décide |
|---|---|---|---|
| N-01 | L'en-tête de `docker-compose.yml` et `start-services.sh` décrivent une stack à 5 services | Fichiers Compose et scripts : modification interdite dans cette mission | Pôle DevOps (ticket) |
| N-02 | **Langue** : `AGENTS.md` et `CONTRIBUTING.md` imposent l'anglais pour toute la documentation, alors que `DOCKER.md`, `DEPLOYMENT.md`, `SECURITY.md`, `STARTUP-GUIDE.md` et les rapports d'audit sont en français | Les corrections conservent la langue de chaque document ; traduire est une décision de l'équipe | Porteur du projet |
| N-03 | **Dépôt public** : les rapports `docs/devops/audit/` et `docs/DevOps/` décrivent des faiblesses non corrigées (clé JWT partagée, registre Eureka ouvert, absence de durcissement…), alors que `CONTRIBUTING.md` § 8 demande de signaler les vulnérabilités en privé | Le choix de publier ces rapports avant correction ne relève pas de l'auditeur | Porteur du projet |
| N-04 | **Casse des dossiers** : `docs/devops/` et `docs/DevOps/` sont deux dossiers distincts sous Linux, mais **un seul** sous Windows et macOS (systèmes de fichiers insensibles à la casse). L'équipe compte au moins un poste Windows (normalisation CRLF dans l'ai-service). | Les deux chemins ont été demandés explicitement | Pôle DevOps : fusionner ou renommer avant tout commit |
| N-05 | `SECURITY.md` § Limites : « `npm audit` : 2 alertes modérées restantes » | Non vérifiable sans lancer `npm audit` (accès réseau au registre npm), non fait | Équipe front |
| N-06 | `README.md` § Démarrage rapide (`docker compose up -d --build`) et `AGENTS.md` (`--build --wait`) diffèrent légèrement | Les deux commandes fonctionnent ; harmonisation cosmétique | Équipe |
| N-07 | `DEPLOYMENT.md` § 8 : nombre d'approbations exigées, conversations résolues, refus du force push | Invisible sans droit d'administration ; le ruleset visible exige 0 approbation sur `main`/`develop`, mais la protection classique peut en exiger | Administrateur du dépôt (T01) |

## 4. Vérifications faites via l'API GitHub (lecture seule)

Effectuées avec `gh api` (compte disposant du droit `WRITE`, sans accès administrateur) :

| Vérification | Résultat |
|---|---|
| Visibilité, branche par défaut | Dépôt **public** ; branche par défaut **`dev_v1`** (conforme à DEPLOYMENT.md) |
| Protection `dev_v1`, `develop`, `main` | Protégées ; contrôles requis = 4 jobs de test, `enforcement_level: non_admins` |
| Jobs « Image … » (Trivy) | **Non requis** pour fusionner |
| Ruleset « develop et main : merge commits seulement » | Méthode de fusion `merge` uniquement |
| Ruleset « Versions vX.Y.Z » | Actif sur `refs/tags/v*` : création, mise à jour et suppression contrôlées |
| Environnement `prod` | Reviewer requis : le porteur ; branches autorisées : `main`, tags `v*` |
| Environnement `staging` | Branches autorisées : `develop`, tags `v*` ; pas de reviewer |
| Paquets GHCR | Publics (manifestes lisibles sans authentification) ; `latest` construit le 29/10/2026 |
| Secret scanning, push protection, bypass des rulesets, nombre d'approbations | **Non visibles** sans droit d'administration |
