# Étude design — étape 3 : architecture de l'information

Cas d'utilisation, inventaire des contenus, plan des écrans, modèle de navigation, parcours principaux et priorité du contenu par écran du front IADAF (ISM-171, epic PIL-26).

Entrées : [02-definition.md](02-definition.md) (principe directeur, US-1 à US-13, cas provisoires), [01-discovery.md](01-discovery.md), [00-as-built-v2.md](00-as-built-v2.md), cas de compte d'ISM-107 (PR #196, `docs/architecture/diagrams/authentication/01a-use-case-account.md`). Étape suivante : wireframes (`04-wireframes.md`, PR suivante).

## 1. Décisions de l'étape

| Sujet | Décision | Statut | Matrice |
|---|---|---|---|
| Q3 Registre | Vouvoiement partout | **provisoire**, proposé à Ismail | annexe A.1 |
| Q4 Audio | Bouton « Écouter » par page, synthèse vocale du navigateur | **provisoire**, proposé à Ismail ; qualité de la voix arabe et envoi éventuel du texte à des voix en ligne à vérifier | annexe A.2 |
| Q8 Cas d'utilisation | Diagramme du § 2 | validé par Benoît le 2026-12-18 ; approbation d'Ismail en revue | — |
| Navigation | Tableau de bord « Mon dossier » + 4 onglets | validé par Benoît le 2026-12-18 | annexe A.3 |
| Questionnaire | Possible sans compte ; le compte sert à enregistrer le dossier | validé par Benoît le 2026-12-18 | annexe A.4 |
| Q2, Q6, Q9 | Envoyées à Kylian et Ismail | ouvertes (§ 9) | — |

## 2. Cas d'utilisation

P6 « Changer de langue » n'est pas un but d'acteur : c'est une exigence transverse (§ 5). L'acheteur de US-9 est un visiteur qui exécute P7. Les cas UC4 à UC11 viennent d'ISM-107 ; sans eux, les écrans de mot de passe et de compte n'auraient pas de cas.

```mermaid
flowchart LR
  V["Visiteur"]
  U["Usager"]
  AC["Accompagnant"]
  AD["Administrateur"]
  U -->|généralisation| V
  subgraph IADAF
    P1(["P1 Comprendre une démarche"])
    P7(["P7 Acheter un pack"])
    UC1(["UC1–UC3 Créer un compte, se connecter"])
    UC4(["UC4 Réinitialiser un mot de passe oublié"])
    UC8(["UC8 Utiliser l'assistant sans compte"])
    P2(["P2 Obtenir sa liste de documents"])
    P3(["P3 Suivre son dossier"])
    P4(["P4 Déposer et pré-vérifier un document"])
    P5(["P5 Interroger l'assistant"])
    P9(["P9 Exporter ses données"])
    UC7(["UC7 Effacer son compte"])
    UC11(["UC5, UC6, UC10, UC11 Gérer son compte"])
    P13(["P13 Régler ses rappels"])
    P10(["P10 Suivre plusieurs bénéficiaires"])
    P11(["P11 Consulter statistiques et qualité IA"])
    P12(["P12 Gérer les contenus des démarches"])
  end
  V --- P1 & P7 & UC1 & UC4 & UC8
  U --- P2 & P3 & P4 & P5 & P9 & UC7 & UC11 & P13
  AC --- P10 & UC1
  AD --- P11 & P12 & UC1
  P4 -.->|«extend» étape en attente de pièce| P3
```

P2 est aussi ouvert au visiteur (annexe A.4) : il ne devient usager qu'en enregistrant son dossier.

## 3. Inventaire des contenus

Fréquence : H haute, M moyenne, B basse. Criticité : C critique (bloque la démarche), I importante, S secondaire.

