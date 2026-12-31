# Diagramme de cas d'utilisation — assistant

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer) ; UC31 : GitHub #279
> **Spécifications** : étude de design (`docs/design/03-information-architecture.md`, PR #270 ;
> `03b-app-information-architecture.md`, annexe B.4, PR #282)
> **ADR liés** : ADR-0001, ADR-0002 (jeton anonyme)
> **Réalisé par** : `02-sequence-chat.md` (UC8, UC21), `07-activity-official-letter.md` (UC31)
> **Voir aussi** : `../overview/01-use-case-overview.md`, `04-class.md`

## Contexte

Ce qu'une personne demande à l'intelligence artificielle d'IADAF. UC8 et UC21 existent ; UC31 est
une **proposition** à valider avant de dessiner un écran.

## Diagramme

```mermaid
---
title: uc — IADAF — assistant (cible)
---
flowchart LR
  Visitor["👤 Visiteur"]
  EndUser["👤 Usager"]
  subgraph SUBJECT ["IADAF — domaine assistant"]
    UC8(["UC8 Utiliser l'assistant sans compte"])
    UC21(["UC21 Interroger l'assistant"])
    UC31(["UC31 Comprendre un courrier officiel (proposition)"])
    UC19(["UC19 Suivre son dossier — point d'extension : dossier ouvert"])
  end
  LLM["«actor» Fournisseur de LLM"]
  OCR["«actor» Fournisseur d'OCR (facultatif)"]
  Visitor --- UC8
  EndUser --- UC21
  EndUser --- UC31
  EndUser --- UC19
  UC8 ---- LLM
  UC21 ---- LLM
  UC31 ---- LLM
  UC31 ---- OCR
  UC31 -.->|"«extend» courrier ajouté au dossier"| UC19
```

## Notes

| UC | But | Acteur | Résultat observable |
|---|---|---|---|
| UC8 | Poser une question, traduire ou faire analyser un texte sans compte | Visiteur | Réponse dans sa langue ; rien n'est rattaché à un compte ; nombre d'appels limité |
| UC21 | Poser une question dans sa langue et recevoir une réponse fondée sur les fiches officielles | Usager | Réponse et sources ; conversation gardée avec le compte |
| UC31 | Savoir ce que dit un courrier reçu, avant quelle date agir et quoi faire | Usager | Résumé, date limite et action dans sa langue ; courrier effacé, ou ajouté au dossier |

- UC31, option B de la décision du 2026-12-22 (annexe B.4) : une tâche à part, distincte du contrôle
  d'un document attendu (UC20).
- UC31, à trancher par Ismail : gratuit, ou compris dans le pack.
- UC31 envoie l'image d'un courrier personnel à un tiers : il attend une ligne au registre des
  traitements, une durée de conservation et un contrat avec le fournisseur d'OCR.
- UC31 est réservé à l'usager dans cette proposition : un courrier officiel contient des données
  personnelles, et le compte permet de les effacer.
