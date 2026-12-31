# Étude design — étape 4 bis : wireframes de l'application mobile

Wireframes en gris des écrans de l'application mobile et de leurs états clés, à 390 px (ISM-216, epic PIL-26).

Entrée : [03b-app-information-architecture.md](03b-app-information-architecture.md) (périmètre, navigation, parcours). Fichier Figma : [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp), page `50_work`. Haute fidélité : ISM-57.

> **Version à jour : page « 62 Prototype — version 22 »** du même fichier, décrite au [§ 6](#6-étude-ux-de-lapplication) (ISM-220). Les § 2 à § 5 décrivent le premier jet du 2026-12-22 (57 planches, pages `50_work` et « 60 Prototype »), gardé comme trace : ses images et ses vidéos ont encore les anciens mots et une liste sans le contrat d'engagement.

## 1. Règles appliquées

Règles du § 1 de [04-wireframes.md](04-wireframes.md) (gris, tailles réelles, contenu fictif, une action principale, notes en pointillé), plus celles de l'application :

- **Cadre natif** : barre d'état 44 px, en-tête 56 px, barre d'onglets 90 px ou indicateur d'accueil 34 px. Une seule planche pour Android et iOS ; les écarts de retour sont au § 4.2 de 03b.
- **Écrans du système** (fenêtre d'autorisation ; feuille de paiement du store, elle hors première version) : décrits par une note ou une zone grise, sans copier l'apparence d'Android ou d'iOS.
- **Une planche seulement si l'application diffère** du site, ou si l'écran est sur un parcours principal.

## 2. Écrans et états

Une image par groupe d'écrans, états côte à côte, de gauche à droite.

### 2.1 Écrans propres à l'application

| Écran | États dessinés | Image |
|---|---|---|
| SCR-51 Langue | français, arabe (RTL) | [scr-51-langue.png](wireframes/app/scr-51-langue.png) |
| SCR-52 Bienvenue | défaut | [scr-52-bienvenue.png](wireframes/app/scr-52-bienvenue.png) |
| SCR-53 Autorisations | notifications, appareil photo, appareil photo refusé | [scr-53-autorisations.png](wireframes/app/scr-53-autorisations.png) |
| SCR-54 Photographier | viseur, recadrer, photo floue, vérifier les pages | [scr-54-photographier.png](wireframes/app/scr-54-photographier.png) |
| SCR-55 Rappels | notification sur l'écran verrouillé, liste, vide | [scr-55-rappels.png](wireframes/app/scr-55-rappels.png) |
| SCR-56 Biométrie | activation, déverrouillage, échec | [scr-56-biometrie.png](wireframes/app/scr-56-biometrie.png) |
| SCR-57 Hors ligne | Mon dossier, Assistant | [scr-57-hors-ligne.png](wireframes/app/scr-57-hors-ligne.png) |
| SCR-58 Mise à jour | obligatoire, facultative | [scr-58-mise-a-jour.png](wireframes/app/scr-58-mise-a-jour.png) |
| SCR-59 Utilisez le site | compte accompagnant | [scr-59-utilisez-le-site.png](wireframes/app/scr-59-utilisez-le-site.png) |

### 2.2 Écrans repris du site

| Écran | États dessinés | Image |
|---|---|---|
| SCR-01, SCR-02, SCR-03 | défaut | [public-scr-01-02-03.png](wireframes/app/public-scr-01-02-03.png) |
| SCR-04 Pack, SCR-05 Paiement (**hors première version**, § 4) | pack, feuille du store, pack activé, paiement non effectué | [scr-04-05-pack-paiement.png](wireframes/app/scr-04-05-pack-paiement.png) |
| SCR-06 Questionnaire | question, liste des pièces | [scr-06-questionnaire.png](wireframes/app/scr-06-questionnaire.png) |
| SCR-11 Connexion, SCR-12 Inscription | connexion, inscription, « Vérifiez votre boîte », connexion après inscription | [scr-11-12-connexion-inscription.png](wireframes/app/scr-11-12-connexion-inscription.png) |
| SCR-15, SCR-14 par lien profond | confirmer, confirmé, nouveau mot de passe | [liens-profonds-scr-14-15.png](wireframes/app/liens-profonds-scr-14-15.png) |
| SCR-21 Mon dossier | rempli, compte neuf | [scr-21-mon-dossier.png](wireframes/app/scr-21-mon-dossier.png) |
| SCR-22 Dossier | dossier neuf, sans pack, pack activé, pièce déposée sans pack, après dépôt vérifié | [scr-22-dossier.png](wireframes/app/scr-22-dossier.png) |
| SCR-23 Déposer | deux choix, photo prête, semble conforme, à corriger ; sans pack : deux choix, fichier prêt, pièce déposée | [scr-23-deposer.png](wireframes/app/scr-23-deposer.png) |
| SCR-24, SCR-25, SCR-26 | défaut, compte neuf | [usager-scr-24-25-26.png](wireframes/app/usager-scr-24-25-26.png) |

Total : 57 planches, 25 écrans.

## 3. Précisions absentes des planches

- **SCR-24, SCR-55** : dessinés pour un usager avec un pack, d'où les verdicts. Sans pack : « Déposée, sans pré-vérification » (6.3 de 03).
- **SCR-26** : chaque réglage s'applique tout de suite, sans bouton « Enregistrer ».
- **SCR-23** : « La corriger » signale une erreur de lecture ; la valeur est marquée « déclarée par l'usager » et ne change pas le verdict à elle seule (§ 5.2 de 03b).
- **SCR-54** : la pièce photographiée est une facture factice, marquée « SPÉCIMEN » : fournisseur, nom, adresse et montants inventés. Le tampon rouge est le seul élément en couleur, pour qu'on ne la prenne pas pour une vraie pièce.

## 4. Limites

- **Non dessinés** : SCR-07, SCR-13, SCR-91, SCR-92, et les autres états de 04 (SCR-21 vide, chargement, erreur, lien expiré, envoi en cours, pièce contestée). Ils reprennent la planche du site dans le cadre natif.
- **Langues** : l'arabe sur SCR-51 seulement ; anglais et espagnol non dessinés.
- **Limite de l'assistant (UC8) et envoi par e-mail (UC14)** : non dessinés pour l'application.
- **Achat du pack, hors première version** : le pack s'achète sur le site, avec Stripe (Q11, validée par Ismail le 2026-12-25). Les planches SCR-04 et SCR-05 et le parcours 4 sont gardés comme trace, sans être une fonctionnalité prévue. Le prix y est noté `— €` (équivalent de `XX €` dans 04).
- **« Comprendre un courrier officiel »** : absent, tâche ISM-215.

**Défauts connus des planches**, à corriger après la première phase de tests :

| Écran | Défaut | Attendu (03b) |
|---|---|---|
| SCR-01 | Aucun lien vers les pages légales | Lien « Pages légales » en bas de l'écran |
| SCR-22 sans pack (3 planches) | « Voir le pack » ouvre SCR-04 | Statut du pack seul, sans bouton |
| SCR-23 sans pack (2 planches) | « Voir ce que le pack ajoute » et « Ajouter la pré-vérification » mènent à SCR-04 | Pas de lien vers l'achat |
| SCR-23 Semble conforme (note) | « achat dans l'app, Q11 oui » | Aucun achat dans l'application |
| SCR-26 (note) | « Restaurer mes achats » | Achats faits sur le site, sans ce bouton |
| SCR-23 À corriger | « Contester ce contrôle » absent | Action présente, comme sur le site |
| SCR-57 Assistant | Conversation précédente lisible hors ligne | Aucune conversation gardée sur le téléphone |

Le prototype cliquable de ces planches est dans [prototype/](prototype/README.md#6-application-mobile) (ISM-217).

## 5. Validation

Premier jet validé par Benoît le 2026-12-22, sur images. Après la revue, la notification est devenue discrète (SCR-53, SCR-55, SCR-26), choix de Benoît le même jour. Les autres corrections suivent la première phase de tests et de contrôle qualité. L'étape se ferme quand chaque parcours de la première version se fait sans aide.

| Parcours | Planches | Premier jet | Parcours sans aide |
|---|---|---|---|
| 1. Premier lancement et liste des pièces | SCR-51 → SCR-52 → SCR-01 → SCR-02 → SCR-03 → SCR-06 → SCR-12 → SCR-15 → SCR-11 → SCR-56 → SCR-53 (notifications) → SCR-22 | validé | à parcourir |
| 2. Rappel et photo d'une pièce | SCR-55 → SCR-56 → SCR-22 → SCR-23 → SCR-53 → SCR-54 → SCR-23 | validé | à parcourir |
| 3. Usager connecté | SCR-21, SCR-24, SCR-25, SCR-26, SCR-57 | validé | à parcourir |
| 4. Achat du pack (**hors première version**) | SCR-22 (sans pack) → SCR-04 → SCR-05 → SCR-22 (pack activé) | validé | sans objet |
| 5. Mot de passe oublié, par lien profond | SCR-14 → SCR-11 | planche validée | à parcourir |
| 6 et 7. Mise à jour obligatoire, facultative | SCR-58 | validé | à parcourir |
| Rôle non pris en charge (sans numéro) | SCR-11 → SCR-59 | validé | à parcourir |

## 6. Étude UX de l'application

Étude menée du 27 au 30 décembre 2026 (ISM-220) : les écrans sont corrigés, essayés par des testeurs simulés, puis relus, version après version. **Testeurs et relecteurs sont des agents d'IA, pas des personnes : ces résultats servent à nettoyer les écrans, ils ne valident pas l'UX.**

### 6.1 Où la voir

| Page Figma | Contenu |
|---|---|
| [62 Prototype — version 22](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp?node-id=89-2) | **À jour** : 59 parcours, 2 111 planches reliées |
| [61 Prototype — tour 2](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp?node-id=42-2) | Version 13, 1 653 planches, gardée comme trace |
| `50_work`, « 60 Prototype » | Premier jet, 57 planches (§ 2) |

Le nombre de planches vient de Figma, qui ne garde rien en mémoire : chaque état d'un dossier est une planche à part. Seule l'équipe « IADAF » ouvre le fichier. Les planches ne sont pas exportées dans le dépôt.

### 6.2 Ce qui a changé depuis le premier jet

1. **Liste sans compte** : un visiteur obtient sa liste de documents, la garde ou l'envoie avant de créer un compte.
2. **Liste complète** : 7 documents, avec le contrat d'engagement, qui manquait.
3. **Porter ses documents sur le site officiel** : les enregistrer sur le téléphone, puis ouvrir le vrai site ; après chaque ajout, un rappel que la demande n'est pas encore faite.
4. **Après la demande** : garder une preuve, envoyer un papier demandé, répondre à la préfecture, recevoir la carte, finir le dossier.
5. **Employeur** : message prêt à envoyer, date de la demande gardée, rappel ce soir ou demain.
6. **Vivre chez quelqu'un** : trois papiers, pris un par un, sans perte si l'on s'arrête.
7. **Cas difficiles** : plus de travail, nouvel employeur, carte perdue ou volée, pas de preuve d'envoi, retard, pas d'Internet.
8. **Lecture** : quatre tailles de texte, jusqu'au double, dès le premier écran ; un seul bouton principal par écran le plus souvent.
9. **Arnaques** : adresse du vrai site écrite, exemples de vrai et de faux.
10. **Achat** : aucun achat dans l'application (décision Q11 d'Ismail) ; « Mes achats » montre seulement ce qui a été payé.

### 6.3 Mots de l'interface

Mêmes mots que le site ([04 § 1.1](04-wireframes.md#11-mots-de-linterface)). À retenir :

| Mot | Emploi |
|---|---|
| Preuve de votre adresse | Remplace « Justificatif de domicile » ; le nom officiel reste dans la fiche du document |
| Preuve de travail | Nom sur la page 62. Les maquettes en couleur écrivent « Preuve de votre travail » : un seul nom à garder |
| Photo d'identité | Avec un code « e-photo » ; le site écrit « 3 photos d'identité » |
| Demandée | État de l'autorisation de travail après le message à l'employeur, avec la date ; pastille « En attente » dans la liste |

### 6.4 Résultats

| Version | Relecture sur 25 | Tâches réussies | Facilité sur 7 |
|---|---|---|---|
| 13 (page 61) | 17,8 | pas d'essai | |
| 14 | 19,1 | 36 sur 36 | 6,2 |
| 15 à 19 | 19,8 à 20,6 | 54 sur 54 à chaque version | 6,0 |
| 20 | 21,0 | 54 sur 54 | 5,9 |
| 21 | 20,9 | 54 sur 54 | 6,0 |
| 22 (page 62) | 20, 18,5, puis 21 après corrections | 54 sur 54 | 6,0 |

Au tout premier tour, 44 tâches sur 60 étaient réussies, avec une facilité de 3,8 sur 7. Les tâches ont changé ensuite : seules les versions 15 à 22 se comparent vraiment entre elles.

Aucun défaut bloquant sur la version 22. Sa dernière relecture a trouvé 9 défauts gênants : corrigés et rejoués par un script (15 scénarios sans échec), mais pas relus ensuite, et les 54 essais ont eu lieu juste avant ces corrections. Les notes ne bougent presque plus depuis la version 20 : l'étape utile suivante est un essai avec de vraies personnes. Les tâches les moins faciles : créer sa liste au premier lancement (5,5), obtenir la preuve de travail (5,7), répondre à la notification (5,7).

### 6.5 Limites

- **Aucun essai** avec de vraies personnes, un vrai téléphone ou un lecteur d'écran.
- **Langues** : après le choix de la langue, la suite est en français ; les traductions ne sont pas relues par des locuteurs.
- **Règles à confirmer** sur une source officielle : papier demandé et non envoyé, passeport expiré, facture au nom du conjoint, délai du refus implicite, renouvellement sans la carte perdue, façon de déposer selon la préfecture, nom exact de l'attestation de prolongation, endroit du mot « salarié » sur la carte.
- **Non dessinés sur la page 62** : réponse de l'assistant à une nouvelle question, profil et mot de passe, réglage de la biométrie, conditions, démarches CAF et école. SCR-58 (mise à jour) et SCR-59 (« Utilisez le site ») existent seulement sur les pages 50, 60 et 61. « Comprendre un courrier officiel » (ISM-215) n'est dessiné nulle part.
- **« Contester ce contrôle » absent** de la page 62 : l'usager peut garder sa photo malgré l'alerte. La mesure M6, la part des contrôles contestés, ne peut donc pas être calculée dans l'application : à trancher (§ 6.6).

### 6.6 Questions ouvertes

Pour les cinq premières, les écrans portent un texte « à compléter » ou « à décider » tant que l'équipe n'a pas choisi :

| Question | Où elle apparaît |
|---|---|
| Combien de temps les données sont gardées | Vos données |
| Qui peut voir les données (équipe, sociétés qui les gardent ou les lisent) | Vos données |
| Qui est l'éditeur de l'application, et quel contact | Qui sommes-nous ?, Vos données |
| Quelle société fournit l'assistant | Vos données, Assistant |
| L'assistant est-il gratuit ou payant ; prix du contrôle automatique (question Q10) | Gratuit ou payant ? |
| Faut-il ajouter « Contester ce contrôle » dans l'application (M6) | SCR-23 |

### 6.7 Suite

- Maquettes en couleur et vidéos par personne : proposition pour ISM-56 et ISM-57, hors du dépôt. Elles montrent les 7 documents ; les autres corrections des versions 14 à 22 n'y sont pas encore (ISM-219).
- Essai avec 3 à 5 personnes qui ne connaissent pas le projet : guide et page d'essai prêts, pas encore lancé.
