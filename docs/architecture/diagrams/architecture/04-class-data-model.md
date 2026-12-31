# Diagramme de classes — modèle de données

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `../../specs/authentication-use-cases.md` (§ Conservation)
> **ADR liés** : ADR-0002 (les tables du front passent au schéma `accounts`)
> **Réalise** : UC1 à UC16, UC20, UC30 (données) · **Voir aussi** : `../procedures/04-class.md`
> (démarches, documents), `../assistant/04-class.md` (conversations),
> `../authentication/06-data-flow.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : qui possède quelles données. Un schéma et un compte PostgreSQL
par service ; aucune clé étrangère ne traverse deux schémas. Le diagramme 1 donne la carte des
schémas ; le 2 détaille les tables du front ; le 3, les compteurs et la table inutilisée. Les tables
des démarches, des documents et des conversations ont leur propre diagramme.

## Diagramme 1 — schémas et propriétaires

```mermaid
---
title: cmp — schémas PostgreSQL et leur propriétaire (état actuel)
---
flowchart LR
  Front["front — rôle iadaf_frontend"]
  User["user-service — rôle iadaf_profiles"]
  Dem["demarches-service — rôle iadaf_demarches"]
  Doc["document-service — rôle iadaf_documents"]
  Ana["analytics-service — rôle iadaf_analytics"]
  AI["ai-service — rôle iadaf_ai"]
  subgraph Pg ["PostgreSQL"]
    SUsers[("users — comptes, droits aux packs, liens, prospection")]
    SBill[("billing — ventes")]
    SRate[("ratelimit — compteurs de débit")]
    SEra[("erasures — comptes effacés")]
    SProf[("profiles — inutilisé")]
    SDem[("demarches — démarches, étapes, commentaires")]
    SDoc[("documents — documents chiffrés")]
    SAna[("analytics — compteurs anonymes")]
    SAi[("ai — conversations, messages")]
  end
  Front ---> SUsers
  Front ---> SBill
  Front ---> SRate
  Front ---> SEra
  User ---> SProf
  Dem --> SDem
  Doc --> SDoc
  Ana ---> SAna
  AI --> SAi
  SDem -.->|"user_id, sans clé étrangère"| SUsers
  SDoc -.->|"user_id, sans clé étrangère"| SUsers
  SAi -.->|"user_id, sans clé étrangère"| SUsers
```

## Diagramme 2 — comptes et achats (front)

```mermaid
---
title: class — tables des comptes et des achats (état actuel)
---
classDiagram
  direction LR
  class app_users {
    <<table users>>
    +UUID id
    +String email
    +String name [0..1]
    +String password_hash [0..1]
    +String image [0..1]
    +String provider
    +DateTime sessions_revoked_at [0..1]
  }
  class pack_entitlements {
    <<table users>>
    +UUID id
    +String pack_slug
    +int amount_cents
    +String stripe_session_id [0..1]
    +DateTime created_at
  }
  class password_reset_tokens {
    <<table users>>
    +String token_hash
    +DateTime expires_at
  }
  class lead_emails {
    <<table users>>
    +UUID id
    +String email
    +String source
    +String consent_version
    +DateTime consented_at
    +String unsubscribe_token
  }
  class sales {
    <<table billing>>
    +String stripe_session_id
    +String pack_slug
    +int amount_cents
    +String currency
    +DateTime paid_at
  }
  class journal {
    <<table erasures>>
    +UUID user_id
    +DateTime erased_at
  }
  app_users "1" *-- "0..*" pack_entitlements : droits aux packs
  app_users "1" *-- "0..*" password_reset_tokens : liens
  pack_entitlements "0..1" -- "0..1" sales : même session Stripe
  journal ..> app_users : compte effacé
  app_users .. lead_emails : même adresse
```

## Diagramme 3 — compteurs et table inutilisée

```mermaid
---
title: class — compteurs anonymes et profils (état actuel)
---
classDiagram
  direction LR
  class document_check_counts {
    <<table analytics>>
    +Date day
    +String category
    +String check_id
    +String status
    +int count
  }
  class document_check_disputes {
    <<table analytics>>
    +Date day
    +String category
    +String check_id
    +String status
    +int count
  }
  class counters {
    <<table ratelimit>>
    +String bucket
    +DateTime window_start
    +int hits
  }
  class users {
    <<table profiles, inutilisée>>
    +Long id
    +String nom
    +String prenom
    +String email
    +String languePreferee
  }
  document_check_disputes .. document_check_counts : taux d'erreur d'un contrôle
```

## Notes

- **Les comptes sont dans `users.app_users`**, tenus par le front. `profiles.users`, de
  `user-service`, porte un nom proche mais ne sert à rien aujourd'hui.
- Supprimer un compte supprime ses droits et ses liens par cascade. Ses démarches, documents et
  conversations sont effacés par un appel à chaque service, car aucune clé ne les relie en base.
- `sales` ne contient ni nom, ni adresse, ni compte : le registre survit 10 ans au compte.
- `journal` garde seulement l'identifiant, 30 jours, pour rejouer les effacements après une
  restauration.
- `counters` garde une empreinte de l'adresse IP ou du compte, jamais la valeur.
- **Cible** (ADR-0002) : `users`, `billing`, `ratelimit` et `erasures` sont réunis dans le schéma
  `accounts` de `user-service`, avec les sessions ; `profiles` disparaît.
- `pack_entitlements` et `sales` portent la même session Stripe, sans clé étrangère.
- Colonnes de date omises quand elles ne servent qu'au suivi (`created_at`, `updated_at`).
- `profiles.users` a d'autres colonnes, omises : téléphone, pays d'origine, ville, notes.