| UC | Information nécessaire | Action | Fréq. | Crit. |
|---|---|---|---|---|
| P1 | Étapes numérotées de la démarche, pour qui, durée, pièces en résumé | Lire, écouter, commencer | H | I |
| P2 | Questions conditionnelles, puis liste exacte des pièces | Répondre, enregistrer | M | C |
| P3 | Étape en cours, étape suivante, pièces manquantes, échéance | Ouvrir l'étape suivante | H | C |
| P4 | Pièce attendue, formats acceptés, verdict de pré-vérification et sa raison | Déposer, remplacer, contester | M | C |
| P5 | Réponse dans sa langue, source (règle citée) | Poser une question | H | I |
| P7 | Contenu et prix des packs, résultat du paiement | Choisir, payer | B | I |
| UC1–UC3 | E-mail, mot de passe ou Google | Créer, se connecter | M | C |
| UC4 | E-mail, puis nouveau mot de passe | Demander, réinitialiser | B | I |
| UC8 | Réponse sans compte, limite de questions | Poser une question | M | S |
| UC5, UC6, UC10, UC11 | Profil, langue, sécurité, sessions | Modifier, se déconnecter | B | S |
| P9, UC7 | Données détenues, conséquences de l'effacement | Exporter, effacer | B | I |
| P13 | Échéances, délai de rappel | Choisir le délai | B | I |
| P10 | Bénéficiaires, étape et blocage de chacun | Ouvrir un dossier | M | I |
| P11 | Dossiers complétés, taux de contrôles contestés (M5, M6) | Lire, filtrer par période | B | S |
| P12 | Démarche, ses étapes et ses pièces dans les 4 langues, langues incomplètes | Modifier, publier | B | I |

## 4. Plan des écrans

Identifiants stables `SCR-<nn>` : 0x public, 1x authentification, 2x usager, 3x accompagnant, 4x administrateur, 9x transverse.

| ID | Écran | UC servis | Route v2 |
|---|---|---|---|
| SCR-01 | Accueil | P1, P7, UC8 | `/` |
| SCR-02 | Démarches (liste, recherche) | P1 | `/procedures` |
| SCR-03 | Fiche démarche (étapes numérotées) | P1, P2 | nouveau |
| SCR-04 | Packs | P7 | `/nosPacks` |
| SCR-05 | Paiement et résultat (connecté) | P7 | `/payment/[slug]` |
| SCR-06 | Questionnaire de la démarche | P2 | nouveau |
| SCR-07 | Pages légales (3) | obligation légale, hors UC | `/mentions-legales`, `/confidentialite`, `/cgv` |
| SCR-08 | Désinscription des e-mails de l'assistant | UC8 (retrait de l'e-mail donné ; rattachement à confirmer dans ISM-107) | `/desinscription` |
| SCR-11 | Connexion | UC2, UC3 | `/login` |
| SCR-12 | Inscription | UC1, UC3 | `/register` |
| SCR-13 | Mot de passe oublié | UC4 | `/mot-de-passe-oublie` |
| SCR-14 | Nouveau mot de passe | UC4 | `/reinitialiser-mot-de-passe` |
| SCR-21 | Mon dossier (tableau de bord) | P3, P13 | fusion de `/dashboard` et `/myFolders` |
| SCR-22 | Dossier d'une démarche (étapes et pièces) | P2, P3, P4 | `/packs/[slug]` |
| SCR-23 | Déposer une pièce (feuille sur SCR-22) | P4 | partie de `/packs/[slug]` |
| SCR-24 | Mes documents | P4, P9 | `/documents` |
| SCR-25 | Assistant | P5 | `/chatIa` |
| SCR-26 | Compte (profil, langue, rappels, sécurité, achats, données) | UC5–UC7, UC10, UC11, P9, P13 | `/settings` (`/profil` supprimé) |
| SCR-31 | Mes bénéficiaires | P10 | nouveau |
| SCR-32 | Dossier d'un bénéficiaire (lecture) | P10 | nouveau |
| SCR-41 | Statistiques et qualité de l'IA | P11 | nouveau |
| SCR-42 | Contenus des démarches | P12 | nouveau |
| SCR-43 | Modifier une démarche (4 langues) | P12 | nouveau |
| SCR-91 | Erreur et page introuvable | tous (se rattraper) | absent en v2 (constat 13) |
| SCR-92 | Hors ligne | tous | `public/offline.html` |

Contrôles : chaque UC du § 2 atteint son but par au moins un écran ; chaque écran sert un UC, sauf SCR-07 (obligation légale), conservé à ce titre. SCR-31, SCR-32 et SCR-4x dépendent de Q2.

