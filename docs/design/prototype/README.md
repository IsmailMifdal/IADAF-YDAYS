# Prototype cliquable des wireframes

Prototype des 99 planches basse fidélité (ISM-171) : les mêmes liens dans Figma et dans une page web, et une vidéo par parcours principal (ISM-213, epic PIL-26). Application mobile : [§ 6](#6-application-mobile).

## 1. Où le voir

| Support | Lien | Pour qui |
|---|---|---|
| Vidéos | [videos/](videos/) : une vidéo MP4 par parcours, de 38 à 83 s ; elles montrent encore les 6 documents et les mots d'avant le 2026-12-31 | Le jury et l'équipe : valider sans rien ouvrir |
| Figma, page « 60 Prototype » | [prototype, parcours 6.1](https://www.figma.com/proto/8ywDkkqBVp7FgEfeAVC1ko?node-id=16-737&starting-point-node-id=16%3A737) ; les autres parcours dans la liste des points de départ | L'équipe : cliquer soi-même (fichier réservé à l'équipe « IADAF ») |
| Page web | depuis la racine du dépôt : `python3 -m http.server 8765 --bind 127.0.0.1 -d docs/design/prototype`, puis `http://127.0.0.1:8765/?s=U21` | Un essai hors Figma |

Les pages 10 à 50 du fichier Figma restent la référence des wireframes ; la page 60 en est une copie câblée, car un prototype Figma ne relie que des écrans d'une même page.

## 2. Parcours

| Point de départ | Parcours (§ 6 de [03](../03-information-architecture.md)) | Vidéo |
|---|---|---|
| U21 | 6.1 Suivre son dossier | oui |
| P01 | 6.2 Obtenir sa liste de documents | oui |
| U22 | 6.3 Déposer et pré-vérifier | oui |
| P01d | 6.4 Comprendre une démarche, sur ordinateur | oui |
| U25 (vidéo : P01) | 6.5 Interroger l'assistant | oui |
| L03en (vidéo : U21) | Langues et arabe de droite à gauche | oui |
| B31, B31d, S41d, S41 | Accompagnant, administrateur | non |
| P08, P91, P92 | Entrées : désinscription par e-mail, lien cassé, hors ligne | non |

## 3. États d'erreur et limites

Chaque état dessiné est atteignable. Ceux qu'un vrai usager ne déclenche pas d'un clic s'ouvrent par un clic sur un élément de la planche précédente :

| Pour voir | Cliquer sur |
|---|---|
| Recherche sans résultat (P02none) | le champ de recherche de P02 |
| Paiement en échec (P05ko) | « Paiement sécurisé par Stripe » sur P05 |
| Identifiants erronés, compte non confirmé (A11err, A11unc) | le champ e-mail, le champ mot de passe de A11 |
| Lien expiré (A14exp, A15exp) | le titre de A14, de A15 |
| Réponses absentes (P06lost) | le titre « Votre liste » de P06list |
| Suivi indisponible, dossier vide (U21err, U21empty) | « Bonjour », « Mes dossiers » sur U21 |
| Service en erreur (U22err) | le titre de U22 |
| Fichier refusé, alerte (U23ref, U23warn) | la ligne des formats sur U23 ; le nom du fichier pendant l'envoi |
| Bénéficiaires vides (B31e) | le titre de B31 |

« Envoi en cours » passe seul au résultat après 2,5 s ; « Chargement » passe seul à U21 après 1,5 s.

Les cases à cocher et les choix ne réagissent pas ; les champs ne servent qu'à ouvrir les états du tableau ci-dessus. Sur P05, « Payer » marche sans cocher les deux cases, alors que la planche le prévoit inactif jusque-là.

**Un état de dossier par situation.** Après un dépôt, un achat ou une contestation, le dossier affiché juste après tient compte de l'action :

| Situation | Écrans |
|---|---|
| Compte neuf, sans pack | A11new, U21new, U22new, U24empty, U25new, U26new ; dépôt : U23n, puis U22dep |
| Pack payé (P05ok) | U22paid |
| Avec un pack, document ajouté | U21sent, U22sent, U24sent |
| Contrôle contesté, titre de séjour remplacé | U22cont, U22idk ; U22fix |

**Limite** : le prototype ne garde rien en mémoire. Depuis ces écrans, « Assistant » et « Compte » ouvrent une version commune, et « Mon dossier » y ramène au dossier de départ, pas à l'état après l'action.

**Fin de parcours volontaire** : pour limiter ces contradictions, ces éléments ne réagissent pas :

- « Choisir un fichier » pour le passeport (U23pass), l'autorisation de travail (U23aut) et sur ordinateur (U23d) ;
- « Ajouter » sur U22paid, U22cont, U22idk et U22fix ;
- la flèche de retour, « Mon dossier » et « Documents » sur les états intermédiaires du dossier (U22dep, U22paid, U22cont, U22idk, U22fix) ;
- « Se connecter » sur la version ordinateur de « Vérifiez votre boîte » (A12boxd).

Les réponses de l'assistant en repli (U25fb) et le fichier refusé (U23ref) n'existent qu'en version « avec un pack ».

## 4. Fichiers

| Fichier | Rôle |
|---|---|
| [links.json](links.json) | Source des liens : alias d'écran → nœud Figma, liens, délais, points de départ. Un `^` devant un nœud désigne son parent (la carte entière plutôt que son titre). |
| [hotspots.json](hotspots.json) | Zones cliquables relues dans Figma après le câblage, une par ligne : écran, nœud, x, y, largeur, hauteur, destination, délai en ms |
| [index.html](index.html) | Page web : lit les deux JSON et les images de `screens/` (ceux de `app/` avec `?p=app`) ; le bouton Retour du navigateur revient à l'écran précédent |
| [screens/](screens/) | Les 99 planches exportées de la page 60, à l'échelle 1, nommées d'après leur nœud |
| [walkthrough.json](walkthrough.json) | Script des 6 vidéos (textes d'avant le 2026-12-31, comme les vidéos) : étapes, cibles cliquées, textes, zone agrandie, durée (même format qu'au § 6) |
| [videos/](videos/) | Les 6 vidéos, 1920 × 1080, 30 images/s |

## 5. Mettre à jour

1. Corriger la planche dans les pages 10 à 50, puis recopier l'écran dans la page 60 (même nom, même place).
2. Modifier `links.json`, recâbler la page 60 et relire les zones dans `hotspots.json`.
3. Réexporter les planches modifiées dans `screens/`, puis réenregistrer les vidéos concernées.

Le câblage, la relecture des zones et l'enregistrement des vidéos passent par l'outillage personnel de Benoît, non versionné ; les JSON suffisent à les refaire avec un autre outil. Vérifié le 2026-12-23 : 289 liens et 3 délais identiques dans Figma, `links.json` et `hotspots.json`, chaque lien mène au bon écran dans la page web. Le 2026-12-31, après le passage aux mots simples et à 7 documents ([04 § 1.1](../04-wireframes.md#11-mots-de-linterface)), les zones ont été relues dans Figma : mêmes liens et mêmes délais, 51 zones déplacées ou agrandies.

En haute fidélité (ISM-58, ISM-57), on garde les alias et `walkthrough.json` ; seuls les écrans, les nœuds et les zones changent.

## 6. Application mobile

Prototype des 57 planches de l'application ([04b](../04b-app-wireframes.md), ISM-217). Même page web et même format de fichiers que le site ; tout est dans [app/](app/). C'est le premier jet, avec les anciens mots et une liste sans le contrat d'engagement : la version à jour est la page « 62 Prototype — version 22 » de Figma, pas exportée ici ([04b § 6](../04b-app-wireframes.md#6-étude-ux-de-lapplication)).

**Achat du pack, hors première version** : le pack s'achète sur le site, avec Stripe (Q11, validée par Ismail le 2026-12-25). Le parcours 4, sa vidéo et les écrans P04, P05store, P05ok et P05ko sont gardés comme trace, sans être une fonctionnalité prévue. « Voir le pack », « Voir ce que le pack ajoute » et « Ajouter la pré-vérification », visibles sur d'autres écrans, sont aussi hors première version ([04b § 4](../04b-app-wireframes.md#4-limites)).

| Support | Lien |
|---|---|
| Vidéos | [app/videos/](app/videos/) : parcours 1 (103 s), 2 (71 s), 3 (60 s) et 4 (50 s, hors première version) ; pas de vidéo pour les parcours 5 à 7 |
| Figma, page « 60 Prototype » | [prototype, parcours 1](https://www.figma.com/proto/5IKxh0DfIGjinElYLK3TRp?node-id=9-52&starting-point-node-id=9%3A52&page-id=9%3A51) (fichier réservé à l'équipe) |
| Page web | même serveur qu'au § 1, puis `http://127.0.0.1:8765/?p=app` ; un écran précis : `?p=app&s=U22pack` |

| Point de départ | Parcours |
|---|---|
| L51 | 1. Premier lancement et liste des pièces |
| N55lock | 2. Rappel et photo d'une pièce (usager avec un pack) |
| U21 | 3. Usager connecté |
| U22 | 4. Achat du pack (hors première version) |
| A14 | 5. Mot de passe oublié, par lien profond |
| M58, M58o | 6 et 7. Mise à jour obligatoire, facultative |

États ouverts par un clic sur un élément de la planche précédente :

| Pour voir | Cliquer sur |
|---|---|
| Langue en arabe (L51ar) | « العربية » sur L51 |
| Compte accompagnant (R59) | le titre de A11 |
| Biométrie en échec (B56ko) | le titre de B56 |
| Appareil photo refusé (C53no), photo floue (C54blur) | le titre de C53 ; la consigne sous l'image de C54crop |
| Pièce à corriger (U23ko) | le badge « SEMBLE CONFORME » de U23ok |
| Paiement non effectué (P05ko), hors première version | la zone sombre de P05store |
| Hors ligne (O57), aucun rappel (N55e) | « Bonjour » sur U21 ; le titre de N55 |

**Limites** :

- Un compte neuf a ses propres écrans : A11new, U21new, U22new, U24new, U25new, U26new ; dépôt sans pack : U23n, U23readyn, U23nopack, puis U22dep.
- Dans le prototype, le pack s'achète depuis U22 seulement (sans pack, 3 pièces déjà déposées) : « Voir le pack » ne réagit pas sur U22new et U22dep.
- Fin de parcours volontaire, comme au § 3 : « Déposer », la flèche de retour, « Mon dossier » et « Documents » sur U22, U22dep et U22sent ; « Photographier » et « Voir ce que le pack ajoute » sur U23n ; « Ajouter la pré-vérification » sur U23nopack ; « Rappels » sur U21new.
- Comme au § 3, « Assistant » et « Compte » puis « Mon dossier » ramènent au dossier de départ, pas à l'état après l'action ; depuis U22, c'est un dossier avec un pack.
- U23ko montre le résultat d'une autre facture, datée du 3 juillet 2026.
- Certains éléments ne réagissent pas : « Mot de passe oublié ? », « Renvoyer le lien », « Ouvrir le site », les champs, les choix, « Continuer avec Google » sur A12.
- Après L51ar, la suite est en français.

**Vidéos** : téléphone entier à gauche, explication et zoom à droite. Elles sont calculées image par image, et non filmées dans la page web, à partir de :

- [app/walkthrough.json](app/walkthrough.json) : étapes, textes et zone agrandie (`zoom` : x, y, largeur, hauteur dans la planche), durée (`seconds`) ;
- [app/hotspots.json](app/hotspots.json) : position des clics ; chaque clic mène à l'écran de l'étape suivante, comme dans le prototype ;
- des exports Figma des planches à l'échelle 4, non versionnés, pour garder un texte net.

Vérifié le 2026-12-23 : les 155 liens mènent au bon écran dans la page web, et les 289 du site aussi.
