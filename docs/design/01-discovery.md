# Étude de design — étape 1 : découverte

Ce document fixe le point de départ de l'étude de design du front IADAF : pour qui, sous quelles contraintes, ce que vaut l'interface actuelle et ce que font les produits comparables.

- Tâche : ISM-169 (épopée PIL-26). Étape suivante : définition, ISM-170.
- Version étudiée : v2, commit `c0c70d8`, relevée dans [00-as-built-v2.md](00-as-built-v2.md) ; v1 (`d95adba`) dans [00-as-built-v1.md](00-as-built-v1.md).
- Fichier Figma de l'étape : [IADAF — 01 Discovery](https://www.figma.com/design/YyDp4OdsKb438SUWyC2jQ4), dossier `50_work`, page « Benchmark ».
- Règle : chaque affirmation cite sa source. Une hypothèse est marquée « à confirmer ».

## 1. Utilisateurs et contexte d'usage

Aucun entretien ni test utilisateur n'a encore eu lieu. La recherche utilisateur appartient au pôle Marketing (questionnaire ISM-175) et aux 20 tests utilisateurs prévus en mars (`docs/equipe/ORGANISATION.md`). Cette étape ne produit ni questionnaire ni guide d'entretien.

### 1.1 Profils

| Profil | Ce qu'il vient faire | Présent en v2 | Source |
|---|---|---|---|
| Visiteur | Comprendre le service, poser une première question | Oui | as-built v2 |
| Usager non francophone | Aller « de sa première question jusqu'à un dossier complet » | Oui | ORGANISATION.md, as-built v2 |
| Acheteur | Payer un pack de démarche | Oui | as-built v2 |
| Titulaire d'un compte | Suivre ses documents, ses packs, ses réglages | Oui | as-built v2 |
| Accompagnant | Une association suit plusieurs bénéficiaires | Non (prévu en mars) | ORGANISATION.md ; absence constatée dans l'as-built v2 |
| Administrateur | Back-office `/admin` : statistiques, qualité de l'IA, contenus | Non | ORGANISATION.md ; absence constatée dans l'as-built v2 |

Les deux profils absents sont à traiter à l'étape 2 (ISM-170).

### 1.2 Public et situation

- Personnes vulnérables : étrangers, situation administrative précaire, parfois non francophones (`docs/rgpd/aipd-preparation.md`).
- Documents manipulés : pièces d'identité, titres de séjour, avis d'imposition, données de santé (même source).
- Deux supports : le site et une application mobile React Native + Expo (ORGANISATION.md).

### 1.3 Scène d'usage — hypothèses à confirmer par ISM-175 et les tests de mars

- Appareil principal : téléphone, à une main, connexion mobile.
- Lecture lente, dans une langue seconde ou par traduction.
- Session courte et interrompue : l'usager revient avec un document manquant.
- Stress élevé : un rendez-vous ou un délai de préfecture en jeu.

Aucune de ces hypothèses n'a de mesure à ce jour. Elles ne justifient aucune décision avant confirmation.

## 2. Contraintes

| Contrainte | Détail | Source |
|---|---|---|
| Langues | 4 langues d'interface : fr, en, ar, es | `AGENTS.md` |
| Sens d'écriture | Arabe de droite à gauche, sur le site et le mobile | ORGANISATION.md |
| Mobile | React Native + Expo dans `mobile/` ; TypeScript et dictionnaires partagés avec le site | ORGANISATION.md |
| Système de design | Commun au site et au mobile ; maquettes Figma avant le code | ORGANISATION.md (rôle UX/UI) |
| Accessibilité | WCAG AA, Lighthouse ≥ 90 ; audit d'accessibilité en avril | ORGANISATION.md |
| RGPD | AIPD obligatoire : public vulnérable, usage innovant (LLM, OCR), données très personnelles | `docs/rgpd/aipd-preparation.md` |
| Rôle de l'IA | « The rules decide; the model explains and never produces a verdict » : l'interface de pré-contrôle n'affiche jamais un verdict du modèle | ADR-0001, décision 3 |
| Échéance | Soutenance de l'étude de design (PIL-26) le 2027-01-14 | `docs/design/README.md` ; jalon Linear « Soutenance Ydays — 14 janvier » |

