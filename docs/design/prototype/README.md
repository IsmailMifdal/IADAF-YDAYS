# Prototype cliquable des wireframes

Prototype des 75 planches basse fidélité (ISM-171) : les mêmes liens dans Figma et dans une page web, et une vidéo par parcours principal (ISM-213, epic PIL-26).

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
| [index.html](index.html) | Page web : lit les deux JSON et les images de `screens/` ; le bouton Retour du navigateur revient à l'écran précédent |
| [screens/](screens/) | Les 75 planches exportées de la page 60, à l'échelle 1, nommées d'après leur nœud |
| [walkthrough.json](walkthrough.json) | Script des 6 vidéos : étapes, cibles cliquées, bulles d'aide |
| [videos/](videos/) | Les 6 vidéos, 1920 × 1080, 30 images/s |

## 5. Mettre à jour

1. Corriger la planche dans les pages 10 à 50, puis recopier l'écran dans la page 60 (même nom, même place).
2. Modifier `links.json`, recâbler la page 60 et relire les zones dans `hotspots.json`.
3. Réexporter les planches modifiées dans `screens/`, puis réenregistrer les vidéos concernées.

Le câblage, la relecture des zones et l'enregistrement des vidéos passent par l'outillage personnel de Benoît, non versionné ; les JSON suffisent à les refaire avec un autre outil. Vérifié le 2026-12-22 : 220 liens et 2 délais identiques dans Figma, `links.json` et `hotspots.json`, chaque lien mène au bon écran dans la page web.

En haute fidélité (ISM-58, ISM-57), on garde les alias et `walkthrough.json` ; seuls les écrans, les nœuds et les zones changent.
