# Diagramme d'états — document d'un dossier

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC20, UC27, UC29)
> **ADR liés** : aucun
> **Réalise** : UC20, UC27 (cycle de vie) · **Voir aussi** : `02-sequence-document-check.md`,
> `05-state-folder.md`

## Contexte

Le cycle de vie d'un document attendu, tel que l'application mobile version 22 l'affiche.
**Cible** : sur `DEV`, un document est là ou n'est pas là ; aucun état n'est gardé en base. Les noms
sont les mots affichés à l'écran.

## Diagramme

```mermaid
---
title: stm — document d'un dossier, application version 22 (cible)
---
stateDiagram-v2
  direction LR
  [*] --> IlManque : liste enregistrée
  IlManque --> EnAttente : demandé à une autre personne
  EnAttente --> IlManque : demande annulée
  IlManque --> Controle : fichier ou photo envoyé
  EnAttente --> Controle : papier reçu et envoyé
  Controle --> Ajoute : contrôle bon, impossible ou fermé
  Controle --> AChanger : défaut trouvé
  Controle --> PasAjoute : envoi interrompu
  PasAjoute --> Controle : réessayer
  AChanger --> Controle : nouveau document
  AChanger --> AVerifier : garder quand même
  AVerifier --> Controle : nouveau document
  Ajoute --> Controle : remplacer
  Ajoute --> IlManque : supprimer, ou 180 jours passés
  AChanger --> IlManque : supprimer
  AVerifier --> IlManque : supprimer, ou 180 jours passés
  PasAjoute --> IlManque : abandonner

  IlManque : Il manque
  EnAttente : En attente
  Controle : Ajout et contrôle
  Ajoute : Ajouté
  AChanger : À changer
  AVerifier : À vérifier
  PasAjoute : Pas ajouté
```

## Notes

- « Ajout et contrôle » est un état de passage : l'écran montre une barre de progression.
- « À changer » : le contrôle a trouvé un défaut (facture trop ancienne, photo trop sombre).
  « À vérifier » : la personne a gardé le document malgré le doute.
- Un document que le contrôle n'a pas pu lire est gardé et affiché « Ajouté », avec une phrase qui
  dit qu'il n'a pas été contrôlé.
- Pas d'état final dessiné : le document attendu disparaît avec le dossier, quand le compte est
  effacé (`05-state-folder.md`).
- États propres à certains documents, non dessinés : « Peut-être » (la réponse de la personne est
  « je ne sais pas »), « Pas demandé » (document sans objet pour son cas) et « À continuer »
  (preuve d'adresse chez une autre personne, 3 papiers à réunir).
- Une fois la demande faite, un document ajouté après passe par « À envoyer », puis « Envoyé »,
  quand la personne dit l'avoir envoyé (`07-activity-application.md`).
- Pour coder cet affichage, il faut garder le dernier résultat du contrôle par document. La branche
  `feat/ml-qlora-strata`, non fusionnée, ajoute une table pour cela.
