# Diagramme de classes — assistant et contrôle des documents

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC8, UC21) ; `../procedures/01-use-case.md` (UC20)
> **ADR liés** : ADR-0001 (règle 3)
> **Réalise** : UC8, UC20, UC21 (structure) · **Voir aussi** : `02-sequence-chat.md`,
> `../procedures/02-sequence-document-check.md`, `../architecture/03b-component-ai-service.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : les données d'`ai-service`. À gauche, ce qui est gardé en base
(schéma `ai`) ; à droite, le résultat d'un contrôle, calculé puis renvoyé sans être gardé.

## Diagramme

```mermaid
---
title: class — ai-service, données (état actuel)
---
classDiagram
  direction LR
  class Conversation {
    <<table ai.conversations>>
    +String id
    +String user_id [0..1]
    +String language
    +DateTime created_at
    +DateTime updated_at
  }
  class Message {
    <<table ai.messages>>
    +String id
    +String role
    +String content
    +DateTime created_at
  }
  class Analysis {
    <<non gardé>>
    +String category
    +Status status
    +bool text_read
  }
  class Check {
    <<non gardé>>
    +String id
    +Status status
    +String message
  }
  class Status {
    <<enumeration>>
    ok
    warning
    error
    unknown
  }
  Conversation "1" *-- "0..*" Message : messages
  Analysis "1" *-- "1..*" Check : checks
  Analysis --> "1" Status : le plus grave
  Check --> "1" Status
```

## Notes

- `user_id` est vide pour un visiteur sans compte.
- `role` vaut `user` ou `assistant`.
- Le statut d'un contrôle complet est le plus grave de ses points : `error`, puis `warning`,
  `unknown` et `ok`. « Inconnu » passe avant « bon » : un document non lu n'est jamais annoncé
  conforme.
- `category` vaut `identity`, `address`, `bank` ou `other`.
