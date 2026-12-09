# Documentation Docker - IA-DAF

Ce document décrit comment mettre en place et utiliser l'environnement de développement Docker pour le projet IA-DAF.

## Prérequis

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé
- [Docker Compose](https://docs.docker.com/compose/install/) installé (inclus avec Docker Desktop)

## Architecture

L'environnement Docker (`docker-compose.yml`) comprend :
- **PostgreSQL 16** (`postgres:16-alpine`) : base `iadaf_db`, un schéma et un compte par service (voir « Structure de la base de données ») ;
- **db-provision** : conteneur ponctuel qui crée les comptes par service à chaque démarrage (`docker/postgres/provision.sql`) ;
- les services applicatifs : `discovery-service` (Eureka), `api-gateway`, `user-service`, `demarches-service`, `document-service`, `analytics-service`, `ai-service` et `frontend` — voir le tableau « Architecture » du [README](README.md) ;
- **Mailpit**, en développement uniquement (`docker-compose.override.yml`), qui capture les e-mails.

pgAdmin ne fait plus partie de la stack (il figurait dans une version antérieure de ce document).

`docker-compose.override.yml`, chargé automatiquement en développement, publie les ports internes sur `127.0.0.1`. En production, `docker-compose.prod.yml` ajoute Caddy (HTTPS), tire les images de GHCR et ne publie que les ports 80 et 443 : voir [DEPLOYMENT.md](DEPLOYMENT.md).

## Configuration

### Variables d'environnement

Copiez le fichier `.env.example` en `.env` et modifiez les valeurs si nécessaire :

```bash
cp .env.example .env
```

Les variables sont documentées dans `.env.example`. La stack refuse de démarrer sans
`AUTH_SECRET`, `INTERNAL_JWT_SECRET` et `DOCUMENT_ENCRYPTION_KEY` : les générer comme
indiqué dans [STARTUP-GUIDE.md](STARTUP-GUIDE.md). Pour PostgreSQL, en
développement :

```env
POSTGRES_DB=iadaf_db
POSTGRES_USER=iadaf_user        # superutilisateur : provisionnement, sauvegardes, administration
POSTGRES_PASSWORD=...           # valeur de développement ; jamais en production
# Mots de passe des comptes par service : facultatifs en dev (valeurs dev-* par défaut),
# exigés en production (deploy/generate-secrets.sh).
FRONTEND_DB_PASSWORD=
PROFILES_DB_PASSWORD=
DEMARCHES_DB_PASSWORD=
DOCUMENTS_DB_PASSWORD=
ANALYTICS_DB_PASSWORD=
AI_DB_PASSWORD=
```

⚠️ **Important** : Le fichier `.env` ne doit jamais être commité dans Git (il est déjà dans `.gitignore`).

## Commandes Docker

### Démarrer les services

Pour construire et démarrer toute la stack en arrière-plan (la commande rend la main quand tous les healthchecks passent) :

```bash
docker compose up -d --build --wait
```

Pour PostgreSQL seul : `docker compose up -d postgres`.

### Voir les logs

Pour voir les logs de tous les services :

```bash
docker compose logs -f
```

Pour voir les logs d'un service spécifique :

```bash
docker compose logs -f postgres
docker compose logs -f api-gateway
```

### Arrêter les services

Pour arrêter les services sans supprimer les données :

```bash
docker compose down
```

### Arrêter et supprimer les volumes

Pour arrêter les services ET supprimer toutes les données persistantes :

```bash
docker compose down -v
```

⚠️ **Attention** : Cette commande supprime définitivement toutes les données de la base de données !

### Redémarrer les services

```bash
docker compose restart
```

### Vérifier l'état des services

```bash
docker compose ps
```

## Accès aux services

### PostgreSQL (développement uniquement)

Publié sur `127.0.0.1:5432` par `docker-compose.override.yml` ; jamais publié en production.

- **Host** : `localhost`
- **Port** : `5432`
- **Database** : `iadaf_db` (`POSTGRES_DB`)
- **Username** : `iadaf_user` (`POSTGRES_USER`, superutilisateur)
- **Password** : la valeur de `POSTGRES_PASSWORD` du `.env` (défaut de développement : `iadaf_password`)

**Connexion depuis la ligne de commande** :

```bash
psql -h localhost -p 5432 -U iadaf_user -d iadaf_db
```

**Connexion depuis un service** : chaque service utilise son propre compte, limité à son schéma (voir « Configuration des services Spring Boot » ci-dessous) ; seul l'administrateur utilise le superutilisateur.

### Client graphique

pgAdmin n'est plus fourni par la stack. N'importe quel client PostgreSQL (pgAdmin, DBeaver, l'extension de l'IDE…) se connecte en développement avec les paramètres ci-dessus.

## Structure de la base de données

La base de données `iadaf_db` contient 9 schémas, chacun propriété d'un seul compte (`docker/postgres/init/01-init.sql`, `docker/postgres/provision.sql`) :

| Schéma | Compte propriétaire | Utilisé par |
|--------|--------------------|-------------|
| `users` | `iadaf_frontend` | frontend : comptes de connexion, prospects, droits sur les packs |
| `billing` | `iadaf_frontend` | frontend : registre des ventes |
| `ratelimit` | `iadaf_frontend` | frontend : compteurs de limitation de débit |
| `erasures` | `iadaf_frontend` | frontend : journal des comptes supprimés |
| `profiles` | `iadaf_profiles` | user-service (port 8081) |
| `demarches` | `iadaf_demarches` | demarches-service (port 8082) |
| `documents` | `iadaf_documents` | document-service (port 8083), pièces chiffrées |
| `analytics` | `iadaf_analytics` | analytics-service (port 8085) |
| `ai` | `iadaf_ai` | ai-service (port 8086), conversations |

## Initialisation de la base de données

Au premier démarrage, PostgreSQL exécute `docker/postgres/init/01-init.sql`,
qui crée un schéma par service. À chaque démarrage ensuite, le service ponctuel
`db-provision` joue `docker/postgres/provision.sql` : un compte PostgreSQL par
service, propriétaire de son seul schéma (voir SECURITY.md, « Base de données :
un compte par service »).

## Configuration des services Spring Boot

Chaque service Spring Boot se connecte à `iadaf_db` avec son propre compte,
limité à son schéma : `docker-compose.yml` fixe `SPRING_DATASOURCE_URL`
(`?currentSchema=<schéma>`), `SPRING_DATASOURCE_USERNAME` et
`SPRING_DATASOURCE_PASSWORD` pour chacun, par-dessus `application.yml`.

| Service | Schéma | Compte |
|---------|--------|--------|
| user-service | `profiles` | `iadaf_profiles` |
| demarches-service | `demarches` | `iadaf_demarches` |
| document-service | `documents` | `iadaf_documents` |
| analytics-service | `analytics` | `iadaf_analytics` |

Le journal SQL (`show-sql`) est désactivé par défaut (`SPRING_JPA_SHOW_SQL`).

## Dépannage

### PostgreSQL ne démarre pas

Vérifiez que le port 5432 n'est pas déjà utilisé :

```bash
# Linux/Mac
lsof -i :5432

# Windows
netstat -ano | findstr :5432
```

Si le port est occupé, arrêtez le service qui l'utilise ou modifiez le port dans `docker-compose.yml`.

### Les données ne persistent pas

Vérifiez que le volume Docker existe :

```bash
docker volume ls | grep postgres_data
```

Si le volume n'existe pas, il sera créé au prochain `docker compose up`.

### Connexion refusée depuis un service Spring Boot

Vérifiez que :
1. PostgreSQL est bien démarré : `docker compose ps`
2. Les variables d'environnement sont bien définies
3. Le health check PostgreSQL est OK : `docker compose ps postgres`

### Réinitialiser complètement la base de données

```bash
# Arrêter les services et supprimer les volumes
docker compose down -v

# Redémarrer
docker compose up -d
```

## Commandes utiles

### Exécuter une commande SQL directement

```bash
docker exec -it iadaf-postgres psql -U iadaf_user -d iadaf_db -c "SELECT current_schema();"
```

### Accéder au shell PostgreSQL

```bash
docker exec -it iadaf-postgres psql -U iadaf_user -d iadaf_db
```

### Lister les schémas

```sql
SELECT schema_name FROM information_schema.schemata;
```

### Voir les tables d'un schéma

```sql
\dt users.*
\dt billing.*
\dt profiles.*
\dt demarches.*
\dt documents.*
\dt analytics.*
\dt ai.*
```

### Sauvegarder la base de données

En développement seulement. Sur un serveur, utiliser `deploy/backup.sh` (dump chiffré, rotation, copie hors serveur) et `deploy/restore-test.sh` : voir [DEPLOYMENT.md](DEPLOYMENT.md), § 6 et § 9.

```bash
docker exec -it iadaf-postgres pg_dump -U iadaf_user iadaf_db > backup.sql
```

### Restaurer la base de données

```bash
docker exec -i iadaf-postgres psql -U iadaf_user -d iadaf_db < backup.sql
```

## Structure des fichiers

```
IADAF-YDAYS/
├── docker-compose.yml           # La stack, commune au développement et à la production
├── docker-compose.override.yml  # Développement : ports sur 127.0.0.1, Mailpit (chargé automatiquement)
├── docker-compose.prod.yml      # Production : Caddy, images GHCR, limites mémoire, logs plafonnés
├── .dockerignore                # Contexte de build des services Java (racine)
├── .env.example                 # Modèle des variables d'environnement
├── .env                         # Variables d'environnement (non commité)
├── DOCKER.md                    # Cette documentation
├── */Dockerfile, front/DockerFile  # Une image par service, construite en multi-stage
├── deploy/                      # Caddyfile, scripts de déploiement, sauvegarde et restauration
└── docker/
    └── postgres/
        ├── init/
        │   ├── 01-init.sql      # Schémas, à l'initialisation d'un volume vierge
        │   └── 03-auth.sql
        └── provision.sql        # Comptes par service, rejoué à chaque démarrage (db-provision)
```

## Bonnes pratiques

1. **Sécurité** : 
   - Ne jamais commiter le fichier `.env`
   - Utiliser des mots de passe forts en production
   - Changer les credentials par défaut

2. **Développement** :
   - Toujours démarrer Docker avant de lancer les services Spring Boot
   - Utiliser `docker compose logs -f` pour debugger
   - Sauvegarder régulièrement si vous travaillez avec des données importantes

3. **Production** :
   - Utiliser des volumes externes pour les backups
   - Configurer des healthchecks appropriés
   - Mettre en place une stratégie de backup automatique

## Liens utiles

- [Documentation Docker Compose](https://docs.docker.com/compose/)
- [Documentation PostgreSQL](https://www.postgresql.org/docs/)
- [Spring Boot avec PostgreSQL](https://spring.io/guides/gs/accessing-data-postgresql/)
