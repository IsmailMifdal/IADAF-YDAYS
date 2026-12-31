# Diagramme de composants — architecture — document-service

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `../procedures/01-use-case.md` (UC20)
> **ADR liés** : ADR-0001 (règle 1), ADR-0002 (question 6)
> **Réalise** : UC7 (effacement), UC20 · **Voir aussi** :
> `../procedures/02-sequence-document-check.md`, `../procedures/04-class.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : l'intérieur de `document-service`. Flèches pleines :
dépendances de code ; `runtime:` : appels réseau ou horloge.

## Diagramme

```mermaid
---
title: cmp — document-service, niveau composants (état actuel)
---
flowchart LR
  Clock["horloge, chaque nuit à 3 h 30"]
  subgraph Web ["bord web"]
    Ctrl["DocumentController — /documents"]
    Sec["SecurityConfig, InternalJwt"]
    Exc["GlobalExceptionHandler, SecurityExceptionHandler"]
  end
  subgraph App ["application"]
    Svc["DocumentService"]
  end
  subgraph Store ["storage"]
    Types["FileTypes — format réel du fichier"]
    Cipher["DocumentCipher — AES-256-GCM"]
  end
  subgraph Dom ["domaine"]
    Ent["StoredDocument, DocumentContent"]
  end
  Repo["DocumentRepository, DocumentContentRepository (Spring Data)"]
  Pg[("PostgreSQL — schéma documents")]
  SCH["SecurityContextHolder (Spring Security)"]
  Ctrl --> Svc
  Svc --> Types
  Svc --> Cipher
  Svc --> Ent
  Svc --> Repo
  Svc -->|"écart à la règle 1 : identité lue dans le service"| SCH
  Repo --> Ent
  Repo -.->|"runtime: SQL"| Pg
  Clock -.->|"runtime: purge des documents de plus de 180 jours"| Svc
```

## Notes

- La base ne voit jamais un fichier en clair : le service chiffre avant d'écrire et compare
  l'empreinte après avoir déchiffré.
- Le document d'une autre personne répond 404, comme un document qui n'existe pas.
- Cible : l'identité est lue au bord web (ADR-0001, règle 1) ; le droit au pack est demandé à
  `user-service` à chaque ajout (ADR-0002, question 6). La structure ne change pas autrement.
