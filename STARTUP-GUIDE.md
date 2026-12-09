# 🚀 IA-DAF — Guide de démarrage

Deux façons de lancer le projet : **tout en Docker** (recommandé) ou **en mode
développement** avec rechargement à chaud sur le frontend.

---

## Prérequis

| Outil | Requis pour |
|-------|-------------|
| 🐳 Docker + Docker Compose | Toute la stack |
| 📦 Node.js 24 LTS | Développement frontend (Node 20 est en fin de vie) |
| 🐍 Python 3.12+ | Développement de l'AI Service |
| ☕ Java 17 + Maven 3.8+ | Développement des services Spring |

---

## Option A — Tout en Docker

### 1. Configurer l'environnement

```bash
cp .env.example .env
```

Renseigner au minimum dans `.env` :

```bash
OPENAI_API_KEY=sk-...                  # sans elle, le chatbot tourne en mode dégradé
AUTH_SECRET=$(openssl rand -base64 32) # obligatoire, la stack refuse de démarrer sans
INTERNAL_JWT_SECRET=$(openssl rand -hex 32)        # obligatoire, 32 octets minimum
DOCUMENT_ENCRYPTION_KEY=$(openssl rand -base64 32) # obligatoire, 32 octets en base64
POSTGRES_PASSWORD=...                  # à changer hors développement
```

Les valeurs d'exemple de `.env.example` sont des textes descriptifs, pas des
clés : celles d'`INTERNAL_JWT_SECRET` et de `DOCUMENT_ENCRYPTION_KEY` sont
refusées au démarrage (trop courte, ou pas du base64 de 32 octets), et celle
d'`AUTH_SECRET` doit être remplacée, car elle est publique.

Optionnel — sans ces variables, le bouton de paiement affiche « non configuré » :

```bash
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

### 2. Démarrer

```bash
docker compose up -d --build
```

Le premier build est long : l'AI Service installe PyTorch et ses dépendances.

### 3. Vérifier

```bash
docker compose ps                      # tous "healthy", sauf db-provision (terminé) et mailpit (sans healthcheck)
bash tests/health-checks/check-all-services.sh
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API Gateway | http://localhost:8080/actuator/health |
| AI Service (Swagger) | http://localhost:8086/docs |
| Eureka | http://localhost:8761 |

---

## Option B — Mode développement

Infrastructure en Docker, frontend en local.

### 1. Base de données

```bash
docker compose up -d postgres
```

### 2. Backend

```bash
docker compose up -d discovery-service api-gateway ai-service
```

Ou en local, dans cet ordre (le gateway a besoin d'Eureka) :

```bash
cd discovery-service && mvn spring-boot:run   # terminal 1
cd api-gateway       && mvn spring-boot:run   # terminal 2

cd ai-service                                  # terminal 3
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8086
```

### 3. Frontend

```bash
cd front
cp .env.example .env.local    # renseigner AUTH_SECRET et DATABASE_URL
npm install
npm run dev                   # http://localhost:3000
```

### 4. Webhook Stripe (si vous testez le paiement)

Stripe doit pouvoir joindre votre machine :

```bash
stripe login
stripe listen --forward-to localhost:3000/api/stripe/webhook
```

Reporter le secret `whsec_...` affiché dans `STRIPE_WEBHOOK_SECRET`, puis
redémarrer le frontend.

Carte de test : `4242 4242 4242 4242`, date future, CVC quelconque.

---

## 📊 Ports utilisés

En développement, tous ces ports sont publiés sur `127.0.0.1` uniquement
(`docker-compose.yml` pour le frontend, `docker-compose.override.yml` pour les
autres). En production, seul Caddy publie 80 et 443 (voir DEPLOYMENT.md).

| Service | Port | URL |
|---------|------|-----|
| Frontend (Next.js) | 3000 | http://localhost:3000 |
| API Gateway | 8080 | http://localhost:8080 |
| User Service | 8081 | http://localhost:8081 |
| Demarches Service | 8082 | http://localhost:8082 |
| Document Service | 8083 | http://localhost:8083 |
| Analytics Service | 8085 | http://localhost:8085 |
| AI Service | 8086 | http://localhost:8086 |
| Discovery (Eureka) | 8761 | http://localhost:8761 |
| PostgreSQL | 5432 | localhost:5432 |
| Mailpit (e-mails de dev) | 8025 | http://127.0.0.1:8025 |

---

## 🐛 Problèmes courants

### `AUTH_SECRET is required`

`docker compose` refuse de démarrer le frontend sans ce secret. Générez-le :

```bash
echo "AUTH_SECRET=$(openssl rand -base64 32)" >> .env
```

### Port déjà utilisé

```bash
# Linux / macOS
lsof -ti:3000 | xargs kill -9

# Windows (PowerShell)
Get-NetTCPConnection -LocalPort 3000 | Select-Object -ExpandProperty OwningProcess | ForEach-Object { Stop-Process -Id $_ -Force }
```

### PostgreSQL inaccessible

```bash
docker compose restart postgres
docker exec iadaf-postgres pg_isready -U iadaf_user
```

### Les tables `app_users` / `pack_entitlements` n'existent pas

Les scripts de `docker/postgres/init/` ne s'exécutent **que sur un volume
vierge**. Sur une base existante, le frontend crée les tables tout seul au
premier accès — ouvrez http://localhost:3000 une fois.

### Registre Eureka vide

Le Discovery Service doit démarrer en premier ; au premier démarrage, comptez
plusieurs minutes pour que les autres s'enregistrent (jusqu'à ~85 s pour Eureka
et ~370 s pour les JVM sur une machine chargée, d'après `docker-compose.yml`). `docker compose up` respecte l'ordre via les
`healthcheck`.

### Le chatbot répond en mode dégradé

`OPENAI_API_KEY` est absente ou invalide :

```bash
docker compose logs ai-service | grep -i openai
```

---

## ✅ Checklist de validation

- [ ] `.env` créé, `AUTH_SECRET`, `INTERNAL_JWT_SECRET`, `DOCUMENT_ENCRYPTION_KEY` et `OPENAI_API_KEY` renseignés
- [ ] `docker compose ps` — tous les services sont `healthy` (sauf `db-provision`, terminé, et `mailpit`)
- [ ] http://localhost:3000 répond
- [ ] Création de compte puis connexion fonctionnelles
- [ ] Une route privée (`/myFolders`) redirige vers `/login` en navigation privée
- [ ] http://localhost:8086/ai/health renvoie `200`
- [ ] Eureka liste `API-GATEWAY`, `AI-SERVICE`, `USER-SERVICE`, `DEMARCHES-SERVICE`, `DOCUMENT-SERVICE` et `ANALYTICS-SERVICE`

---

## 🔐 Identifiants par défaut (DÉVELOPPEMENT UNIQUEMENT)

**PostgreSQL** — `iadaf_user` / `iadaf_password` / base `iadaf_db`

Il n'y a **pas de compte applicatif par défaut** : les utilisateurs se créent
via `/register`.

⚠️ Ne jamais mettre en ligne avec ce `.env` : sur un serveur, le `.env` est
créé par `deploy/generate-secrets.sh`, qui tire tous les secrets au hasard —
voir [DEPLOYMENT.md](DEPLOYMENT.md) et [SECURITY.md](SECURITY.md).
