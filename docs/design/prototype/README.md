# Prototype cliquable des wireframes

Prototype des 75 planches basse fidélité (ISM-171) : les mêmes liens dans Figma et dans une page web, et une vidéo par parcours principal (ISM-213, epic PIL-26). Application mobile : [§ 6](#6-application-mobile).

## 1. Où le voir

| Support | Lien | Pour qui |
|---|---|---|
| Vidéos | [videos/](videos/) : une vidéo MP4 par parcours, de 41 à 85 s | Le jury et l'équipe : valider sans rien ouvrir |
| Figma, page « 60 Prototype » | [prototype, parcours 6.1](https://www.figma.com/proto/8ywDkkqBVp7FgEfeAVC1ko?node-id=16-737&starting-point-node-id=16%3A737) ; les autres parcours dans la liste des points de départ | L'équipe : cliquer soi-même (fichier réservé à l'équipe « IADAF ») |
| Page web | depuis la racine du dépôt : `python3 -m http.server 8765 --bind 127.0.0.1 -d docs/design/prototype`, puis `http://127.0.0.1:8765/?s=U21` | Les vidéos ; un essai hors Figma |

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
| Fichier refusé, alerte, sans pack (U23ref, U23warn, U23nopack) | la ligne des formats sur U23 ; le nom du fichier, le badge « ENVOI… » pendant l'envoi |
| Documents vides, bénéficiaires vides (U24empty, B31e) | le titre de U24, de B31 |

« Envoi en cours » passe seul à « conforme » après 2,5 s ; « Chargement » passe seul à U21 après 1,5 s.

Les cases à cocher et les choix ne réagissent pas ; les champs ne servent qu'à ouvrir les états du tableau ci-dessus. Sur P05, « Payer » marche sans cocher les deux cases, alors que la planche le prévoit inactif jusque-là.

## 4. Fichiers

| Fichier | Rôle |
|---|---|
| [links.json](links.json) | Source des liens : alias d'écran → nœud Figma, liens, délais, points de départ. Un `^` devant un nœud désigne son parent (la carte entière plutôt que son titre). |
| [hotspots.json](hotspots.json) | Zones cliquables relues dans Figma après le câblage, une par ligne : écran, nœud, x, y, largeur, hauteur, destination, délai en ms |
| [index.html](index.html) | Page web : lit les deux JSON et les images de `screens/` (ceux de `app/` avec `?p=app`) ; le bouton Retour du navigateur revient à l'écran précédent |
| [screens/](screens/) | Les 75 planches exportées de la page 60, à l'échelle 1, nommées d'après leur nœud |
| [walkthrough.json](walkthrough.json) | Script des 6 vidéos : étapes, cibles cliquées, bulles d'aide |
| [videos/](videos/) | Les 6 vidéos, 1920 × 1080, 30 images/s |

## 5. Mettre à jour

1. Corriger la planche dans les pages 10 à 50, puis recopier l'écran dans la page 60 (même nom, même place).
2. Modifier `links.json`, recâbler la page 60 et relire les zones dans `hotspots.json`.
3. Réexporter les planches modifiées dans `screens/`, puis réenregistrer les vidéos concernées.

Le câblage, la relecture des zones et l'enregistrement des vidéos passent par l'outillage personnel de Benoît, non versionné ; les JSON suffisent à les refaire avec un autre outil. Vérifié le 2026-12-22 : 220 liens et 2 délais identiques dans Figma, `links.json` et `hotspots.json`, chaque lien mène au bon écran dans la page web.

En haute fidélité (ISM-58, ISM-57), on garde les alias et `walkthrough.json` ; seuls les écrans, les nœuds et les zones changent.

## 6. Application mobile

Prototype des 47 planches de l'application ([04b](../04b-app-wireframes.md), ISM-217). Même page web et même format de fichiers que le site ; tout est dans [app/](app/).

| Support | Lien |
|---|---|
| Vidéos | [app/videos/](app/videos/) : parcours 1 (87 s), 2 (65 s), 4 (45 s) et 5 (39 s) ; pas de vidéo pour les parcours 3 et 6 |
| Figma, page « 60 Prototype » | [prototype, parcours 1](https://www.figma.com/proto/5IKxh0DfIGjinElYLK3TRp?node-id=9-52&starting-point-node-id=9%3A52&page-id=9%3A51) (fichier réservé à l'équipe) |
| Page web | même serveur qu'au § 1, puis `http://127.0.0.1:8765/?p=app` ; un écran précis : `?p=app&s=U22pack` |

| Point de départ | Parcours |
|---|---|
| L51 | 1. Premier lancement et liste des pièces |
| N55lock | 2. Rappel et photo d'une pièce (usager avec un pack) |
| M58, M58o | 3. Mise à jour obligatoire, facultative |
| U21 | 4. Usager connecté |
| U22 | 5. Achat du pack |
| A14 | 6. Mot de passe oublié, par lien profond |

États ouverts par un clic sur un élément de la planche précédente :

| Pour voir | Cliquer sur |
|---|---|
| Langue en arabe (L51ar) | « العربية » sur L51 |
| Compte accompagnant (R59) | le titre de A11 |
| Biométrie en échec (B56ko) | le titre de B56 |
| Appareil photo refusé (C53no), photo floue (C54blur) | le titre de C53 ; la consigne sous l'image de C54crop |
| Pièce à corriger (U23ko) | le badge « RECEVABLE » de U23ok |
| Paiement non effectué (P05ko) | la zone sombre de P05store |
| Hors ligne (O57), aucun rappel (N55e) | « Bonjour » sur U21 ; le titre de N55 |

**Limites** :

- SCR-23, SCR-04 et SCR-05 existent en un seul exemplaire pour tous les parcours. Fermer SCR-23, même sans déposer, mène au dossier avec pack ; revenir de SCR-04 mène au dossier sans pack, avec 3 pièces déjà déposées.
- Sur B56on, « Activer » et « Plus tard » mènent toujours à la suite du parcours 1 (rappels, puis dossier neuf), même pour un compte existant.
- Après un dépôt, la pièce reste « à déposer » : la planche « après dépôt » n'est pas dessinée.
- U23ko montre le résultat d'une autre facture, datée du 3 juillet 2026.
- Certains éléments ne réagissent pas : « Mot de passe oublié ? », « Renvoyer le lien », « Ouvrir le site », les champs, les choix, « Continuer avec Google » sur A12.
- Après L51ar, la suite est en français.

**Vidéos** : téléphone entier à gauche, explication et zoom à droite. Elles sont calculées image par image, et non filmées dans la page web, à partir de :

- [app/walkthrough.json](app/walkthrough.json) : étapes, textes et zone agrandie (`zoom` : x, y, largeur, hauteur dans la planche) ;
- [app/hotspots.json](app/hotspots.json) : position des clics ; chaque clic mène à l'écran de l'étape suivante, comme dans le prototype ;
- des exports Figma des planches à l'échelle 4, non versionnés, pour garder un texte net.

Vérifié le 2026-12-22 : les 130 liens mènent au bon écran dans la page web, et les 220 du site aussi.
