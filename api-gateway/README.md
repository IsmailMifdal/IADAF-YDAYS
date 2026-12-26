# API Gateway - Spring Cloud Gateway

## Description

Point d'entrée unique pour tous les microservices de l'application IA-DAF. Gère le routage, le load balancing et la sécurité.

## Fonctionnalités

- ✅ Routage dynamique vers les microservices
- ✅ Load balancing automatique via Eureka
- ✅ Configuration CORS
- ✅ Logging des requêtes
- ✅ Monitoring via Actuator

## Démarrage

### Prérequis

**Le Discovery Service (Eureka) doit être démarré** sur le port 8761.

### Mode développement

```bash
cd api-gateway
mvn spring-boot:run
```

### Mode production

```bash
mvn spring-boot:run -Dspring-boot.run.profiles=prod
```

## Accès

- **API Gateway** : http://localhost:8080
- **Health check** : http://localhost:8080/actuator/health
- **Routes disponibles** : http://localhost:8080/actuator/gateway/routes

## Routes API

Toutes les routes passent par le préfixe `/api` :

### User Service

```
GET    /api/users         → http://localhost:8081/users
POST   /api/users         → http://localhost:8081/users
GET    /api/users/{id}    → http://localhost:8081/users/{id}
PUT    /api/users/{id}    → http://localhost:8081/users/{id}
DELETE /api/users/{id}    → http://localhost:8081/users/{id}
```

### Demarches Service

```
GET    /api/demarches         → http://localhost:8082/demarches
POST   /api/demarches         → http://localhost:8082/demarches
GET    /api/demarches/{id}    → http://localhost:8082/demarches/{id}
```

### Document Service

```
POST   /api/documents/upload  → http://localhost:8083/documents/upload
GET    /api/documents/{id}    → http://localhost:8083/documents/{id}
DELETE /api/documents/{id}    → http://localhost:8083/documents/{id}
```

### AI Service

```
POST   /api/ia/ask            → http://localhost:8084/ia/ask
POST   /api/ia/detect-langue  → http://localhost:8084/ia/detect-langue
```

### Analytics Service

```
POST   /api/analytics/document-checks          → http://localhost:8085/analytics/document-checks
POST   /api/analytics/document-checks/disputes → http://localhost:8085/analytics/document-checks/disputes
GET    /api/analytics/document-checks          → http://localhost:8085/analytics/document-checks
```

## Architecture

```
┌─────────────┐
│   Client    │
│ (Frontend)  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────┐
│      API Gateway            │
│     (Port 8080)             │
│                             │
│  - Routage                  │
│  - Load Balancing           │
│  - CORS                     │
└──────┬──────────────────────┘
       │
       ├─────────────┬──────────────┬──────────────┬──────────────┐
       ▼             ▼              ▼              ▼              ▼
  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  ┌───────────┐
  │  User   │  │Demarches │  │Document  │  │   AI   │  │Analytics  │
  │Service  │  │ Service  │  │ Service  │  │Service │  │ Service   │
  │  :8081  │  │  :8082   │  │  :8083   │  │ :8084  │  │  :8085    │
  └─────────┘  └──────────┘  └──────────┘  └────────┘  └───────────┘
       │             │              │            │            │
       └─────────────┴──────────────┴────────────┴────────────┘
                                    │
                                    ▼
                        ┌───────────────────────┐
                        │  Discovery Service    │
                        │   (Eureka :8761)      │
                        └───────────────────────┘
```

## Exemples d'utilisation

### Appeler le User Service via la Gateway

```bash
# Au lieu de http://localhost:8081/users
curl http://localhost:8080/api/users

# Créer un utilisateur
curl -X POST http://localhost:8080/api/users \
  -H "Content-Type: application/json" \
  -d '{"nom": "Doe", "prenom": "John", "email": "john@example.com"}'
```

### Appeler l'AI Service via la Gateway

```bash
curl -X POST http://localhost:8080/api/ia/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Comment obtenir un titre de séjour?", "langue": "fr"}'
```

## Configuration CORS

Les origines autorisées par défaut :
- `http://localhost:3000` (React)
- `http://localhost:5173` (Vite)

Pour ajouter d'autres origines, définir la propriété `cors.allowed-origins` dans `application.yml` :

```yaml
cors:
  allowed-origins: http://localhost:3000,http://localhost:5173,https://mon-app.com
```

## Monitoring

### Voir toutes les routes

```bash
curl http://localhost:8080/actuator/gateway/routes | jq
```

### Voir les métriques

```bash
curl http://localhost:8080/actuator/metrics
```

### Health check

```bash
curl http://localhost:8080/actuator/health
```

## Troubleshooting

### La gateway ne démarre pas

Vérifier que :
- Le port 8080 est disponible
- Eureka Server est démarré sur 8761

### Un service n'est pas accessible

1. Vérifier que le service est enregistré dans Eureka : http://localhost:8761
2. Vérifier les logs de la gateway
3. Tester directement le service sans passer par la gateway

### Erreur CORS

Vérifier que l'origine du frontend est dans `CorsConfig.java`.

## Logs utiles

Les logs montrent :
- Les requêtes entrantes avec méthode et URI
- Les réponses sortantes avec code de statut
- Les erreurs de routage

## Sécurité

La gateway n'accepte que les appels du frontend Next.js : chacun porte un
**JWT interne** HS256 de 60 secondes, signé avec `INTERNAL_JWT_SECRET`
(`iss=iadaf-frontend`, `aud=iadaf-backend`). Sans jeton valide, la réponse est
**401** — seuls `/actuator/health` et les pré-vols CORS (`OPTIONS`) passent.
Voir [`SecurityConfig`](src/main/java/com/iadaf/gateway/config/SecurityConfig.java).

[`UserIdentityFilter`](src/main/java/com/iadaf/gateway/filter/UserIdentityFilter.java)
supprime tout en-tête `X-User-Id` envoyé par l'appelant et le réécrit à partir
du sujet du jeton vérifié (absent pour un visiteur anonyme). Les services en
aval revalident eux-mêmes le jeton, qui leur est relayé tel quel.

La gateway refuse de démarrer si `INTERNAL_JWT_SECRET` manque ou fait moins de
32 octets. Le modèle complet est décrit dans [SECURITY.md](../SECURITY.md#-jetons-internes).

## Dépendances

- Spring Boot 4.0.10 (Spring Framework 7)
- Spring Cloud Gateway
- Spring Cloud Netflix Eureka Client

## Performance

- Timeout de connexion : 5 secondes
- Timeout de réponse : 10 secondes
- Basé sur Netty (non-bloquant, réactif)