```mermaid
flowchart LR
  subgraph Public
    S01[SCR-01 Accueil] --> S02[SCR-02 Démarches] --> S03[SCR-03 Fiche démarche] --> S06[SCR-06 Questionnaire]
    S01 --> S04[SCR-04 Packs] --> S05[SCR-05 Paiement]
  end
  subgraph Auth
    S11[SCR-11 Connexion] <--> S12[SCR-12 Inscription]
    S11 --> S13[SCR-13 Mot de passe oublié] --> S14[SCR-14 Nouveau mot de passe] --> S11
  end
  S06 -->|Enregistrer mon dossier| S12
  S04 -.->|Choisir, non connecté| S11
  S11 --> S21
  subgraph Usager
    S21[SCR-21 Mon dossier] --> S22[SCR-22 Dossier d'une démarche] --> S23[SCR-23 Déposer une pièce]
    S21 --> S24[SCR-24 Mes documents]
    S21 --> S25[SCR-25 Assistant]
    S21 --> S26[SCR-26 Compte]
  end
  subgraph Accompagnant
    S31[SCR-31 Mes bénéficiaires] --> S32[SCR-32 Dossier d'un bénéficiaire]
  end
  subgraph Administrateur
    S41[SCR-41 Statistiques] --- S42[SCR-42 Contenus] --> S43[SCR-43 Modifier une démarche]
  end
  S11 --> S31
  S11 --> S41
```

## 5. Modèle de navigation

- **Espace usager : tableau de bord et onglets.** SCR-21 est la page d'arrivée après connexion. Sa première carte est « Étape suivante » et mène à l'écran qui l'exécute en un tap (principe directeur).
- **4 onglets** : Mon dossier (SCR-21), Documents (SCR-24), Assistant (SCR-25), Compte (SCR-26). En bas de l'écran à 390 px, en barre latérale à partir de 768 px.
- **Public : en-tête simple** avec Démarches, Packs, Se connecter.
- **Accompagnant, administrateur** : même gabarit, avec leurs propres onglets (Bénéficiaires ; Statistiques, Contenus), selon le rôle du compte.
- **Exigences transverses, sur chaque écran** :
  - sélecteur de langue (P6) dans l'en-tête, avec le nom de chaque langue écrit dans cette langue ;
  - en arabe, toute la mise en page passe de droite à gauche, onglets et flèches compris ;
  - bouton « Écouter » en tête des contenus (SCR-03, SCR-22, réponses de SCR-25), provisoire (Q4) ;
  - vouvoiement, provisoire (Q3).

## 6. Parcours principaux

### 6.1 P3 Suivre son dossier — tâche la plus fréquente

```mermaid
flowchart TD
  A([Ouvrir IADAF, connecté]) --> B[SCR-21 Mon dossier : étape en cours, étape suivante]
  B --> C{Action attendue ?}
  C -->|pièce manquante| D[SCR-22, puis SCR-23 Déposer une pièce]
  C -->|attente de l'administration| E([Rien à faire : date estimée affichée])
  D --> F[Verdict de pré-vérification]
  F -->|recevable| B
  F -->|à corriger : raison dans sa langue| D
```

Profondeur : l'étape suivante est visible **sans tap** à l'arrivée ; le dépôt d'une pièce manquante prend **2 taps** (carte « Étape suivante », puis « Déposer »).

### 6.2 P2 Obtenir sa liste de documents

```mermaid
flowchart TD
  A([Accueil SCR-01]) --> B[SCR-02 Démarches : recherche ou liste]
  B --> C[SCR-03 Fiche : étapes numérotées]
  C -->|Commencer| D[SCR-06 Questionnaire : une question par écran]
  D --> E[Liste exacte des pièces]
  E -->|Enregistrer mon dossier| F{Connecté ?}
  F -->|non| G[SCR-12 Inscription ou SCR-11 Connexion]
  F -->|oui| H[SCR-22 Dossier créé]
  G --> H
```

Profondeur : 3 taps jusqu'à la première question (Démarches, fiche, Commencer), puis un tap par réponse. Cible M2 : liste en 3 minutes au plus.

