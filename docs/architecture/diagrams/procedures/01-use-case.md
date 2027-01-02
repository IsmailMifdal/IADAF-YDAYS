# Diagramme de cas d'utilisation — dossier et documents

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : étude de design (`docs/design/02-definition.md`,
> `03-information-architecture.md`, PR #269 et #270) ; application mobile, version 22
> **ADR liés** : ADR-0001
> **Réalisé par** : `02-sequence-document-check.md` (UC20, UC30),
> `07-activity-application.md` (UC28, UC29)
> **Voir aussi** : `../overview/01-use-case-overview.md`, `04-class.md`, `05-state-folder.md`,
> `05-state-document.md`

## Contexte

Ce qu'une personne fait pour préparer sa demande, la faire et la suivre. **Cible**, site et
application réunis : UC26 à UC29 n'existent que dans les maquettes de l'application.

## Diagramme

```mermaid
---
title: uc — IADAF — dossier et documents (cible)
---
flowchart LR
  Visitor["👤 Visiteur"]
  subgraph SUBJECT ["IADAF — domaine dossier et documents"]
    subgraph Prepare ["Préparer"]
      UC17(["UC17 Comprendre une démarche"])
      UC18(["UC18 Obtenir sa liste de documents"])
      UC26(["UC26 Garder ou envoyer sa liste, sans compte"])
      UC27(["UC27 Demander un papier à une autre personne"])
    end
    subgraph Apply ["Faire la demande"]
      UC28(["UC28 Être guidé pour faire sa demande"])
    end
    subgraph Follow ["Constituer et suivre son dossier"]
      UC19(["UC19 Suivre son dossier — point d'extension : dossier ouvert"])
      UC20(["UC20 Ajouter un document et le faire contrôler — point d'extension : résultat"])
      UC30(["UC30 Contester un contrôle"])
      UC25(["UC25 Régler ses rappels d'échéance"])
      UC29(["UC29 Suivre sa demande jusqu'à la nouvelle carte"])
    end
  end
  EndUser["👤 Usager"]
  OCR["«actor» Fournisseur d'OCR (facultatif)"]
  Visitor --- UC17
  Visitor --- UC18
  Visitor --- UC26
  Visitor --- UC27
  Visitor --- UC28
  UC17 --- EndUser
  UC18 --- EndUser
  UC26 --- EndUser
  UC27 --- EndUser
  UC28 --- EndUser
  UC19 --- EndUser
  UC20 --- EndUser
  UC30 --- EndUser
  UC25 --- EndUser
  UC29 --- EndUser
  UC20 --- OCR
  UC30 -.->|"«extend» résultat affiché, sauf inconnu"| UC20
```

## Notes

| UC | But | Acteur | Résultat observable |
|---|---|---|---|
| UC17 | Comprendre une démarche : étapes, durée, documents | Visiteur, usager | La personne sait si IADAF peut l'aider |
| UC18 | Répondre à quelques questions et recevoir sa liste | Visiteur, usager | Liste exacte des documents de son cas |
| UC26 | Garder ou envoyer sa liste, sans compte | Visiteur, usager | Un fichier sans nom ni adresse, sur le téléphone ou dans un message |
| UC27 | Demander un papier à son employeur ou à la personne qui l'héberge | Visiteur, usager | Un message prêt, envoyé par la personne elle-même ; avec un compte, le document passe « En attente » |
| UC19 | Savoir où en est son dossier et quoi faire ensuite | Usager | Étape en cours, documents qui manquent |
| UC20 | Ajouter un document et savoir s'il convient | Usager | Document gardé, chiffré ; résultat du contrôle et quoi corriger |
| UC30 | Signaler qu'un contrôle s'est trompé | Usager | Un contrôle contesté de plus dans un compteur anonyme |
| UC25 | Choisir quand être rappelé | Usager | Rappel réglé |
| UC28 | Savoir où et comment faire sa demande | Visiteur, usager | La personne est sur le vrai site officiel, ou sait à qui envoyer |
| UC29 | Garder sa preuve, répondre à la préfecture, recevoir sa carte | Usager | Dossier terminé, date de fin de la nouvelle carte notée |

- Pas d'acteur « préfecture », « employeur » ou « hébergeur » : IADAF n'envoie rien à leur place
  (voir la vue d'ensemble).
- UC20 : le contrôle est un pas du cas, pas un cas à part. Aujourd'hui il est lancé par un bouton,
  pour tous les documents du dossier (`02-sequence-document-check.md`).
- L'ajout exige un pack aujourd'hui. L'étude de design propose un dossier gratuit et un contrôle
  payant : provisoire, à trancher (annexe A.6 de l'étape 3).
- UC30 existe sur le site. Il manque aux maquettes de l'application : à trancher (`docs/design/`
  `04b-app-wireframes.md`, § 6.6, PR #289). UC31 étend UC19 : `../assistant/01-use-case.md`.
- UC25 à UC29 demandent un état du dossier que la base ne connaît pas encore :
  `05-state-folder.md`.
