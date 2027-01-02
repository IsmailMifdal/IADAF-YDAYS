# Diagramme de cas d'utilisation — vue d'ensemble

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `../../specs/authentication-use-cases.md` (UC1 à UC16) ; étude de design
> (`docs/design/02-definition.md`, `03-information-architecture.md`, PR #269 et #270)
> **ADR liés** : ADR-0002
> **Réalisé par** : un diagramme détaillé par domaine (colonne « Détail » du tableau)
> **Voir aussi** : `../../traceability-matrix.md`

## Contexte

Tous les buts que servent le site, l'application mobile et l'exploitation d'IADAF, sur une page.
**Cible** : ce que le produit doit offrir. La colonne « Aujourd'hui » du tableau dit ce que le code
fait déjà. Chaque boîte regroupe les cas d'un domaine ; le détail est dans le fichier du domaine.

## Diagramme

```mermaid
---
title: uc — IADAF — vue d'ensemble (cible)
---
flowchart LR
  Visitor["👤 Visiteur"]
  EndUser["👤 Usager"]
  Helper["👤 Accompagnant"]
  Admin["👤 Administrateur"]
  Operator["👤 Exploitant"]
  subgraph SUBJECT ["IADAF"]
    Account(["Compte et connexion — UC1 à UC7, UC10, UC11"])
    File(["Dossier et documents — UC17 à UC20, UC25 à UC30"])
    Assistant(["Assistant — UC8, UC21, UC31"])
    Billing(["Achats et vie privée — UC12 à UC16"])
    Support(["Accompagnement et administration — UC22 à UC24"])
    Ops(["Exploitation — UC9"])
  end
  Ext1["«actor» Google"]
  Ext2["«actor» Service d'e-mail"]
  Ext3["«actor» Fournisseur de LLM"]
  Ext4["«actor» Fournisseur d'OCR (facultatif)"]
  Ext5["«actor» Stripe"]
  Visitor --- Account
  Visitor --- File
  Visitor --- Assistant
  Visitor --- Billing
  EndUser --- Account
  EndUser --- File
  EndUser --- Assistant
  EndUser --- Billing
  Helper --- Account
  Helper --- Support
  Admin --- Account
  Admin --- Support
  Operator --- Account
  Operator --- Billing
  Operator --- Ops
  Account --- Ext1
  Account --- Ext2
  Assistant --- Ext3
  File --- Ext4
  Assistant --- Ext4
  Billing --- Ext5
```

## Notes

| UC | But | Acteur | Aujourd'hui | Détail |
|---|---|---|---|---|
| UC1 à UC7, UC10, UC11 | Créer un compte, se connecter, le gérer, l'effacer | Visiteur, usager | fait par le front, sans confirmation de l'adresse (UC1) ; `user-service` les reprend (ADR-0002) | `../authentication/01a-use-case-account.md` |
| UC8 | Utiliser l'assistant sans compte | Visiteur | fait | `../assistant/01-use-case.md` |
| UC9 | Restaurer une sauvegarde sans faire revenir les comptes effacés | Exploitant | fait par un script | `../authentication/01a-use-case-account.md` |
| UC12 à UC15 | Acheter un pack, voir ses achats, prospection | Usager, visiteur | fait par le front | `../authentication/01b-use-case-billing-and-consent.md` |
| UC16 | Exporter ses données | Usager | à faire | `../authentication/01b-use-case-billing-and-consent.md` |
| UC17 | Comprendre une démarche | Visiteur, usager | en partie : liste des démarches et packs, sans fiche par étapes | `../procedures/01-use-case.md` |
| UC18 | Obtenir sa liste de documents | Visiteur, usager | en partie : liste fixe par pack, sans questions | `../procedures/01-use-case.md` |
| UC19 | Suivre son dossier | Usager | en partie : dossiers des packs achetés | `../procedures/01-use-case.md` |
| UC20 | Ajouter un document et le faire contrôler | Usager | fait, pack exigé ; contrôle codé mais fermé en production jusqu'à l'analyse d'impact | `../procedures/01-use-case.md` |
| UC21 | Interroger l'assistant | Usager | fait | `../assistant/01-use-case.md` |
| UC22 | Suivre plusieurs bénéficiaires | Accompagnant | à faire ; périmètre ouvert (question Q2) | cette page |
| UC23 | Consulter les statistiques et la qualité de l'IA | Administrateur | compteurs en base, sans écran | cette page |
| UC24 | Gérer les contenus des démarches | Administrateur | à faire | cette page |
| UC25 | Régler ses rappels d'échéance | Usager | à faire | `../procedures/01-use-case.md` |
| UC26 | Garder ou envoyer sa liste, sans compte | Visiteur, usager | à faire (application, version 22) | `../procedures/01-use-case.md` |
| UC27 | Demander un papier à une autre personne | Visiteur, usager | à faire (application, version 22) | `../procedures/01-use-case.md` |
| UC28 | Être guidé pour faire sa demande | Visiteur, usager | à faire (application, version 22) | `../procedures/01-use-case.md` |
| UC29 | Suivre sa demande jusqu'à la nouvelle carte | Usager | à faire (application, version 22) | `../procedures/01-use-case.md` |
| UC30 | Contester un contrôle | Usager | fait | `../procedures/01-use-case.md` |
| UC31 | Comprendre un courrier officiel | Usager | à valider avant tout écran (GitHub #279) | `../assistant/01-use-case.md` |

- **Correspondance avec l'étude de design**, qui numérotait ses cas de P1 à P13 en attendant :
  P1 = UC17, P2 = UC18, P3 = UC19, P4 = UC20, P5 = UC21, P7 = UC12, P9 = UC16, P10 = UC22,
  P11 = UC23, P12 = UC24, P13 = UC25. P6 (changer de langue) est une exigence de tout écran, pas
  un but ; P8 n'a pas été attribué.
- UC26 à UC29 viennent de l'étude de l'application mobile, version 22 (59 parcours) ; UC30 existait
  dans le code sans cas ; UC31 vient de GitHub #279.
- Visiteur et usager : deux rôles d'une même personne, avant et après la connexion ; pas de
  généralisation. Accompagnant et administrateur : rôle donné au compte, jamais choisi à
  l'inscription ; sur le site seulement.
- L'employeur, la personne qui héberge et la préfecture ne sont pas des acteurs : IADAF ne leur
  envoie rien et n'en reçoit rien. L'usager leur écrit lui-même.
- Application mobile : les cas du visiteur et de l'usager, sauf UC12 (achat) et UC15
  (désinscription), qui restent sur le site. UC30 (contester un contrôle) et UC31 (courrier
  officiel) ne sont pas dans les maquettes de la version 22 : à trancher.