### 6.3 P4 Déposer et pré-vérifier un document

```mermaid
flowchart TD
  A[SCR-22 Dossier : pièce attendue] --> B[SCR-23 Déposer : formats et taille acceptés]
  B --> C{Fichier valide ?}
  C -->|type ou taille refusé| B
  C -->|oui| D[Envoi en cours]
  D --> E{Pré-vérification}
  E -->|conforme| F([Pièce recevable, étape mise à jour])
  E -->|alerte : raison et conseil| G{Usager}
  G -->|remplacer| B
  G -->|contester| H([Contrôle contesté, compté dans M6])
  D -->|service en erreur| I[Message et réessayer]
```

### 6.4 P5 Interroger l'assistant

Onglet Assistant (1 tap depuis tout écran connecté), ou widget de l'accueil sans compte (UC8, limite de questions affichée). Chaque réponse cite la règle utilisée (« les règles décident, l'IA explique ») ; si l'IA est indisponible, la réponse statique de repli est signalée comme telle.

## 7. Priorité du contenu par écran

1 = vu en premier, 2 = ensuite, 3 = accessible. Une action principale par écran (en gras). Brief des wireframes.

| Écran | 1 | 2 | 3 |
|---|---|---|---|
| SCR-01 Accueil | Promesse en une phrase, **Trouver ma démarche** | Démarches fréquentes, assistant | Packs, langues |
| SCR-02 Démarches | Recherche | Démarches par événement de vie | Aucun résultat : suggestion, assistant |
| SCR-03 Fiche | Pour qui, étapes numérotées, **Commencer** | Pièces en résumé, durée, Écouter | Et après ?, poser une question |
| SCR-06 Questionnaire | Question en cours, réponses | Progression (« 2 sur 5 »), Retour | Pourquoi on vous le demande |
| SCR-21 Mon dossier | **Étape suivante** | Dossiers et avancement, échéance la plus proche | Assistant, rappels |
| SCR-22 Dossier | Étapes et état de chaque pièce, **Déposer** sur la pièce manquante | Échéance, Écouter | Historique, contester |
| SCR-23 Déposer | Pièce attendue, zone de dépôt, **Envoyer** | Formats et taille acceptés | Ce que vérifie l'IA |
| SCR-24 Mes documents | Pièces et verdicts | **Déposer** | Exporter (P9) |
| SCR-25 Assistant | Fil de réponses, champ de question, **Envoyer** | Règle citée, Écouter | Questions suggérées |
| SCR-26 Compte | Langue, rappels | Profil, sécurité, achats | **Exporter mes données**, effacer mon compte |
| SCR-04 Packs | Packs et prix, **Choisir** | Contenu de chaque pack | Questions fréquentes |
| SCR-05 Paiement | Récapitulatif, consentement, **Payer** | Résultat : réussi ou échec et quoi faire | Annuler |
| SCR-11, SCR-12 | Champs, **Se connecter** / **Créer mon compte** | Google | Mot de passe oublié, autre écran |
| SCR-31 Bénéficiaires | Bénéficiaires bloqués en premier | Étape de chacun | Recherche |
| SCR-41 Statistiques | M5 dossiers complétés, M6 contrôles contestés | Période | Détail par démarche |
| SCR-43 Modifier | Langue en cours, étapes, pièces, **Publier** | Langues incomplètes signalées | Aperçu |

## 8. États à dessiner (étape 4)

Chemins d'erreur, de vide et d'attente du plan, repris de l'as-built v2 et complétés :

- **Vide** : SCR-21 sans dossier (mène à SCR-02), SCR-24 sans document, SCR-31 sans bénéficiaire, SCR-02 sans résultat.
- **Chargement** : SCR-21, SCR-22, SCR-25.
- **Erreur** : service indisponible sur SCR-21, SCR-22, SCR-24, SCR-25 ; paiement échoué (SCR-05) ; lien expiré (SCR-14) ; identifiants erronés (SCR-11) ; SCR-91 page introuvable.
- **Pré-vérification** : conforme, avec alerte, contestée (SCR-23).
- **Contenu le plus long** : libellés en espagnol et en arabe, démarche à 7 étapes.

## 9. Questions ouvertes

