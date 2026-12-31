# Étude design — étape 3 : architecture de l'information

Cas d'utilisation, inventaire des contenus, plan des écrans, modèle de navigation, parcours principaux et priorité du contenu par écran du front IADAF (ISM-171, epic PIL-26).

Entrées : [02-definition.md](02-definition.md) (principe directeur, US-1 à US-13, cas provisoires), [01-discovery.md](01-discovery.md), [00-as-built-v2.md](00-as-built-v2.md) (PR #262, #267, #269, à fusionner avant la #270), cas d'ISM-107 (PR #196, fermée sans fusion le 2026-12-09, reprise vers `DEV` à confirmer avec Ismail : `docs/architecture/diagrams/authentication/01a-use-case-account.md`, `01b-use-case-billing-and-consent.md`, spécification `docs/architecture/specs/authentication-use-cases.md`). Étape suivante : [04-wireframes.md](04-wireframes.md).

## 1. Décisions de l'étape

| Sujet | Décision | Statut | Matrice |
|---|---|---|---|
| Q3 Registre | Vouvoiement partout | **provisoire** : accord de principe d'Ismail le 2026-12-21, à confirmer après le questionnaire | annexe A.1 |
| Q4 Audio | Bouton « Écouter » par page, synthèse vocale du navigateur | **provisoire** : accord de principe d'Ismail le 2026-12-21, à confirmer après le questionnaire ; qualité de la voix arabe et envoi éventuel du texte à des voix en ligne à vérifier | annexe A.2 |
| Q8 Cas d'utilisation | Diagramme du § 2, aligné sur ISM-107 | validé par Benoît le 2026-12-18 ; document approuvé par Ismail en revue de la #270 le 2026-12-21 | — |
| Navigation | Tableau de bord « Mon dossier » + 4 onglets | validé par Benoît le 2026-12-18, par Ismail le 2026-12-21 | annexe A.3 |
| Questionnaire | Possible sans compte ; le compte sert à enregistrer le dossier | validé par Benoît le 2026-12-18 | annexe A.4 |
| Réponses pendant la confirmation de l'e-mail | Gardées dans le navigateur, retrouvées à la connexion dans le même navigateur ; effacées à l'enregistrement, à la déconnexion ou après 7 jours | validé par Benoît le 2026-12-18 | annexe A.5 |
| Prix | Dossier gratuit (liste, suivi, dépôt) ; le pack ajoute la pré-vérification par IA et l'assistant sans limite | **provisoire** : à trancher avec le marketing (ISM-90) | annexe A.6 |
| Q2, Q6, Q9 | Envoyées à Kylian et Ismail | ouvertes (§ 9) | — |

## 2. Cas d'utilisation

- Visiteur et Usager sont deux rôles d'une même personne, avant et après la connexion, sans généralisation (règle d'ISM-107). Usager = « Utilisateur » d'ISM-107.
- Les cas d'ISM-107 gardent leur numéro : UC12 remplace P7 (acheter un pack), UC16 remplace P9 (exporter ses données). UC9 (restauration, exploitant) ne concerne pas le front.
- P6 « Changer de langue » n'est pas un but d'acteur : c'est une exigence transverse (§ 5).
- Accompagnant et Administrateur se connectent avec un compte dont le rôle est attribué, jamais choisi à l'inscription.
- P2 est ouvert au visiteur (annexe A.4) : 02-definition écrivait US-2 pour l'usager ; seul l'enregistrement du dossier demande un compte.

