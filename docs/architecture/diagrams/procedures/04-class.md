# Diagramme de classes — dossier et documents

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC19, UC20)
> **ADR liés** : ADR-0001 (règle 2 : invariants sur l'entité)
> **Réalise** : UC19, UC20 (structure) · **Voir aussi** : `05-state-folder.md`,
> `../architecture/03a-component-demarches-service.md`, `../assistant/04-class.md`,
> `../architecture/04-class-data-model.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : les classes du domaine de `demarches-service` et de
`document-service`. Les deux services ne partagent ni classe ni clé étrangère ; ils se rejoignent
par l'identifiant du compte et celui du pack. Hors champ : contrôleurs, services, DTO.

## Diagramme 1 — demarches-service

```mermaid
---
title: class — demarches-service, domaine (état actuel)
---
classDiagram
  direction LR
  class Demarche {
    +Long id
    +String titre
    +String description
    +String userId
    +String packSlug
    +String numeroReference
    +String organismeConcerne
    +LocalDate dateDebut
    +LocalDate dateEcheance
    +LocalDate dateFin
    +String notes
    +Boolean active
    +getProgression() Double
  }
  class EtapeDemarche {
    +Long id
    +String titre
    +String description
    +Integer ordre
    +Boolean completee
    +LocalDate dateCompletion
  }
  class CommentaireDemarche {
    +Long id
    +String contenu
    +String userId
  }
  class StatutDemarche {
    <<enumeration>>
    EN_ATTENTE
    EN_COURS
    TERMINEE
    ANNULEE
  }
  class PrioriteDemarche {
    <<enumeration>>
    HAUTE
    MOYENNE
    BASSE
  }
  class TypeDemarche {
    <<enumeration>>
    TITRE_SEJOUR
    NATURALISATION
    VISA
    REGROUPEMENT_FAMILIAL
    CARTE_RESIDENT
    ASILE
    RECOURS
    RENOUVELLEMENT
    ASSURANCE_MALADIE
    AIDE_LOGEMENT
    IMPOTS
    AUTRE
  }
  Demarche "1" *-- "0..*" EtapeDemarche : etapes
  Demarche "1" *-- "0..*" CommentaireDemarche : commentaires
  Demarche --> "1" StatutDemarche : statut
  Demarche --> "1" PrioriteDemarche : priorite
  Demarche --> "1" TypeDemarche : typeDemarche
```

## Diagramme 2 — document-service

```mermaid
---
title: class — document-service, domaine (état actuel)
---
classDiagram
  direction LR
  class StoredDocument {
    +UUID id
    +String userId
    +String packSlug
    +String documentType
    +String originalFilename
    +String contentType
    +int sizeBytes
    +String sha256
    +OffsetDateTime createdAt
  }
  class DocumentContent {
    +UUID documentId
    +byte[] iv
    +byte[] ciphertext
  }
  class DocumentCipher {
    <<service>>
    +encrypt(id, contenu) Encrypted
    +decrypt(id, iv, chiffré) byte[]
  }
  StoredDocument "1" *-- "1" DocumentContent : contenu chiffré
  DocumentCipher ..> DocumentContent : chiffre et déchiffre
```

## Notes

- Une démarche liée à un pack est unique par usager et par pack ; `packSlug` vide = démarche créée
  librement. Ses étapes sont les documents attendus du pack.
- Un document est unique par usager, pack et type : un nouvel ajout remplace l'ancien.
- La composition est aussi en base : supprimer une démarche supprime ses étapes et ses
  commentaires ; supprimer un document supprime son contenu. La démarche supprimée par l'usager
  est seulement masquée (`active` à faux) ; l'effacement du compte la supprime vraiment.
- Le contenu est à part pour que lister les documents ne charge jamais les fichiers. Le chiffrement
  est AES-256-GCM.
- Les règles métier sont aujourd'hui dans `DemarcheService`, pas dans l'entité ; l'ADR-0001
  (règle 2) les y déplace.
- Commentaires : la table et la classe existent, aucune route n'en crée.
- Champs techniques omis : dates de création et de modification.
