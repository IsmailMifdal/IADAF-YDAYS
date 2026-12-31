# Diagramme de composants — authentication — état cible de l'ADR-0002

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (§ Jetons et
> sessions ; § Limitation de débit ; UC7)
> **ADR liés** : ADR-0002 (Décision ; Plan de migration ; questions 3, 4 et 6), ADR-0001 (règle 3)
> **Réalise** : UC1 à UC15 (structure commune) · **Voir aussi** : `01a-use-case-account.md`,
> `01b-use-case-billing-and-consent.md`, `02-sequence-sign-in-and-refresh.md`,
> `02-sequence-anonymous-token.md`, `02-sequence-account-erasure.md`,
> `08-deployment-prod.md`, `../architecture/03c-component-gateway-discovery.md`

## Contexte

Qui signe, qui vérifie et qui appelle qui une fois l'étape 6 de l'ADR-0002 livrée. Niveau
conteneurs : un bloc par service, interfaces fournies au bord de `user-service`. Toutes les
flèches sont des appels réseau (`runtime:`), orientées vers le fournisseur. Hors champ :
l'intérieur des services, dont le port `PaymentProvider` (ADR-0001, règle 3) ; les routes une
par une (ADR-0002, Décision) ; l'ordre des messages (séquences 02) ; Eureka (`03c`) ; les nœuds
et les réseaux (`08-deployment-prod.md`).

## Diagramme

```mermaid
---
title: cmp — authentication, état cible après l'étape 6 de l'ADR-0002 (niveau conteneurs)
---
flowchart LR
  Nav["navigateur"]
  Mob["application mobile (Flutter)"]
  Caddy["Caddy — site et api.#lt;domaine#gt;"]
  Front["front Next.js — relaie /api/auth/*, cookies httpOnly, jeton anonyme en cache"]
  GW["api-gateway — vérifie le RS256 ; scope=anonymous sur quatre routes /api/ai (ADR-0002)"]
  API(("API de user-service"))
  JWKS(("JWKS"))
  US["user-service — seul signataire"]
  subgraph Svc ["services vérificateurs — iadaf-security (Java) ; ai-service : sa propre vérification"]
    AI["ai-service"]
    Doc["document-service"]
    Ana["analytics-service"]
    Dem["demarches-service"]
  end
  Google["«système» Google"]
  Stripe["«système» Stripe"]
  Smtp["«système» serveur SMTP"]
  Pg[("PostgreSQL — schéma accounts, rôle iadaf_accounts")]

  Nav -.->|"runtime: site"| Caddy
  Mob -.->|"runtime: api.#lt;domaine#gt;"| Caddy
  Stripe -.->|"runtime: notification, corps brut, api.#lt;domaine#gt;"| Caddy
  Caddy -.->|"runtime: site, X-Forwarded-For"| Front
  Caddy -.->|"runtime: api.#lt;domaine#gt;, X-Forwarded-For"| GW
  Front -.->|"runtime: X-Forwarded-For relayé"| GW
  GW -.->|"runtime"| API
  GW -.->|"runtime"| AI
  GW -.->|"runtime"| Doc
  GW -.->|"runtime"| Ana
  GW -.->|"runtime"| Dem
  US --- API
  US --- JWKS
  GW -.->|"runtime: clés publiques"| JWKS
  Svc -.->|"runtime: clés publiques"| JWKS
  US -.->|"runtime: SQL"| Pg
  US -.->|"runtime: session de paiement"| Stripe
  US -.->|"runtime: SMTP_URL"| Smtp
  US -.->|"runtime: clés publiques de Google"| Google
  US -.->|"runtime: effacement, account:erase — chemin fixé à l'étape 3"| AI
  US -.->|"runtime: effacement, account:erase — chemin fixé à l'étape 3"| Doc
  US -.->|"runtime: effacement, account:erase — chemin fixé à l'étape 3"| Dem
  Doc -.->|"runtime: droit au pack à chaque dépôt, question 6 — chemin fixé à l'étape 3 bis"| API
```

## Notes

- Une seule clé privée, dans `user-service` ; la gateway et les services ne font que vérifier
  (JWKS). Arrivée de chaque bloc, et HS256 accepté jusqu'à l'étape 6 : ADR-0002, Plan de
  migration.
- Quatre services limitent leur débit, chacun dans sa base avec sa clé HMAC (ADR-0002, lignes
  « Limitation de débit » et « Clé HMAC ») ; leurs compteurs ne sont pas dessinés.
- IP du client : ADR-0002, ligne « IP du client ».
- Effacement : `ai-service`, `demarches-service` et `document-service` reçoivent l'ordre ;
  `analytics-service` ne garde pas de donnée de compte (spec UC7, données effacées et
  conservées). Chemin, par la gateway ou en direct : note de `02-sequence-account-erasure.md`.
- Questions tranchées de l'ADR-0002 qui touchent les flèches : le client obtient le jeton
  Google (question 3) ; `user-service` possède le catalogue (question 4) ; `document-service`
  demande le droit au pack à `user-service` à chaque dépôt (question 6).
- Données personnelles qui traversent ces flèches : flux de données `06-data-flow.md`.