Objectifs chiffrés du projet que l'interface doit servir (ORGANISATION.md) :

- 100 comptes, 30 dossiers complets, 8 démarches guidées.
- 90 % de réponses exactes sur 100 questions de référence ; moins de 10 % de contrôles contestés.
- 99 % de disponibilité, 0 faille critique.

Points RGPD visibles dans l'interface (as-built v2), à reprendre à chaque étape :

- E-mail toujours affiché dans la barre latérale.
- Le widget de chat collecte l'e-mail du visiteur (conservé 3 ans au plus).
- Le pré-contrôle lit des pièces d'identité et un IBAN.
- Jetons dans des URL.
- Politique de confidentialité incomplète et en français seulement.
- Les documents déposés et les conversations peuvent contenir des données sensibles (titre de séjour, santé) : aucune maquette ni capture n'en montre de réelles.
- Une identité en dur de la v1 reste lisible dans l'historique Git (`d95adba`, as-built v1) : à signaler à Ismail (accord de la personne ou réécriture de l'historique).

## 3. Décisions

### 3.1 Décisions qui restent

| Décision | Source |
|---|---|
| 4 langues d'interface, arabe de droite à gauche | `AGENTS.md`, ORGANISATION.md |
| Un seul système de design pour le site et le mobile | ORGANISATION.md |
| WCAG AA comme plancher | ORGANISATION.md |
| Les règles décident, le modèle explique | ADR-0001, décision 3 |
| Une page « mes démarches » est prévue | ADR-0001, décision 2 |
| Composer avec les primitives existantes, pas de contrôle mort | `DESIGN.md` |
| Bleu = marque et action principale ; le rouge n'est jamais une action principale | `DESIGN.md` |
| Trois retours par élément cliquable : survol, focus, appui | `DESIGN.md` |
| `prefers-reduced-motion` neutralise les animations | `DESIGN.md` |

D'après l'as-built v2, les règles de `DESIGN.md` n'ont pas été validées et le code s'en écarte (constat 23) : elles restent comme entrée, à reconfirmer à l'étape du système de design (ISM-56).

### 3.2 Décisions remplacées ou à reprendre

| Décision | Pourquoi | Étape |
|---|---|---|
| Interface v1 (`d95adba`) | Remplacée par la v2 | — |
| Thème sombre partiel de la v1 (3 pages) | Retiré : la v2 n'a pas de thème sombre (as-built v1, écarts) | ISM-56 décide s'il revient |
| « 25 langues » annoncées sur l'accueil v1 | Corrigé en v2 : 4 langues (as-built v1, écarts) | — |
| Pile de polices système (v1) | Remplacée par Inter (as-built v1, écarts) | ISM-56 |
| Palette Tailwind par défaut, sans jetons (v1) | Remplacée par les jetons de `tokens.ts` et `globals.css` (46 variables relevées) (as-built v1, écarts) | ISM-56 |
| Identité et données en dur (v1) | Remplacées par la session et les services réels (as-built v1, écarts) | — |
| Valeurs de rayons et d'ombres de `DESIGN.md` | Le code utilise 8 et 24 px et `shadow-2xl` hors règle (constat 23) | ISM-56 |
| Gris `#99a1af` pour les textes secondaires | Contraste 2,51 à 2,6:1 (constats 1 et 2) | ISM-56 |
| Emojis comme icônes | Aspect de gabarit (constat 18) | ISM-170, ISM-56 |
| Mélange « tu » / « vous » | Un seul registre à choisir (constat 17) | ISM-170 |
| Pages légales en français seulement | Public non francophone (constat 15) | Front + RGPD |

## 4. Audit de la v2

