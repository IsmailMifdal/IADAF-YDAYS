# Diagramme de composants — architecture — user-service

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `../../specs/authentication-use-cases.md`
> **ADR liés** : ADR-0001, ADR-0002 (le service devient propriétaire des comptes)
> **Réalise** : aucun UC aujourd'hui ; UC1 à UC15 dans la cible · **Voir aussi** :
> `../authentication/03-component.md` (cible, entre services),
> `03a-component-demarches-service.md` (même forme)

## Contexte

L'intérieur de `user-service` **aujourd'hui** (`DEV`, `c0c70d8`), puis dans la **cible** de
l'ADR-0002. Flèches pleines : dépendances de code ; `runtime:` : appels réseau.

## Diagramme 1 — état actuel

```mermaid
---
title: cmp — user-service, niveau composants (état actuel)
---
flowchart LR
  subgraph Web ["bord web"]
    Ctrl["UserController — /users, droit admin exigé"]
    Sec["SecurityConfig, InternalJwt"]
    Exc["GlobalExceptionHandler, SecurityExceptionHandler"]
  end
  subgraph App ["application"]
    Svc["UserService"]
    Map["UserMapper"]
  end
  subgraph Dom ["domaine"]
    Ent["User"]
  end
  Repo["UserRepository (Spring Data)"]
  Pg[("PostgreSQL — profiles.users")]
  Ctrl --> Svc
  Svc --> Map
  Svc --> Repo
  Svc --> Ent
  Map --> Ent
  Repo --> Ent
  Repo -.->|"runtime: SQL"| Pg
```

## Diagramme 2 — cible (ADR-0002)

```mermaid
---
title: cmp — user-service, niveau composants (cible de l'ADR-0002)
---
flowchart LR
  subgraph Web ["bord web"]
    CAuth["/auth — inscription, connexion, session, mot de passe, compte, jeton anonyme"]
    CPack["packs, achats, prospection"]
    CHook["notification Stripe — corps brut signé"]
    CKeys(("JWKS — clés publiques"))
  end
  subgraph App ["application"]
    SAcc["comptes et mots de passe"]
    STok["jetons et sessions — seul signataire RS256"]
    SErase["effacement et rejeu"]
    SPack["droits aux packs et ventes"]
    SLead["prospection"]
    SRate["limites de débit"]
    SPurge["purge quotidienne"]
  end
  PPay(("PaymentProvider"))
  AStripe["adaptateur Stripe"]
  Repo["repositories (Spring Data)"]
  Stripe["Stripe"]
  Smtp["serveur SMTP"]
  Google["Google"]
  Others["ai, démarches, documents"]
  Pg[("PostgreSQL — schéma accounts")]
  CAuth --> SAcc
  CAuth --> STok
  CAuth --> SErase
  CAuth --> SRate
  CPack --> SRate
  CPack --> SPack
  CPack --> SLead
  CHook --> SPack
  CKeys --> STok
  SAcc --> STok
  SErase --> STok
  SPack ---> PPay
  SAcc --> Repo
  STok --> Repo
  SErase --> Repo
  SPack --> Repo
  SLead --> Repo
  SRate --> Repo
  SPurge --> Repo
  Repo -.->|"runtime: SQL"| Pg
  AStripe ==>|"«realize»"| PPay
  AStripe -.->|"runtime: HTTPS"| Stripe
  SAcc -....->|"runtime: SMTP"| Smtp
  SErase -....->|"runtime: alerte à l'exploitant"| Smtp
  SAcc -....->|"runtime: clés publiques"| Google
  SErase -....->|"runtime: jeton account:erase"| Others
```

## Notes

- Aujourd'hui, le service ne sert aucun cas : le front gère les comptes dans `users.app_users`.
- **Diagramme 2** : les blocs sont des responsabilités tirées de l'ADR-0002 et de la spécification,
  pas des noms de classes. Les noms viendront avec le code des étapes 3 et 3 bis.
- `PaymentProvider` est le seul port : c'est le seul fournisseur que l'ADR-0001 (règle 3) prévoit de
  pouvoir changer ici.