| ID | Question | Porteur | Effet ici |
|---|---|---|---|
| Q2 | Écrans de l'accompagnant et de l'administrateur au-delà de US-10, US-12, US-13 | Ismail | SCR-31, SCR-32, SCR-4x sont un minimum |
| Q3 | Registre (proposé : vous) | Ismail | textes des wireframes |
| Q4 | Audio (proposé : bouton « Écouter », navigateur) | Ismail | emplacement réservé |
| Q6 | Porteur des constats Front 9, 15, 22 | Kylian, Ismail | aucun |
| Q9 | Consentement du bénéficiaire avant que l'accompagnant voie son dossier (RGPD) | Ismail | SCR-32 |

## Annexe A. Décisions MCDA (2026-12-18)

Notes 0–5 × poids, total /500.

### A.1 Q3 Registre

A vouvoiement (proposé), B tutoiement, C formulation neutre.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Confiance dans un service administratif | 25 | 5 | 2 | 4 |
| Cohérence avec le benchmark | 20 | 4 | 2 | 4 |
| Lisible par un public qui apprend le français | 20 | 4 | 4 | 3 |
| Traduction en es (usted) et en ar | 15 | 4 | 3 | 3 |
| Effort de correction du constat 17 | 10 | 5 | 4 | 3 |
| Ton chaleureux | 10 | 3 | 5 | 2 |
| **Total** | 100 | **425** | 305 | 335 |

Sensibilité : poids « ton » 10 → 30 (autres × 70/90) : A 397, B 348. Le registre de service-public n'est pas relevé dans 01-discovery ; l'ANEF parle à la première personne.

### A.2 Q4 Audio

A hors périmètre, B bouton « Écouter » avec la synthèse vocale du navigateur (proposé), C enregistrements par section.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Utile à un public qui lit difficilement | 25 | 1 | 4 | 5 |
| Faisable d'ici juin | 20 | 5 | 4 | 1 |
| Qualité dans les 4 langues, arabe compris | 20 | 2 | 3 | 5 |
| Coût et maintenance | 15 | 5 | 4 | 1 |
| Accessibilité | 10 | 1 | 4 | 5 |
| RGPD | 10 | 5 | 4 | 5 |
| **Total** | 100 | 300 | **380** | 360 |

Sensibilité : C passe devant dès que le poids « qualité » dépasse 27 environ ; poids « faisable » 20 → 40 : B 385, C 295. Qualité de la voix arabe : estimation, à tester sur deux navigateurs.

### A.3 Navigation

A tableau de bord + 4 onglets (retenu), B barre latérale v2 (8 entrées), C parcours guidé par démarche.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Principe directeur : étape suivante visible | 30 | 5 | 2 | 4 |
| Profondeur de la tâche fréquente | 20 | 5 | 3 | 4 |
| Conventions mobiles à 390 px | 15 | 5 | 2 | 4 |
| Coût de reprise depuis la v2 | 15 | 3 | 5 | 2 |
| Simplicité dans les 4 langues et en RTL | 10 | 4 | 3 | 4 |
| Accueille accompagnant et administrateur | 10 | 4 | 3 | 1 |
| **Total** | 100 | **450** | 285 | 340 |

Sensibilité : poids « coût de reprise » 15 → 35 (autres × 65/85) : A 415, B 336, C 307. Bascule A/C si la note de A sur le principe directeur descend sous 1,4.

### A.4 Questionnaire sans compte

A questionnaire ouvert sans compte, compte demandé pour enregistrer (proposé) ; B compte exigé avant le questionnaire.

| Critère | Poids | A | B |
|---|---|---|---|
| Temps jusqu'à la liste (M2) | 30 | 5 | 2 |
| Fidèle à US-1 (comprendre avant de créer un compte) | 20 | 5 | 2 |
| RGPD (réponses gardées dans le navigateur jusqu'à l'enregistrement) | 20 | 4 | 3 |
| Simplicité technique | 15 | 3 | 5 |
| Création de comptes | 15 | 3 | 5 |
| **Total** | 100 | **420** | 310 |

Sensibilité : poids « simplicité technique » 15 → 35 (autres × 65/85) : A 392, B 355.
