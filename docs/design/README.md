# Étude design du front IADAF

Ce dossier regroupe l'étude et la conception du front IADAF (epic PIL-26). Les dessins sont dans l'équipe Figma « IADAF », les décisions dans ce dépôt.

Pour la soutenance du 2027-01-14, commencer par [`05-defence-file.md`](05-defence-file.md).

## Objectif

- Documenter les deux versions existantes du front (rétro-ingénierie).
- Mener l'étude design de la version suivante, étape par étape.
- Livrer un dossier d'étude complet pour la soutenance du 2027-01-14.

## Versions étudiées

| Version | Source | Contenu |
|---|---|---|
| v1 | commit `d95adba` (« prototype front finished », 2026-03-25) | premier prototype, 10 pages, Next.js 16.0, Tailwind 4, classes utilitaires et palette par défaut, sans jetons |
| v2 | commit `c0c70d8` (`dev_v1`, 2026-11-12) | 19 pages, Next.js 16.4, Tailwind 4, jetons et primitives décrits dans [`DESIGN.md`](../../DESIGN.md) (`tokens.ts`, `globals.css`) |

## Profils couverts

- Usager non francophone (langues FR, EN, ES, AR ; l'arabe s'affiche de droite à gauche).
- Accompagnant.
- Back-office et administrateur.
- Visiteur et acheteur.

## Espace Figma

Équipe « IADAF », forfait Éducation. Tous les membres sont éditeurs, Ismail est administrateur.

| Dossier | Fichier | Rôle |
|---|---|---|
| `00_readme` | [IADAF — Readme](https://www.figma.com/design/GSrh9NduHp7PrcojEK99hL) | index de l'étude, règles, liens vers ce dépôt |
| `01_foundations` | [IADAF — Foundations](https://www.figma.com/design/peRlgu6zFOejjx3xmGaLkU) | jetons de v1 et v2, puis les nouveaux jetons |
| `10_components` | [IADAF — Components](https://www.figma.com/design/M3wn8y4MLjF8qBTFv10v97) | inventaire des composants, puis la nouvelle bibliothèque |
| `20_surfaces` | [IADAF — Web](https://www.figma.com/design/LoxYp2rwuHqQrjvPnVrPPM), [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp) | maquettes de la version suivante |
| `30_as-built` | [IADAF — v1 as built](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK), [IADAF — v2 as built](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH) | écrans, parcours et plan du site des versions existantes |
| `50_work` | — | fichiers de travail d'une étape avant validation |
| `90_archive` | — | fichiers abandonnés ou remplacés |

Pour modifier un fichier, chaque membre doit faire vérifier son statut étudiant par Figma (adresse e-mail de l'école). Sans cette vérification, le fichier reste en lecture seule. L'accès passe par l'équipe Figma : les fichiers ne sont pas partagés par lien public.

## Étapes et livrables

| Tâche | Étape | Livrable dans ce dossier | Échéance |
|---|---|---|---|
| ISM-166 | Espace de travail | ce fichier | 2026-12-13 |
| ISM-167 | Rétro-ingénierie v2 | [`00-as-built-v2.md`](00-as-built-v2.md) | 2026-12-20 |
| ISM-168 | Rétro-ingénierie v1 et écarts avec v2 | [`00-as-built-v1.md`](00-as-built-v1.md) | 2026-12-27 |
| ISM-169 | Découverte (audit, benchmark, questionnaire) | `01-discovery.md` | 2026-12-31 |
| ISM-170 | Définition (personas, MoSCoW, mesures de succès) | `02-definition.md` | 2027-01-03 |
| ISM-171 | Architecture de l'information et wireframes | `03-information-architecture.md`, `04-wireframes.md` | 2027-01-10 |
| ISM-172 | Dossier de soutenance | [`05-defence-file.md`](05-defence-file.md), `exports/` | 2027-01-13 |

Après la soutenance : direction artistique, design system (ISM-56), maquettes web (ISM-58) et mobile (ISM-57), prototype, tests, passage aux développeurs, contrôle qualité design, mesure.

## Règles

- Une étape, une tâche Linear, une PR vers `dev_v1`. L'étape suivante commence après validation.
- Une étape est dessinée dans `50_work`, puis passe dans le dossier de référence une fois validée.
- Chaque choix entre plusieurs options passe par une matrice de décision multicritère.
- Les captures utilisent les comptes de démonstration uniquement, jamais de données réelles.
- Chaque écran qui affiche des données personnelles a sa section RGPD.
- Langue : voir [CONTRIBUTING § 9](../../CONTRIBUTING.md#9-writing-code).
