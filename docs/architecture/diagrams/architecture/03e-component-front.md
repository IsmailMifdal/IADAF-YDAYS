# Diagramme de composants — architecture — front

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : aucune
> **ADR liés** : ADR-0002 (étapes 5 et 6 : ce que le front perd)
> **Réalise** : UC1 à UC8, UC10 à UC15, UC17 à UC21, UC30 (côté client) · **Voir aussi** :
> `03d-component-containers-current.md`, `04-class-data-model.md`,
> `../authentication/03-component.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : l'intérieur du front Next.js. Flèches pleines : dépendances de
code, vers le fournisseur ; `runtime:` : appels réseau. Les composants marqués « ADR-0002 » passent
à `user-service` ou disparaissent dans la cible. Hors champ : l'habillage, les traductions, le
service worker.

## Diagramme

```mermaid
---
title: cmp — front, niveau composants (état actuel)
---
flowchart LR
  subgraph Browser ["navigateur"]
    Forms["composants client : formulaires, PackWorkspace, AccueilChat"]
  end
  subgraph Server ["serveur Next.js"]
    Proxy["proxy.ts — session exigée, politique de sécurité du contenu"]
    Pages["pages serveur : packs, documents, dossiers, tableau de bord, paiement"]
    Auth["auth.ts — Auth.js, sessions (ADR-0002)"]
    subgraph Api ["route handlers /api"]
      RAcc["account, auth, leads (ADR-0002)"]
      RPay["checkout, stripe/webhook, entitlements (ADR-0002)"]
      RDoc["documents, precheck"]
      RAi["ai — relais, liste fermée de routes"]
    end
    subgraph Lib ["lib"]
      LUsers["users, passwordReset, leads (ADR-0002)"]
      LEnt["entitlements, stripe (ADR-0002)"]
      LRate["rateLimit (ADR-0002)"]
      LMail["mailer (ADR-0002)"]
      LBack["demarches, documents"]
      LTok["aiService — signe le jeton interne (ADR-0002)"]
      LDb["db — connexion PostgreSQL (ADR-0002)"]
    end
  end
  Pg[("PostgreSQL")]
  GW["api-gateway"]
  Google["Google"]
  Stripe["Stripe"]
  Smtp["serveur SMTP"]

  Forms -.->|"runtime: fetch /api"| Api
  Proxy --> Auth
  Pages --> Auth
  Pages --> LEnt
  Pages --> LBack
  Auth --> LUsers
  Auth --> LRate
  RAcc --> LUsers
  RAcc --> LRate
  RAcc --> LEnt
  LUsers --> LMail
  LUsers --> LBack
  RPay --> LEnt
  RDoc --> LEnt
  RDoc --> LBack
  RDoc --> LRate
  RDoc --> LTok
  RAi --> LRate
  RAi --> LTok
  LBack --> LTok
  LUsers --> LTok
  LUsers --> LDb
  LEnt --> LDb
  LRate --> LDb
  LDb -.->|"runtime: SQL"| Pg
  LBack -.->|"runtime: HTTP"| GW
  RDoc -.->|"runtime: HTTP"| GW
  RAi -.->|"runtime: HTTP, réponse en flux"| GW
  LTok -.->|"runtime: effacement"| GW
  Auth -.->|"runtime: HTTPS"| Google
  LEnt -.->|"runtime: HTTPS"| Stripe
  Stripe -.->|"runtime: notification signée"| RPay
  LMail -.->|"runtime: SMTP"| Smtp
```

## Notes

- Les route handlers réservés à l'usager vérifient la session par `auth.ts`, et les pages d'un pack
  lisent le catalogue `packsData` ; ces flèches ne sont pas dessinées.
- `/api/health`, omis, répond à la surveillance et vérifie la connexion à PostgreSQL.
- Le relais `ai` n'ouvre que 5 routes ; il ne transmet ni cookie, ni identité envoyée par le
  navigateur.
- Les tables du front sont créées par le code au premier usage, pas par une migration. Dans la
  cible, `user-service` les possède avec Flyway.
- Les limites de débit sont comptées en base, par une empreinte de l'adresse IP ou du compte.
