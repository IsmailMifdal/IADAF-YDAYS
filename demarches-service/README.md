# Demarches Service

Suivi des démarches administratives d'IA-DAF : les démarches de chaque
personne, et le dossier de suivi de chaque pack acheté (étapes, pièces réunies).

## Technologies

- Spring Boot 4.0.8 (Spring Framework 7), Spring Cloud Netflix Eureka
- Module partagé `iadaf-security` : jetons internes HS256 signés par le
  frontend ou RS256 signés par user-service, erreurs au format ProblemDetail
  (voir [SECURITY.md](../SECURITY.md#-jetons-internes))
- PostgreSQL, schéma `demarches`, compte `iadaf_demarches` limité à ce
  schéma ; migrations Flyway (`src/main/resources/db/migration`)

## Routes

Chaque route ne voit que les démarches du compte porté par le jeton (`sub`).
Un jeton sans `sub` (visiteur) est refusé en 403.

| Méthode | Chemin | Accès | Description |
|---------|--------|-------|-------------|
| POST | `/demarches` | jeton valide | Création d'une démarche |
| GET | `/demarches` | jeton valide | Démarches du compte |
| GET | `/demarches/{id}` | jeton valide | Une démarche |
| PUT | `/demarches/{id}` | jeton valide | Modification |
| DELETE | `/demarches/{id}` | jeton valide | Suppression logique (`active=false`) |
| PATCH | `/demarches/{id}/statut` | jeton valide | Changement de statut |
| GET | `/demarches/statut/{statut}` | jeton valide | Filtre par statut |
| GET | `/demarches/type/{type}` | jeton valide | Filtre par type |
| GET | `/demarches/retard` | jeton valide | Démarches en retard |
| PUT | `/demarches/packs/{packSlug}` | jeton valide | Dossier de suivi d'un pack (créé au premier appel) |
| PUT | `/demarches/packs/{packSlug}/etapes` | jeton valide | Pièce du dossier réunie ou retirée |
| DELETE | `/demarches/me` | scope `account:erase` | Effacement de toutes les démarches du compte (RGPD) |

## Configuration

| Variable | Rôle |
|----------|------|
| `SPRING_DATASOURCE_URL` | `jdbc:postgresql://postgres:5432/iadaf_db?currentSchema=demarches` |
| `SPRING_DATASOURCE_USERNAME` / `SPRING_DATASOURCE_PASSWORD` | Compte `iadaf_demarches` (docker-compose.yml) |
| `INTERNAL_JWT_SECRET` | Clé des jetons HS256 du frontend (32 octets minimum, refuse de démarrer sinon) |
| `USER_SERVICE_JWKS_URI` | Clés publiques (JWKS) des jetons RS256 de user-service (obligatoire, refuse de démarrer sinon) |

Port : 8082. Santé : `GET /actuator/health` (sans jeton, sans détail).

## Construire et lancer

```bash
mvn -pl demarches-service -am verify     # depuis la racine du dépôt
docker compose up -d demarches-service   # avec la stack
```
