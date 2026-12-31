# Diagramme de composants — architecture — conteneurs, état actuel

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : aucune (vue d'ensemble de la structure)
> **ADR liés** : ADR-0001 (décision 1 : garder Eureka ; étape 1, faite), ADR-0002 (cible)
> **Réalise** : aucun UC directement · **Voir aussi** : `03c-component-gateway-discovery.md`
> (avant l'étape 1), `../authentication/03-component.md` (cible), `08-deployment-current.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : qui appelle qui. Niveau conteneurs, un bloc par service. Toutes
les flèches sont des appels réseau, orientées vers le fournisseur. Hors champ : l'intérieur des
services (`03a`, `03b`, `03e` à `03h`), les nœuds et Caddy (`08-deployment-current.md`).

## Diagramme

```mermaid
---
title: cmp — IADAF, conteneurs (état actuel)
---
flowchart LR
  Nav["navigateur"]
  Front["front Next.js — sessions, achats, prospection, limites de débit, seul signataire du jeton interne"]
  GW["api-gateway — 5 routes, vérifie le jeton interne, pose X-User-Id"]
  Eureka["discovery-service (Eureka)"]
  subgraph Svc ["services — chacun vérifie de nouveau le jeton interne"]
    User["user-service — aucun appelant"]
    Dem["demarches-service"]
    Doc["document-service"]
    Ana["analytics-service"]
    AI["ai-service"]
  end
  Pg[("PostgreSQL — 9 schémas, un compte par service")]
  Chroma[("ChromaDB — fichiers locaux")]
  Google["«système» Google"]
  Stripe["«système» Stripe"]
  Smtp["«système» serveur SMTP"]
  LLM["«système» fournisseur de LLM"]
  OCR["«système» fournisseur d'OCR (facultatif)"]

  Nav -.->|"runtime: site"| Front
  Stripe -.->|"runtime: notification signée"| Front
  Front -.->|"runtime: HTTP /api, jeton interne 60 s"| GW
  Front -.->|"runtime: SQL, users, billing, ratelimit, erasures"| Pg
  Front -.->|"runtime: connexion"| Google
  Front -.->|"runtime: session de paiement"| Stripe
  Front -.->|"runtime: lien de réinitialisation"| Smtp
  GW -.->|"runtime: registre"| Eureka
  GW -.->|"runtime"| User
  GW -.->|"runtime"| Dem
  GW -.->|"runtime"| Doc
  GW -.->|"runtime"| Ana
  GW -.->|"runtime: délai de 90 s"| AI
  Svc -.->|"runtime: enregistrement"| Eureka
  Svc -.->|"runtime: SQL, son schéma"| Pg
  AI -.->|"runtime: lire un document, compter un contrôle"| GW
  AI -.->|"runtime: fiches officielles"| Chroma
  AI -.->|"runtime: HTTPS"| LLM
  AI -.->|"runtime: HTTPS"| OCR
```

## Notes

- Le front n'est pas qu'une interface : il tient les comptes, les sessions, les achats et les
  limites de débit, et parle directement à PostgreSQL. L'ADR-0002 déplace ce travail vers
  `user-service`.
- `user-service` a une route et une table (`profiles.users`) que rien n'appelle : ses routes
  exigent un droit `admin` qu'aucun jeton de l'application ne porte.
- `ai-service` est le seul service qui en appelle d'autres ; il repasse par la passerelle avec le
  jeton de l'usager, qui vit 60 secondes.
- L'étape 1 de l'ADR-0001 a retiré le disjoncteur, le contrôleur de repli et les appels
  d'`analytics-service` vers deux services. `CorsConfig` reste dans la passerelle, sans utilité :
  le navigateur n'appelle que le front.
- L'application mobile n'est pas codée : elle n'apparaît que dans la cible.
