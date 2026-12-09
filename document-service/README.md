# Document Service

Pièces justificatives d'IA-DAF : chaque personne dépose, consulte et retire les
documents de ses dossiers (packs de démarche).

## Technologies

- Spring Boot 4.0.8 (Spring Framework 7), Spring Cloud Netflix Eureka
- Module partagé `iadaf-security` : jetons internes HS256 signés par le
  frontend ou RS256 signés par user-service, erreurs au format ProblemDetail
  (voir [SECURITY.md](../SECURITY.md#-jetons-internes))
- PostgreSQL, schéma `documents`, compte `iadaf_documents` limité à ce
  schéma ; migrations Flyway (`src/main/resources/db/migration`)

## Routes

Chaque route ne voit que les documents du compte porté par le jeton (`sub`).
Un jeton sans `sub` (visiteur) est refusé en 403.

| Méthode | Chemin | Accès | Description |
|---------|--------|-------|-------------|
| POST | `/documents` | jeton `iadaf-frontend` | Dépôt multipart (`packSlug`, `documentType`, `file`) ; PDF, JPEG ou PNG (415 sinon), 10 Mo par fichier (413 au-delà) ; remplace le fichier déjà déposé au même emplacement |
| GET | `/documents?packSlug=…` | jeton valide | Documents d'un dossier |
| GET | `/documents/{id}/content` | jeton valide | Contenu du fichier |
| DELETE | `/documents/{id}` | jeton valide | Retrait d'un document |
| DELETE | `/documents/me` | scope `account:erase` | Effacement de tous les documents du compte (RGPD) |

Le dépôt reste réservé aux jetons du frontend jusqu'à l'étape 3 bis de
l'ADR-0002 (ISM-157).

## Configuration

| Variable | Rôle |
|----------|------|
| `SPRING_DATASOURCE_URL` | `jdbc:postgresql://postgres:5432/iadaf_db?currentSchema=documents` |
| `SPRING_DATASOURCE_USERNAME` / `SPRING_DATASOURCE_PASSWORD` | Compte `iadaf_documents` (docker-compose.yml) |
| `INTERNAL_JWT_SECRET` | Clé des jetons HS256 du frontend (32 octets minimum, refuse de démarrer sinon) |
| `USER_SERVICE_JWKS_URI` | Clés publiques (JWKS) des jetons RS256 de user-service (obligatoire, refuse de démarrer sinon) |
| `DOCUMENT_ENCRYPTION_KEY` | Clé AES-256 (32 octets en base64) qui chiffre chaque pièce ; refuse de démarrer sinon. À sauvegarder hors base |
| `DOCUMENT_RETENTION_DAYS` | Durée de conservation des pièces, 180 jours par défaut (purge chaque nuit) |

Port : 8083. Santé : `GET /actuator/health` (sans jeton, sans détail).

## Construire et lancer

```bash
mvn -pl document-service -am verify     # depuis la racine du dépôt
docker compose up -d document-service   # avec la stack
```