Mesures prises sur un build contrôlé : commit `c0c70d8`, comptes de démonstration, 57 vues à 390, 768 et 1440 px, en français. Détail, méthode et planches : [00-as-built-v2.md](00-as-built-v2.md) et le fichier Figma [IADAF — v2 as built](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH) (page « 10 Pages », [nœud 5-11](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=5-11)).

### 4.1 Note par dimension — 23 / 45

La note est un indicateur de tendance, pas un objectif (as-built v2). La v1 était à 16 / 45.

| Dimension | Note / 5 |
|---|---|
| Hiérarchie | 3 |
| Typographie | 2 |
| Mise en page | 3 |
| Couleur et contraste | 2 |
| États | 2 |
| Mouvement | 4 |
| Accessibilité | 3 |
| Résistance du contenu | 2 |
| Marques de gabarit | 2 |

### 4.2 Constats

Colonne « Traité par » : DS = système de design (ISM-56) ; Déf. = définition (ISM-170) ; Front = correctif de code par l'équipe front, hors étude ; RGPD = contenu légal. Le numéro renvoie au constat de `00-as-built-v2.md` ; la colonne « Planche » donne la section Figma de la route où le constat se voit.

**Must**

| N° | Mesure | Planche | Besoin touché | Traité par |
|---|---|---|---|---|
| 1 | `#99a1af` sur `#fafbfc` : 2,51:1 (`/`, noms d'administrations) | [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2) | Lire le contenu (WCAG AA : 4,5:1) | DS |
| 2 | `#99a1af` sur blanc : 2,6:1 à 12 px (textes d'aide, packs, tableau de bord, documents, réglages) | [18-6](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-6), [18-12](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-12) | Lire les aides | DS |
| 3 | `#bedbff` sur `#155dfc` : 3,68:1 (e-mail de la barre latérale) | [18-12](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-12) | Vérifier son compte | DS |
| 4 | Vert emerald-600 : 3,57 à 3,69:1 (messages de succès, « En ligne ») | [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2), [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) | Savoir qu'une action a réussi | DS |
| 5 | Blanc sur `#2b7fff` : 3,7:1 (initiales de l'avatar) | [18-12](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-12) | Se reconnaître | DS |
| 6 | `?checkout=success` et `cancelled` ignorés | [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16), [18-6](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-6) | L'acheteur ne sait pas si son paiement a réussi | Front |
| 7 | Arabe rendu en Arial ; IBM Plex Sans Arabic non appliquée (`globals.css:42`) | [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2) (arabe) | Lire en arabe | Front |

**Should**

| N° | Mesure | Planche | Besoin touché | Traité par |
|---|---|---|---|---|
| 8 | À 390 px : onglets de 682 px dans 356 px, sections de `/settings` cachées | [18-18](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-18) | Atteindre ses réglages sur téléphone | DS |
| 9 | À 390 px : tableau de 413 px dans 308 px, non atteignable au clavier (`/confidentialite`) | [18-10](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-10) | Lire ses droits | Front |
| 10 | Cibles sous 44 px : liens 15 à 20 px, sélecteur de langue 32 à 36 px, filtres 34 px | [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2), [18-7](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-7) | Toucher sans erreur ; changer de langue | DS |
| 11 | Pas de lien d'évitement | [18-12](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-12) | Naviguer au clavier | DS |
| 12 | Textes de 10 à 11 px, 13,5 px hors échelle, un champ à 14 px à 390 px (zoom iOS) | [18-15](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-15), [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16), [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2) | Lire et saisir sur téléphone | DS |
| 13 | Pas de page d'erreur ni de 404 | [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16), [18-17](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-17) (états « introuvable ») | Se rattraper après une erreur | Front |
| 14 | Erreur générique de `/chatIa` qui nomme « OpenAI » | [18-15](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-15) | Comprendre quoi faire | Front |
| 15 | Pages légales en brouillon, « [à compléter] », français seulement | [18-9](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-9), [18-10](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-10), [18-11](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-11) | Connaître ses droits dans sa langue | Front + RGPD |
| 16 | Pack en arabe avec des noms de documents en français | [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) | Savoir quel document fournir | Front |
| 17 | « tu » et « vous » mêlés dans le widget de chat | [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2) | Confiance | Déf. |
| 18 | Emojis comme icônes, aspect de gabarit | [5-13](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=5-13), [18-2](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2), [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) | Confiance dans un service administratif | Déf. + DS |
| 23 | Rayons de 8 et 24 px, `shadow-sm/md/2xl` hors jetons ; 5 primitives redéfinies dans `settings/ui.tsx` | [18-18](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-18) | Cohérence | DS |

**Nice**

| N° | Mesure | Planche | Besoin touché | Traité par |
|---|---|---|---|---|
| 19 | « 0.00 Mo » affiché | [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) | Clarté | Front |
| 20 | `transition: all` | [18-14](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-14), [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) | Performance | DS |
| 21 | Libellés tronqués sur la page d'un pack à 390 px | [18-16](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) | Lire le contenu du pack | DS |
| 22 | `/profil` redirige vers `/settings` | [18-19](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-19) | Navigation prévisible | Front |

### 4.3 Ce que l'audit ne couvre pas

- Firefox et WebKit, états de survol, lecteur d'écran, contraste sur dégradé. Pas de thème sombre à mesurer : la v2 n'en a pas.
- Mesures en arabe, anglais et espagnol : les planches arabes sont des captures, non mesurées.
- États d'erreur et de chargement simulés ; réponses de l'assistant simulées.
- Aucun écran accompagnant ni administrateur.
- Deux points de l'as-built v1 « à vérifier en v2 », non remesurés : `gray-500` sur `gray-100` (4,39:1) ; zone de messages de `/chatIa` non focalisable à 390 px (`front/src/app/(app)/chatIa/page.tsx:102`).

## 5. Benchmark

Quatre services publics français qu'un usager d'IADAF rencontre déjà. Pages visitées le 2026-12-18, à 1440 × 900 seulement : le mobile n'est pas comparé, alors que le téléphone est l'appareil supposé du § 1.3 (limite, voir Q1). Les captures sont dans le fichier Figma de l'étape, page « Benchmark ». welcometofrance.com est écarté : il vise les investisseurs et n'a pas d'arabe.

| Produit | Premier écran | Navigation | Langues | Aide et états | Capture |
|---|---|---|---|---|---|
| service-public.gouv.fr | Titre d'accueil, recherche, cartes par événement de vie | Par événement de vie ; fiche de démarche en étapes numérotées 1 à 7 | fr, en | Questions conditionnelles qui donnent la liste des pièces ; « Où s'adresser ? » ; bouton d'écoute ; PDF ; pas de chat | [01](https://www.figma.com/design/YyDp4OdsKb438SUWyC2jQ4?node-id=1-2) |
| refugies.info | Promesse en une phrase, recherche, téléchargement de l'application | Fiches en étapes 1 à 5, puis « Et après ? » | fr, en, ar, ps, fa, ti, ru, uk ; taux de traduction affiché par langue (arabe 93 %) | « Écouter » par section ; connexion facultative ; `/ar` en `dir=rtl`, mise en page inversée, quelques libellés restés en français | [02](https://www.figma.com/design/YyDp4OdsKb438SUWyC2jQ4?node-id=1-3) |
| France Titres (ants.gouv.fr) | Titre institutionnel, photo, bandeau de cookies par-dessus | Menu : Vos démarches, Actualités, L'Agence, Aide & Contact ; un sous-site par titre | Sélecteur présent (« FR ») ; liste non relevée | Pas de chat trouvé | [03](https://www.figma.com/design/YyDp4OdsKb438SUWyC2jQ4?node-id=1-4) |
| ANEF | Bandeau d'information, puis cartes de tâche à la première personne (« Je demande ou renouvelle un titre de séjour ») | Par tâche | fr, en, zh | « Besoin d'aide ? » ; bandeau de cookies en premier | [04](https://www.figma.com/design/YyDp4OdsKb438SUWyC2jQ4?node-id=1-5) |

Pages visitées :

- service-public.gouv.fr : [accueil](https://www.service-public.gouv.fr/), [fiche F21091](https://www.service-public.gouv.fr/particuliers/vosdroits/F21091) (fiche de passeport) ; accessibilité lue dans le pied de page, déclaration non ouverte.
- refugies.info : [accueil](https://refugies.info/), [`/ar`](https://refugies.info/ar), [fiche de démarche](https://www.refugies.info/demarche/5eb91481c2622f004e5fa686), [déclaration d'accessibilité](https://www.refugies.info/declaration-accessibilite).
- France Titres : [accueil](https://ants.gouv.fr/), [toutes les démarches](https://ants.gouv.fr/toutes-les-demarches), [sous-site passeport](https://passeport.ants.gouv.fr/demarches-en-ligne).
- ANEF : [accueil particuliers](https://administration-etrangers-en-france.interieur.gouv.fr/particuliers/#/).

Accessibilité déclarée par chaque site : service-public.gouv.fr « totalement conforme » ; refugies.info totalement conforme au RGAA 4.1.2 ; France Titres et ANEF « partiellement conforme ».

**À garder**

- Démarche en étapes numérotées (service-public, refugies.info), avec la suite annoncée (« Et après ? », refugies.info).
- Questions conditionnelles qui produisent la liste des pièces (service-public) : même logique que le pré-contrôle par règles de l'ADR-0001.
- Cartes de tâche à la première personne (ANEF).
- Taux de traduction affiché par langue (refugies.info) : honnête quand une langue est incomplète (constats 15 et 16).
- Écoute audio : par section sur refugies.info, un bouton par page sur service-public ; à étudier à l'étape 2, non décidé.
- Connexion facultative pour lire (refugies.info).

**À éviter**

- Titre d'accueil institutionnel qui ne dit pas quoi faire (France Titres).
- Bandeau de cookies qui couvre le premier écran (France Titres, ANEF ; visible aussi sur la capture de service-public).
- Un sous-site par démarche (France Titres) : l'usager perd ses repères.
- Libellés non traduits dans une page traduite (refugies.info `/ar`) : même défaut que le constat 16.
- Parmi les trois sites dont la liste de langues est relevée, aucun n'a l'espagnol et seul refugies.info a l'arabe (France Titres : liste non relevée). Les 4 langues d'IADAF sont un point de différence, à condition de régler les constats 7, 15 et 16.

Ce benchmark de design peut servir de base au benchmark marketing ISM-186 (Ilona).

## 6. Questions ouvertes

| N° | Question | Responsable | Étape |
|---|---|---|---|
| Q1 | La scène d'usage du § 1.3 est-elle vraie (téléphone, langue, stress) ? Si oui, refaire le benchmark à 390 px | Marketing (ISM-175), tests de mars | ISM-170 la reprend dès qu'une mesure existe |
| Q2 | Quels écrans pour l'accompagnant et l'administrateur ? | Benoît, Ismail | ISM-170 |
| Q3 | « tu » ou « vous » ? | Ismail | ISM-170 |
| Q4 | L'écoute audio entre-t-elle dans le périmètre ? | Ismail | ISM-170 |
| Q5 | Quelles règles de `DESIGN.md` deviennent des jetons ? | Benoît | ISM-56 |
| Q6 | Qui porte les constats « Front » (6, 7, 9, 13 à 16, 19, 22) ? | Kylian, Ismail | Tâches Linear à ouvrir sous PIL-26 |
| Q7 | Mesures en arabe, anglais, espagnol et au lecteur d'écran ; les deux points v1 « à vérifier en v2 » du § 4.3 | Benoît | Audit d'accessibilité d'avril |
