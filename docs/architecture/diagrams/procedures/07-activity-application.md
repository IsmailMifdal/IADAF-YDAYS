# Diagramme d'activité — faire sa demande et la suivre jusqu'à la carte

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC28, UC29) ; application mobile, version 22
> **ADR liés** : aucun
> **Réalise** : UC28, UC29 · **Voir aussi** : `05-state-folder.md`, `05-state-document.md`

## Contexte

**Cible** : le parcours de l'application mobile version 22, pour le renouvellement d'un titre de
séjour. IADAF n'envoie rien et ne reçoit rien de la préfecture : la personne fait elle-même chaque
envoi et dit à l'application où elle en est. Les couloirs, ou le début de chaque action,
disent qui agit.

## Diagramme 1 — faire la demande et le dire

```mermaid
---
title: act — UC28 Faire sa demande (cible, application version 22)
---
flowchart TD
  classDef debut fill:#1A2433,stroke:#1A2433
  subgraph U1 ["Usager"]
    Start((" ")):::debut
    Choose["Choisir : Internet, courrier ou préfecture"]
    Send["Faire sa demande hors d'IADAF"]
    Sent{"Demande envoyée ?"}
    Proof{"Une preuve ?"}
    Sure{"Pense l'avoir envoyée ?"}
    Ask["Demander une preuve à la préfecture"]
    Add["Ajouter la preuve"]
  end
  subgraph A1 ["Application IADAF"]
    Guide["Dire ce qui manque, donner le vrai site et les étapes"]
    Confirm["Dossier « Demande à confirmer », rappels gardés"]
    Done["Dossier « Demande faite », rappels du dernier jour arrêtés"]
    End(("◉"))
  end
  Start --> Guide --> Choose --> Send --> Sent
  Sent -->|"pas encore"| Guide
  Sent -->|"oui"| Done
  Sent -->|"je ne sais pas"| Proof
  Proof -->|"oui"| Done
  Proof -->|"non"| Sure
  Sure -->|"non"| Guide
  Sure -->|"oui"| Confirm
  Confirm --> Ask --> Add --> Done
  Done --> End
```

## Diagramme 2 — suivre la demande jusqu'à la carte

```mermaid
---
title: act — UC29 Suivre sa demande jusqu'à la nouvelle carte (cible, application version 22)
---
flowchart TD
  classDef debut fill:#1A2433,stroke:#1A2433
  Start((" ")):::debut
  Keep["Application : garder la preuve, expliquer la suite"]
  Watch["Usager : regarder ses e-mails, son compte officiel ou sa boîte aux lettres"]
  Msg{"Que dit la préfecture ?"}
  AddPiece["Usager : ajouter le papier demandé"]
  ToSend["Application : document « À envoyer », rappel"]
  SendPiece["Usager : l'envoyer à la préfecture avant la date écrite"]
  SentOk["Application : document « Envoyé »"]
  AddExt["Usager : ajouter le papier qui prolonge la carte"]
  KeepExt["Application : garder le papier, rappeler sa date de fin"]
  Help["Usager : se faire aider gratuitement"]
  Pay["Usager : payer la taxe à l'État, prendre sa carte"]
  Check["Usager : vérifier son nom et les dates"]
  Close["Application : dossier<br/>« Dossier terminé »,<br/>proposer de supprimer les papiers de l'hébergeur"]
  End(("◉"))
  Start --> Keep --> Watch --> Msg
  Msg -->|"elle demande un papier"| AddPiece --> ToSend --> SendPiece --> SentOk --> Watch
  Msg -->|"elle prolonge la carte"| AddExt --> KeepExt --> Watch
  Msg -->|"rien après 3 mois, ou refus"| Help --> Watch
  Msg -->|"la carte est prête"| Pay --> Check --> Close --> End
```

## Notes

- « En fait, la demande n'est pas faite » ramène le dossier « À préparer » à tout moment
  (`05-state-folder.md`) ; non dessiné.
- Les papiers d'après la demande sont la preuve, le papier de prolongation et les papiers que la
  préfecture demande en plus (4 au plus dans la version 22).
- Montants, délais et noms de papiers sont dans les écrans de la version 22, qui citent leur source
  officielle ; ce diagramme ne les fixe pas.
- Rien de ce parcours n'est codé : il demande d'abord les statuts manquants de
  `05-state-folder.md`.
