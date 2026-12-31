# Diagramme d'états — dossier d'une démarche

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC19, UC28, UC29)
> **ADR liés** : ADR-0001 (règle 2)
> **Réalise** : UC19, UC29 (cycle de vie) · **Voir aussi** : `04-class.md`,
> `07-activity-application.md`, `05-state-document.md`

## Contexte

Le cycle de vie d'un dossier, deux fois : dans le code (**état actuel**) et dans l'application
mobile, version 22 (**cible**, maquettes). Les deux ne se correspondent pas encore : voir les notes.

## Diagramme 1 — état actuel (`demarches-service`)

```mermaid
---
title: stm — dossier, statut dans demarches-service (état actuel)
---
stateDiagram-v2
  direction LR
  state "Dossier gardé" as Garde {
    direction LR
    [*] --> EnAttente
    EnAttente --> EnCours : document attendu ajouté
    EnCours --> Terminee : changer le statut / noter la date de fin
    EnCours --> Annulee : changer le statut
    EnAttente --> Annulee : changer le statut
  }
  [*] --> Garde : ouvrir « Mes dossiers » avec un pack / créer le dossier
  Garde --> [*] : compte effacé

  EnAttente : En attente (EN_ATTENTE)
  EnCours : En cours (EN_COURS)
  Terminee : Terminée (TERMINEE)
  Annulee : Annulée (ANNULEE)
```

## Diagramme 2 — cible (application, version 22)

```mermaid
---
title: stm — dossier dans l'application, version 22 (cible)
---
stateDiagram-v2
  direction LR
  state "Dossier gardé" as Garde {
    direction LR
    [*] --> APreparer
    APreparer --> Faite : « elle est envoyée »
    APreparer --> AConfirmer : « je crois l'avoir envoyée », sans preuve
    AConfirmer --> Faite : preuve ou papier de prolongation ajouté
    Faite --> Terminee : « j'ai ma nouvelle carte »
    AConfirmer --> Terminee : « j'ai ma nouvelle carte »
    Faite --> APreparer : « en fait, la demande n'est pas faite »
    AConfirmer --> APreparer : « en fait, la demande n'est pas faite »
  }
  [*] --> Garde : enregistrer sa liste
  Garde --> [*] : compte effacé

  APreparer : À préparer
  Faite : Demande faite
  AConfirmer : Demande à confirmer
  Terminee : Dossier terminé
```

## Notes

- **Diagramme 1** : seules la création et le passage à « En cours » viennent d'une action de
  l'usager sur le site. Les autres changements passent par l'API (`PATCH /demarches/{id}/statut`)
  et aucun écran ne l'appelle.
- Le code accepte n'importe quel passage d'un statut à un autre, retour compris ; le diagramme ne
  montre que ceux qui ont un sens. L'ADR-0001 (règle 2) placera cette règle dans l'entité.
- Retirer un document décoche son étape, sans ramener le dossier « En attente ».
- La suppression par l'usager n'est pas un statut : le dossier est masqué (`active` à faux).
- « Document attendu ajouté » ne compte que si le dossier existe déjà : voir le défaut noté dans
  `02-sequence-document-check.md`.
- **Diagramme 2** : en « Demande à confirmer », les rappels du dernier jour continuent. L'état vient de ce que la personne déclare. IADAF n'est pas relié à la
  préfecture et ne peut pas le vérifier.
- **Écart à combler avant de coder l'application** :

| Version 22 | Statut du code le plus proche | Ce qui manque |
|---|---|---|
| À préparer | En attente, puis En cours | rien |
| Demande à confirmer | aucun | un statut, ou « demande faite » sans preuve |
| Demande faite | aucun | un statut, la date et le moyen d'envoi |
| Dossier terminé | Terminée | rien |
| aucun | Annulée | à garder ou à retirer |
