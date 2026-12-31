# Diagramme de séquence — authentication — jeton anonyme

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (§ Jetons et
> sessions ; § Limitation de débit)
> **ADR liés** : ADR-0002 (jeton anonyme, routes du jeton anonyme, limitation de débit, IP du
> client, clé HMAC)
> **Réalise** : UC8 · **Voir aussi** : `01a-use-case-account.md`, `03-component.md`

## Contexte

Comment un visiteur utilise l'assistant sans compte : le client obtient un jeton anonyme de
`user-service`, puis l'envoie à `ai-service` par la gateway. État visé après l'étape 5 de
l'ADR-0002 ; jusque-là, le front signe un jeton interne HS256 sans `sub` et limite lui-même les
appels. Client = le front côté serveur (site) ou l'application mobile (par `api.<domaine>`).

## Diagrammes

Deux phases, un diagramme chacune. Les gardes d'un `alt` sont évaluées dans l'ordre.

### Obtenir le jeton

```mermaid
sequenceDiagram
  title sd — UC8 Obtenir un jeton anonyme (backend)
  participant C as client (front ou mobile)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)

  Note over C: front : aucun jeton en cache ou expiration proche, un seul appel à la fois. Mobile : au besoin
  C->>G: POST /api/auth/anonymous (mobile : X-Forwarded-For)
  G->>U: POST /api/auth/anonymous (mobile : X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP, ou compteur du front sans X-Forwarded-For)
  DB-->>U: compteur
  alt trop d'essais
    U-->>G: 429, Retry-After
    G-->>C: 429
    Note over C: front : garde l'ancien jeton s'il vaut encore, sinon 503 au visiteur
  else sous la limite
    U->>U: signer le jeton anonyme (RS256)
    U-->>G: 200 jeton anonyme
    G-->>C: 200 jeton anonyme
    Note over C: front : un jeton en cache côté serveur et partagé, mobile : le sien
  end
```

### Utiliser l'assistant

```mermaid
sequenceDiagram
  title sd — UC8 Utiliser l'assistant sans compte (backend)
  actor V as Visiteur
  participant C as client (front ou mobile)
  participant G as api-gateway
  participant A as ai-service
  participant L as fournisseur LLM

  V->>C: question ou document
  C->>G: POST /api/ai/chat (jeton anonyme, X-Forwarded-For)
  G->>G: vérifier le jeton (RS256, JWKS) et la route
  alt jeton expiré ou invalide
    G-->>C: 401
    Note over C: un seul renouvellement (diagramme 1), puis un nouvel essai
    C-->>V: réessayer plus tard, si le nouvel essai échoue
  else route hors de la liste du jeton anonyme
    G-->>C: 403
    C-->>V: réservé aux comptes
  else jeton et route acceptés
    G->>A: POST /api/ai/chat (jeton anonyme, X-Forwarded-For)
    A->>A: vérifier le jeton, compter l'appel (empreinte HMAC de l'IP, plafond global)
    alt trop d'appels
      A-->>G: 429, Retry-After
      G-->>C: 429
      C-->>V: réessayer plus tard
    else sous la limite
      A->>L: question
      L-->>A: réponse
      A->>A: enregistrer la conversation, sans compte (chat)
      A-->>G: 200 réponse
      G-->>C: 200 réponse
      C-->>V: réponse
    end
  end
```

## Notes

- Règles (durée, `scope`, routes acceptées, limites, IP du client) : spec et ADR-0002 cités en
  tête ; ce diagramme ne les répète pas. `POST /api/ai/chat` vaut pour chaque route de la liste,
  sauf `GET /api/ai/health` (ni compteur ni LLM).
- Le jeton du front est partagé : la limite par visiteur repose sur l'IP (ADR-0002, IP du client).
- Pannes : `user-service` ou sa base indisponible, 503 et pas de nouveau jeton (le jeton en cache
  vaut jusqu'à son expiration) ; JWKS injoignable, 503 et pas 401 ; `ai-service` ou fournisseur
  LLM indisponible, 5xx, « assistant indisponible ».
- Données personnelles qui traversent : question ou document (peut en contenir, même sensibles),
  envoyé au fournisseur LLM, hors UE avec OpenAI (T3) ; conversation du chat gardée dans le
  schéma `ai`, sans compte (durée : registre T3) ; IP (`X-Forwarded-For`, compteurs T5). Repris
  dans `06-data-flow.md`.
- Appel du front, sans `X-Forwarded-For` : un compteur à part, 60 par heure, sur cette route
  seulement ; le relais `/api/auth/*` du front l'exclut (ADR-0002, question 11).
