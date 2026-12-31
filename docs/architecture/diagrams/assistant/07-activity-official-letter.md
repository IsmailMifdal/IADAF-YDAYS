# Diagrammes d'activité et d'états — comprendre un courrier officiel

> **Feature** : GitHub #279 (« Comprendre un courrier officiel »)
> **Spécifications** : `01-use-case.md` (UC31)
> **ADR liés** : aucun
> **Réalise** : UC31 · **Voir aussi** : `../procedures/01-use-case.md` (UC19, UC25)

## Contexte

**Proposition, à valider avant tout écran** (#279). L'usager photographie une lettre reçue de la
préfecture, de la CAF ou d'une autre administration. L'application lui dit dans sa langue de quoi
elle parle, avant quelle date agir et quoi faire. Rien n'est codé. Hors champ : le choix du modèle,
les consignes données à l'IA et leur évaluation (équipe IA, #62 et #100).

## Diagramme 1 — activité

```mermaid
---
title: act — UC31 Comprendre un courrier officiel (proposition)
---
flowchart TD
  classDef debut fill:#1A2433,stroke:#1A2433
  subgraph U ["Usager"]
    Start((" ")):::debut
    Take["Photographier la lettre, ou choisir un fichier"]
    Verify["Comparer la date affichée avec la lettre"]
    Same{"Date juste ?"}
    Fix["Corriger la date"]
    Again{"Refaire la photo ?"}
    Keep{"Ajouter au dossier ?"}
  end
  subgraph I ["IADAF"]
    Inform["Dire qui lit la lettre et quand elle est effacée"]
    Quality{"Image lisible ?"}
    Read["Lire le texte, puis l'expliquer"]
    Text{"Texte lu ?"}
    Result{"Lecture sûre ?"}
    Unread["État « Illisible » : dire comment refaire la photo"]
    Ok["État « Compris » : résumé, date limite avec la phrase d'origine, quoi faire"]
    Doubt["État « Incertain » : montrer ce qui est lu, ce qui est douteux, et une aide gratuite"]
    Save["Garder la lettre chiffrée dans le dossier, proposer un rappel"]
    Erase["Effacer la lettre et son explication"]
    End(("◉"))
  end
  Start --> Inform --> Take --> Quality
  Quality -->|"non"| Unread --> Again
  Again -->|"oui"| Take
  Again -->|"non, abandonner"| Erase
  Quality -->|"oui"| Read --> Text
  Text -->|"non"| Unread
  Text -->|"oui"| Result
  Result -->|"oui"| Ok --> Verify
  Result -->|"non"| Doubt --> Verify
  Verify --> Same
  Same -->|"non"| Fix --> Keep
  Same -->|"oui, ou pas de date"| Keep
  Keep -->|"oui"| Save --> End
  Keep -->|"non"| Erase --> End
```

## Diagramme 2 — états de la lettre

```mermaid
---
title: stm — lettre lue par l'IA (proposition)
---
stateDiagram-v2
  direction LR
  [*] --> EnCours : lettre envoyée
  EnCours --> Compris : lecture sûre
  EnCours --> Incertain : date ou sens douteux
  EnCours --> Illisible : photo illisible, ou pas de texte lu
  Illisible --> EnCours : nouvelle photo
  Compris --> AuDossier : ajouter
  Incertain --> AuDossier : ajouter
  Compris --> [*] : fermer / effacer
  Incertain --> [*] : fermer / effacer
  Illisible --> [*] : abandonner / effacer
  AuDossier --> [*] : supprimer, ou fin de conservation

  EnCours : En cours
  Compris : Compris
  Incertain : Incertain
  Illisible : Illisible
  AuDossier : Dans le dossier
```

## Notes

- **Une mauvaise date est le plus grand risque.** L'application montre toujours la phrase de la
  lettre d'où vient la date, et demande à la personne de comparer. Sans date trouvée, elle le dit ;
  elle n'en invente pas.
- **À trancher par Ismail** : gratuit, ou compris dans le pack.
- **Données personnelles, à faire avant le code** : une ligne au registre des traitements, la durée
  de conservation d'une lettre ajoutée (celle des documents est de 180 jours aujourd'hui),
  l'effacement immédiat d'une lettre non ajoutée, le contrat avec le fournisseur d'OCR.
- L'explication n'est pas un conseil juridique : l'application propose une aide humaine gratuite,
  surtout pour un refus.
- L'abandon en cours de route vaut « ne pas ajouter » : la lettre est effacée.