```mermaid
flowchart LR
  V["Visiteur"]
  U["Usager"]
  AC["Accompagnant"]
  AD["Administrateur"]
  G["«actor» Google"]
  S["«actor» Stripe"]
  subgraph IADAF
    P1(["P1 Comprendre une démarche"])
    P2(["P2 Obtenir sa liste de documents"])
    ACC_NEW(["UC1 Créer un compte"])
    ACC_IN(["UC2, UC3 Se connecter"])
    UC4(["UC4 Réinitialiser un mot de passe oublié"])
    UC8(["UC8 Utiliser l'assistant sans compte"])
    UC14(["UC14 Laisser son e-mail pour être tenu informé"])
    UC15(["UC15 Se désinscrire des e-mails de prospection"])
    P3(["P3 Suivre son dossier"])
    P4(["P4 Déposer et pré-vérifier un document"])
    P5(["P5 Interroger l'assistant"])
    UC12(["UC12 Acheter un pack"])
    UC13(["UC13 Consulter ses achats"])
    UC16(["UC16 Exporter ses données"])
    UC7(["UC7 Effacer son compte"])
    ACC_MGT(["UC5, UC6, UC10, UC11 Gérer son compte"])
    P13(["P13 Régler ses rappels d'échéance"])
    P10(["P10 Suivre plusieurs bénéficiaires"])
    P11(["P11 Consulter statistiques et qualité de l'IA"])
    P12(["P12 Gérer les contenus des démarches"])
  end
  V --- P1 & P2 & ACC_NEW & ACC_IN & UC4 & UC8 & UC14 & UC15
  U --- P2 & P3 & P4 & P5 & UC12 & UC13 & UC16 & UC7 & ACC_MGT & P13
  AC --- P10 & ACC_MGT
  AD --- P11 & P12 & ACC_MGT
  ACC_IN --- AC & AD
  ACC_IN --- G
  UC12 --- S
  P4 -.->|«extend» condition : pièce attendue, point : Étape| P3
```

## 3. Inventaire des contenus

Fréquence : H haute, M moyenne, B basse. Criticité : C critique (bloque la démarche), I importante, S secondaire.

| UC | Information nécessaire | Action | Fréq. | Crit. |
|---|---|---|---|---|
| P1 | Étapes numérotées de la démarche, pour qui, durée, pièces en résumé | Lire, écouter, commencer | H | I |
| P2 | Questions conditionnelles, puis liste exacte des pièces | Répondre, enregistrer | M | C |
| P3 | Étape en cours, étape suivante, pièces manquantes, échéance ou date estimée de réponse | Ouvrir l'étape suivante | H | C |
| P4 | Pièce attendue, formats acceptés, verdict de pré-vérification et sa raison (avec pack) | Déposer, remplacer, contester | M | C |
| P5 | Réponse dans sa langue, règle citée | Poser une question | H | I |
| UC1 | E-mail, mot de passe, puis lien de confirmation | Créer, confirmer | M | C |
| UC2, UC3 | E-mail et mot de passe, ou Google ; compte non confirmé | Se connecter, renvoyer le lien | H | C |
| UC4 | E-mail, puis nouveau mot de passe | Demander, réinitialiser | B | I |
| UC8 | Réponse sans compte, limite de questions | Poser une question | M | S |
| UC14, UC15 | Ce que l'on recevra, comment se retirer | Laisser son e-mail, se désinscrire | B | S |
| UC12, UC13 | Contenu et prix des packs, résultat du paiement, achats passés | Choisir, payer, consulter | B | I |
| UC5, UC6, UC10, UC11 | Profil, langue, mot de passe, sessions | Modifier, se déconnecter | B | S |
| UC16, UC7 | Données détenues, conséquences de l'effacement | Exporter, effacer | B | I |
| P13 | Échéances, délai de rappel | Choisir le délai | B | I |
| P10 | Bénéficiaires, étape et blocage de chacun | Ouvrir un dossier | M | I |
| P11 | Dossiers complétés, taux de contrôles contestés (M5, M6) | Lire, filtrer par période | B | S |
| P12 | Démarche, ses étapes et ses pièces dans les 4 langues, langues incomplètes | Modifier, publier | B | I |

## 4. Plan des écrans

Identifiants stables `SCR-<nn>` : 0x public, 1x authentification, 2x usager, 3x accompagnant, 4x administrateur, 9x transverse.

Mots de l'interface et glossaire (`docs/architecture/glossary.md`) : « démarche » à l'écran = *Pack* du glossaire (le guide d'une démarche) ; « dossier » = *Procedure* (l'instance d'un usager) ; « pack » à l'écran = l'offre payante (UC12). Le glossaire est à compléter en conséquence à l'étape 10 (handoff).

**Mots affichés** : depuis le 2026-12-31, les planches du site disent « document », « Ajouter », « Il manque », « À changer », « contrôle automatique » ([04 § 1.1](04-wireframes.md#11-mots-de-linterface)). Ce document garde les mots d'origine (« pièce », « déposer », « pré-vérification »).

| ID | Écran | UC servis | Route v2 |
|---|---|---|---|
| SCR-01 | Accueil (avec le widget de l'assistant) | P1, UC8, UC14 | `/` |
| SCR-02 | Démarches (liste, recherche) | P1 | `/procedures` |
| SCR-03 | Fiche démarche (étapes numérotées) | P1, P2 | nouveau |
| SCR-04 | Packs | UC12 | `/nosPacks` |
| SCR-05 | Paiement et résultat (connecté) | UC12 | `/payment/[slug]` |
| SCR-06 | Questionnaire de la démarche | P2 | nouveau |
| SCR-07 | Pages légales (3) | obligation légale, hors UC | `/mentions-legales`, `/confidentialite`, `/cgv` |
| SCR-08 | Désinscription des e-mails | UC15 | `/desinscription` |
| SCR-11 | Connexion | UC2, UC3 | `/login` |
| SCR-12 | Inscription, puis « Vérifiez votre boîte » | UC1, UC3 | `/register` |
| SCR-13 | Mot de passe oublié | UC4 | `/mot-de-passe-oublie` |
| SCR-14 | Nouveau mot de passe | UC4 | `/reinitialiser-mot-de-passe` |
| SCR-15 | Confirmer mon adresse (arrivée du lien) | UC1 | nouveau (ISM-164) |
| SCR-21 | Mon dossier (tableau de bord) | P3, P13 | fusion de `/dashboard` et `/myFolders` |
| SCR-22 | Dossier d'une démarche (étapes et pièces) | P2, P3, P4 | `/packs/[slug]` (plus réservé aux acheteurs, A.6) |
| SCR-23 | Déposer une pièce (feuille sur SCR-22) | P4 | partie de `/packs/[slug]` |
| SCR-24 | Mes documents | P4 | `/documents` |
| SCR-25 | Assistant | P5 | `/chatIa` |
| SCR-26 | Compte (langue, rappels, profil, sécurité, achats, données) | UC5–UC7, UC10, UC11, UC13, UC16, P13 | `/settings` (`/profil` supprimé) |
| SCR-31 | Mes bénéficiaires | P10 | nouveau |
| SCR-32 | Dossier d'un bénéficiaire (lecture) | P10 | nouveau |
| SCR-41 | Statistiques et qualité de l'IA | P11 | nouveau |
| SCR-42 | Contenus des démarches | P12 | nouveau |
| SCR-43 | Modifier une démarche (4 langues) | P12 | nouveau |
| SCR-91 | Erreur et page introuvable | tous (se rattraper) | absent en v2 (constat 13) |
| SCR-92 | Hors ligne | tous | `public/offline.html` |

Contrôles :

- Chaque UC du § 2 atteint son but par au moins un écran nommé ; chaque écran sert un UC, sauf SCR-07 (obligation légale), conservé à ce titre.
- SCR-31, SCR-32 et SCR-4x dépendent de Q2 ; SCR-32 dépend aussi de Q9.

Flèches pleines : navigation ; pointillées : erreur, vide ou redirection.

```mermaid
flowchart LR
  subgraph Public
    S01[SCR-01 Accueil] --> S02[SCR-02 Démarches] --> S03[SCR-03 Fiche démarche] --> S06[SCR-06 Questionnaire]
    S01 --> S04[SCR-04 Packs]
    S01 --> S07[SCR-07 Pages légales]
    S08[SCR-08 Désinscription]
  end
  subgraph Auth
    S12[SCR-12 Inscription] -->|lien par e-mail| S15[SCR-15 Confirmer mon adresse] --> S11[SCR-11 Connexion]
    S11 --> S12
    S11 --> S13[SCR-13 Mot de passe oublié] -->|lien par e-mail| S14[SCR-14 Nouveau mot de passe] --> S11
  end
  S06 -->|Enregistrer mon dossier| S12
  S04 -.->|Choisir, non connecté| S11
  S11 -->|usager| S21
  S11 -->|accompagnant| S31
  S11 -->|administrateur| S41
  subgraph Usager
    S21[SCR-21 Mon dossier] --> S22[SCR-22 Dossier d'une démarche] --> S23[SCR-23 Déposer une pièce]
    S21 -->|Étape suivante : dépôt| S23
    S21 --> S24[SCR-24 Mes documents]
    S21 --> S25[SCR-25 Assistant]
    S21 --> S26[SCR-26 Compte]
    S21 -.->|aucun dossier| S02
    S04 --> S05[SCR-05 Paiement] --> S22
  end
  subgraph Accompagnant
    S31[SCR-31 Mes bénéficiaires] --> S32[SCR-32 Dossier d'un bénéficiaire]
    S31 --> S26
  end
  subgraph Administrateur
    S41[SCR-41 Statistiques] --> S42[SCR-42 Contenus] --> S43[SCR-43 Modifier une démarche]
    S41 --> S26
  end
  S26 -->|Se déconnecter| S01
  S91[SCR-91 Erreur, introuvable]
  S92[SCR-92 Hors ligne]
  S22 -.->|service en erreur, lien mort| S91
  S91 -.->|Retour| S01
```

Le lien de SCR-08 n'arrive que par e-mail ; SCR-92 s'affiche à la place de tout écran sans réseau.

## 5. Modèle de navigation

- **Espace usager : tableau de bord et onglets.** SCR-21 est la page d'arrivée après connexion. Sa première carte, « Étape suivante », ouvre directement l'écran qui l'exécute : la feuille SCR-23 pour un dépôt, SCR-22 pour lire une étape (principe directeur).
- **4 onglets** : Mon dossier (SCR-21), Documents (SCR-24), Assistant (SCR-25), Compte (SCR-26). En bas de l'écran à 390 px, en barre latérale à partir de 768 px.
- **Public : en-tête simple** avec Démarches, Packs, Se connecter.
- **Accompagnant, administrateur** : même gabarit, avec leurs propres onglets (Bénéficiaires, Compte ; Statistiques, Contenus, Compte), selon le rôle attribué au compte.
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
  B -.->|suivi indisponible| X[Message et Réessayer] -.-> B
  B --> C{Action attendue ?}
  C -->|pièce manquante| D[SCR-23 Déposer une pièce]
  C -->|attente de l'administration| E([Rien à faire : échéance ou date estimée affichée])
  D --> P{Pack acheté ?}
  P -->|non| N([Pièce déposée, sans pré-vérification])
  P -->|oui| F{Verdict}
  F -->|semble conforme| B
  F -->|à corriger : raison dans sa langue| D
```

Profondeur : l'étape suivante est visible **sans tap** à l'arrivée. Déposer une pièce manquante prend **3 taps** : carte « Étape suivante », ouvrir le sélecteur, choisir le fichier. L'envoi part dès que le fichier est choisi.

### 6.2 P2 Obtenir sa liste de documents

```mermaid
flowchart TD
  A([SCR-01 Accueil]) --> B[SCR-02 Démarches : recherche ou liste]
  B --> C[SCR-03 Fiche : étapes numérotées]
  C -->|Commencer| D[SCR-06 Questionnaire : une question par écran]
  D --> E[Liste exacte des pièces, gardée dans le navigateur]
  E -->|Enregistrer mon dossier| F{Connecté ?}
  F -->|oui| H([SCR-22 Dossier créé])
  F -->|non, déjà un compte| K[SCR-11 Connexion] --> H
  F -->|non, pas de compte| G[SCR-12 Inscription : Vérifiez votre boîte]
  F -->|non, avec Google| H
  G --> L[SCR-15 Confirmer mon adresse, depuis l'e-mail] --> K
  K -.->|autre navigateur : réponses absentes, avertissement| D
```

Profondeur : 3 taps jusqu'à la première question (Démarches, fiche, Commencer), puis un tap par réponse. Cible M2 (provisoire) : liste en 3 minutes au plus. Les réponses restent dans le navigateur jusqu'à l'enregistrement (annexe A.5).

### 6.3 P4 Déposer et pré-vérifier un document

```mermaid
flowchart TD
  A[SCR-22 Dossier : pièce attendue] --> B[SCR-23 Déposer : formats et taille acceptés]
  B --> C{Fichier valide ?}
  C -->|type ou taille refusé| B
  C -->|oui| D[Envoi en cours]
  D -.->|service en erreur| I[Message et Réessayer] -.-> D
  D --> P{Pack acheté ?}
  P -->|non| N([Pièce déposée, sans pré-vérification ; offre du pack])
  P -->|oui| E{Pré-vérification}
  E -->|conforme| F([Pièce qui semble conforme, étape mise à jour])
  E -->|alerte : raison et conseil| G{Usager}
  G -->|remplacer| B
  G -->|contester| H([Contrôle contesté, compté dans M6])
```

### 6.4 P1 Comprendre une démarche

```mermaid
flowchart TD
  A([SCR-01 Accueil]) --> B[SCR-02 Démarches]
  B -.->|aucun résultat| Z[Suggestions et assistant] -.-> B
  B --> C[SCR-03 Fiche : pour qui, étapes, pièces, durée]
  C -->|Écouter| C
  C --> D{Suite}
  D -->|Commencer| E([P2, § 6.2])
  D -->|poser une question| F([P5 ou UC8, § 6.5])
  D -->|partir| G([Fin : rien n'est enregistré])
```

Profondeur : 2 taps jusqu'à la fiche.

### 6.5 P5 Interroger l'assistant

```mermaid
flowchart TD
  A{Connecté ?} -->|oui| B[SCR-25 Assistant, onglet : 1 tap]
  A -->|non| C[Widget de SCR-01, UC8]
  C --> L{Limite de questions atteinte ?}
  L -->|oui| M([Invitation à créer un compte ; UC14 en option])
  L -->|non| Q[Question]
  B --> L2{Pack acheté ?}
  L2 -->|oui| Q
  L2 -->|non| L
  Q --> R{IA disponible ?}
  R -->|oui| S([Réponse dans sa langue, règle citée, Écouter])
  R -->|non| T([Réponse statique de repli, signalée comme telle])
```

Assistant sans limite avec un pack (A.6, provisoire) ; sans pack, la même limite qu'UC8, connecté ou non. Chaque réponse cite la règle utilisée : « les règles décident, l'IA explique ».

## 7. Priorité du contenu par écran

1 = vu en premier, 2 = ensuite, 3 = accessible. Une action principale par écran, en gras, toujours au rang 1. Brief des wireframes.

| Écran | 1 | 2 | 3 |
|---|---|---|---|
| SCR-01 Accueil | Promesse en une phrase, **Trouver ma démarche** | Démarches fréquentes, assistant | Packs, langues, pages légales |
| SCR-02 Démarches | Recherche, **Ouvrir une démarche** | Démarches par événement de vie | Aucun résultat : suggestions, assistant |
| SCR-03 Fiche | Pour qui, étapes numérotées, **Commencer** | Pièces en résumé, durée, Écouter | Et après ?, poser une question |
| SCR-04 Packs | Packs et prix, **Choisir** | Ce que le pack ajoute au dossier gratuit | Questions fréquentes |
| SCR-05 Paiement | Récapitulatif, consentement, **Payer** | Résultat : réussi, ou échec et quoi faire | Annuler |
| SCR-06 Questionnaire | Question en cours, réponses, **Suivant** | Progression (« 2 sur 5 »), Retour | Pourquoi on vous le demande |
| SCR-07 Pages légales | Texte, **Retour** | Sommaire | Date de mise à jour |
| SCR-08 Désinscription | Adresse concernée, **Me désinscrire** | Confirmation | Lien vers la politique de confidentialité |
| SCR-11 Connexion | Champs, **Se connecter** | Google | Mot de passe oublié, créer un compte, renvoyer le lien |
| SCR-12 Inscription | Champs, **Créer mon compte** | Google ; ensuite « Vérifiez votre boîte, puis revenez dans cet onglet » | Se connecter |
| SCR-13 Mot de passe oublié | E-mail, **Envoyer le lien** | Message « envoyé » | Retour à la connexion |
| SCR-14 Nouveau mot de passe | Nouveau mot de passe, **Enregistrer** | Règles du mot de passe | Lien expiré : en demander un autre |
| SCR-15 Confirmer mon adresse | **Confirmer mon adresse** | Résultat, puis Se connecter | Lien expiré : renvoyer |
| SCR-21 Mon dossier | **Étape suivante** | Dossiers et avancement, échéance la plus proche | Assistant, rappels |
| SCR-22 Dossier | Étapes et état de chaque pièce, **Déposer** sur la pièce manquante | Échéance, Écouter | Historique, contester |
| SCR-23 Déposer | Pièce attendue, **Choisir un fichier** (envoi immédiat) | Formats et taille acceptés | Ce que vérifie l'IA (avec pack) |
| SCR-24 Mes documents | Pièces et verdicts, **Déposer** | Filtrer par dossier | Remplacer |
| SCR-25 Assistant | Fil de réponses, champ de question, **Envoyer** | Règle citée, Écouter | Questions suggérées |
| SCR-26 Compte | Langue et rappels, **Enregistrer** | Profil, sécurité, achats | Exporter mes données, effacer mon compte, se déconnecter |
| SCR-31 Bénéficiaires | Bénéficiaires bloqués en premier, **Ouvrir** | Étape de chacun | Recherche |
| SCR-32 Dossier d'un bénéficiaire | Étape en cours et blocage, **Voir l'étape bloquée** | Pièces et verdicts | Historique |
| SCR-41 Statistiques | M5 dossiers complétés, M6 contrôles contestés, **Choisir la période** | Tendance | Détail par démarche |
| SCR-42 Contenus | Démarches et langues incomplètes, **Modifier** | Dernière mise à jour | Recherche |
| SCR-43 Modifier | Langue en cours, étapes, pièces, **Publier** | Langues incomplètes signalées | Aperçu |
| SCR-91 Erreur | Ce qui s'est passé, **Revenir à l'accueil** | Réessayer | Assistant |
| SCR-92 Hors ligne | Message, **Réessayer** | Ce qui reste disponible | — |

## 8. États à dessiner (étape 4)

Chemins d'erreur, de vide et d'attente du plan, repris de l'as-built v2 et complétés :

- **Vide** : SCR-21 sans dossier (mène à SCR-02), SCR-24 sans document, SCR-31 sans bénéficiaire, SCR-02 sans résultat.
- **Chargement** : SCR-21, SCR-22, SCR-25.
- **Erreur** :
  - service indisponible sur SCR-21, SCR-22, SCR-24, SCR-25 ; paiement échoué (SCR-05) ; SCR-91 page introuvable ;
  - identifiants erronés et compte non confirmé avec « renvoyer le lien » (SCR-11) ;
  - lien expiré sur SCR-14 et SCR-15 ;
  - réponses du questionnaire absentes dans un autre navigateur (SCR-06).
- **Inscription** : « Vérifiez votre boîte » (SCR-12).
- **Pré-vérification** : conforme, avec alerte, contestée, sans pack (SCR-23).
- **Assistant** : limite atteinte sans compte (SCR-01), réponse de repli (SCR-25).
- **Contenu le plus long** : libellés en espagnol et en arabe, démarche à 7 étapes.

## 9. Questions ouvertes

| ID | Question | Porteur | Effet ici |
|---|---|---|---|
| Q2 | Écrans de l'accompagnant et de l'administrateur au-delà de US-10, US-12, US-13 | Ismail | SCR-31, SCR-32, SCR-4x sont un minimum |
| Q3 | Registre : vouvoiement, à confirmer après le questionnaire | Ismail | textes des wireframes |
| Q4 | Audio : bouton « Écouter », navigateur, à confirmer après le questionnaire | Ismail | emplacement réservé |
| Q6 | Porteur des constats Front 9, 15, 22 | Kylian, Ismail | aucun |
| Q9 | Consentement du bénéficiaire avant que l'accompagnant voie son dossier (RGPD) | Ismail | SCR-32 |
| Q10 | Prix : dossier gratuit, pack = pré-vérification par IA et assistant sans limite (A.6) ; à trancher dans ISM-90 | Ismail, marketing | SCR-04, SCR-22, SCR-23 |

## Annexe A. Décisions MCDA (2026-12-18)

Notes 0–5 × poids, total /500.

### A.1 Q3 Registre

A vouvoiement (proposé), B tutoiement, C formulation neutre.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Confiance dans un service administratif | 25 | 5 | 2 | 4 |
| Cohérence avec le benchmark | 20 | 3 | 2 | 4 |
| Lisible par un public qui apprend le français | 20 | 4 | 4 | 3 |
| Traduction en es (usted) et en ar | 15 | 4 | 3 | 3 |
| Effort de correction du constat 17 | 10 | 5 | 4 | 3 |
| Ton chaleureux | 10 | 3 | 5 | 2 |
| **Total** | 100 | **405** | 305 | 335 |

Cohérence avec le benchmark : le registre de service-public n'est pas relevé dans 01-discovery ; l'ANEF parle à la première personne, ce qui favorise C. Sensibilité : poids « ton » 10 → 30 (autres × 70/90) : A 382, B 348, C 305.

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

Sensibilité : poids « coût de reprise » 15 → 35 (autres × 65/85) : A 415, B 336, C 307. Bascule A/C si la note de A sur le principe directeur descend sous 1,33 (450 − 30 × (5 − x) = 340).

### A.4 Questionnaire sans compte

A questionnaire ouvert sans compte, compte demandé pour enregistrer (retenu) ; B compte exigé avant le questionnaire.

| Critère | Poids | A | B |
|---|---|---|---|
| Temps jusqu'à la liste (M2) | 30 | 5 | 2 |
| Fidèle à US-1 (comprendre avant de créer un compte) | 20 | 5 | 2 |
| RGPD (réponses gardées dans le navigateur jusqu'à l'enregistrement) | 20 | 4 | 3 |
| Simplicité technique | 15 | 3 | 5 |
| Création de comptes | 15 | 3 | 5 |
| **Total** | 100 | **420** | 310 |

Sensibilité : poids « simplicité technique » 15 → 35 (autres × 65/85) : A 392, B 355.

### A.5 Réponses pendant la confirmation de l'e-mail

Le lien de confirmation vérifie l'adresse sans ouvrir de session (ISM-107, UC1) : l'usager se reconnecte ensuite. A brouillon côté serveur lié à un jeton anonyme, effacé après 7 jours ; B réponses gardées dans le navigateur, avertissement si la connexion se fait dans un autre navigateur, copie effacée à l'enregistrement, à la déconnexion ou après 7 jours (retenu) ; C compte exigé avant le questionnaire.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Continuité du parcours | 30 | 5 | 3 | 4 |
| RGPD, minimisation | 25 | 3 | 5 | 3 |
| Simplicité technique | 20 | 2 | 5 | 4 |
| Cohérence avec A.4 | 15 | 5 | 5 | 1 |
| Temps jusqu'à la liste (M2) | 10 | 5 | 4 | 1 |
| **Total** | 100 | 390 | **430** | 300 |

Sensibilité : A passe devant B quand le poids « continuité » dépasse 42 environ.

### A.6 Prix

A dossier gratuit, le pack ajoute la pré-vérification par IA et l'assistant sans limite (proposé) ; B pack exigé pour ouvrir un dossier (v2) ; C première démarche gratuite.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Principe directeur accessible à tous | 25 | 5 | 2 | 4 |
| Modèle économique | 25 | 3 | 5 | 4 |
| Cohérence avec la v2 et coût de reprise | 20 | 2 | 5 | 3 |
| Objectif M5 (30 dossiers complétés) | 15 | 5 | 2 | 4 |
| Simplicité du parcours | 15 | 5 | 3 | 3 |
| **Total** | 100 | **390** | 350 | 365 |

Sensibilité : décision fragile. Poids « modèle économique » 25 → 45 (autres × 55/75) : B 390, C 374, A 366 ; bascule A/B à 37,5.
