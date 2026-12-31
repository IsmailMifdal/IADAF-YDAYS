# Étude design — dossier de soutenance

Point d'entrée de l'étude design du front IADAF pour la soutenance du 2027-01-14 : démarche, livrables, sources des livrables du jury, décisions en attente et exports (ISM-172, epic PIL-26).

## 1. En bref

- **Problème** : une personne non francophone doit mener une démarche administrative française sans savoir quels documents fournir, dans quel ordre, ni où elle en est ([02 § 1](02-definition.md#1-problème)).
- **Point de départ** : deux fronts existants, sans étude design. La v1 (`d95adba`) est un prototype statique de 10 pages ; la v2 (`c0c70d8`) compte 19 pages, a ses règles dans `DESIGN.md` et obtient 23/45 à l'audit.
- **Démarche** : rétro-ingénierie des deux versions, découverte, définition, architecture de l'information, wireframes. Chaque choix entre plusieurs options passe par une matrice de décision multicritère.
- **Résultat** : 13 user stories priorisées (MoSCoW), 6 mesures de succès, 26 écrans `SCR-nn`, 5 parcours principaux, 99 planches de wireframes, dont 8 en anglais, espagnol et arabe (de droite à gauche) sur les 3 écrans du parcours principal ; un prototype cliquable de ces planches et 6 vidéos des parcours ([prototype/](prototype/README.md)) ; 57 planches, un prototype cliquable et 4 vidéos pour l'application mobile, dont l'achat du pack, hors première version ([04b](04b-app-wireframes.md)). L'application a ensuite été corrigée en 22 versions, avec des testeurs simulés : 59 parcours, 54 essais réussis sur 54 et facilité 6,0 sur 7 avant les dernières corrections, relectures de 18,5 à 21 sur 25 ; de vraies personnes doivent encore l'essayer ([04b § 6](04b-app-wireframes.md#6-étude-ux-de-lapplication)).
- **Suite** : direction artistique, design system, maquettes web et mobile, tests utilisateurs en mars 2027 (§ 6).

## 2. Étapes et livrables

Chaque étape a sa tâche Linear, son document dans ce dossier, sa PR et, quand l'étape en a un, son fichier Figma. Les liens vers un document d'une autre PR fonctionnent une fois toutes les PR de l'étude fusionnées (#268, #226, #262, #267, #269, #270, puis #286, qui contient #271, #272, #278, #282, #283 et #284, et enfin #289).

| Étape | Tâche | Document | Figma (équipe « IADAF ») | PR |
|---|---|---|---|---|
| Espace de travail | ISM-166 | [`README.md`](README.md) | [IADAF — Readme](https://www.figma.com/design/GSrh9NduHp7PrcojEK99hL) | #226 |
| Rétro-ingénierie v2 | ISM-167 | [`00-as-built-v2.md`](00-as-built-v2.md) | [IADAF — v2 as built](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH) | #256 (fusionnée dans `dev_v1`), #268 (vers `DEV`) |
| Rétro-ingénierie v1, écarts avec v2 | ISM-168 | [`00-as-built-v1.md`](00-as-built-v1.md) | [IADAF — v1 as built](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK) | #262 |
| Découverte | ISM-169 | [`01-discovery.md`](01-discovery.md) | [IADAF — 01 Discovery](https://www.figma.com/design/YyDp4OdsKb438SUWyC2jQ4) | #267 |
| Définition | ISM-170 | [`02-definition.md`](02-definition.md) | — | #269 |
| Architecture de l'information | ISM-171 | [`03-information-architecture.md`](03-information-architecture.md) | — (diagrammes Mermaid dans le document) | #270 |
| Wireframes basse fidélité | ISM-171 | [`04-wireframes.md`](04-wireframes.md) | [IADAF — 04 Wireframes](https://www.figma.com/design/8ywDkkqBVp7FgEfeAVC1ko) | #271 |
| Dossier de soutenance | ISM-172 | ce fichier | [IADAF — Readme](https://www.figma.com/design/GSrh9NduHp7PrcojEK99hL), page « Index » | #272 |
| Prototype cliquable des wireframes, vidéos des parcours | ISM-213 | [`prototype/README.md`](prototype/README.md) | [IADAF — 04 Wireframes](https://www.figma.com/design/8ywDkkqBVp7FgEfeAVC1ko), page « 60 Prototype » | #278 |
| Architecture de l'application mobile | ISM-214 | [`03b-app-information-architecture.md`](03b-app-information-architecture.md) | — (diagrammes Mermaid dans le document) | #282 |
| Wireframes de l'application mobile | ISM-216 | [`04b-app-wireframes.md`](04b-app-wireframes.md) | [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp), page « 50_work » | #283 |
| Prototype cliquable de l'application mobile, vidéos des parcours | ISM-217 | [`prototype/README.md` § 6](prototype/README.md#6-application-mobile) | [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp), page « 60 Prototype » | #284 |
| Corrections des maquettes, des prototypes et des vidéos après contrôle qualité | ISM-218 | [`03`](03-information-architecture.md), [`03b`](03b-app-information-architecture.md), [`04`](04-wireframes.md), [`04b`](04b-app-wireframes.md), [`prototype/README.md`](prototype/README.md) | fichiers du site et de l'application | #286 |
| Étude UX de l'application, mots simples et 7e document reportés sur le site | ISM-220 | [`04b` § 6](04b-app-wireframes.md#6-étude-ux-de-lapplication), [`04` § 1.1](04-wireframes.md#11-mots-de-linterface) | [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp?node-id=89-2), page « 62 Prototype — version 22 » ; [IADAF — 04 Wireframes](https://www.figma.com/design/8ywDkkqBVp7FgEfeAVC1ko) | #289 |

Les fichiers [Foundations](https://www.figma.com/design/peRlgu6zFOejjx3xmGaLkU) et [Components](https://www.figma.com/design/M3wn8y4MLjF8qBTFv10v97) portent les jetons et composants relevés en v1 et v2. Les fichiers [Web](https://www.figma.com/design/LoxYp2rwuHqQrjvPnVrPPM) et [Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp) recevront les maquettes haute fidélité après la soutenance ; Mobile contient déjà les wireframes de l'application.

Les fichiers Figma ne sont ouverts qu'aux membres de l'équipe « IADAF » : le jury lit les documents et les exports du § 5.

## 3. Livrables du jury et leurs sources

Le dossier de soutenance d'Ismail (« IADAF — Dossier de soutenance (janvier 2027) ») porte les 11 livrables du jury (PIL-40). Cinq s'appuient sur l'étude design :

| Livrable du jury | Dossier | Source dans l'étude design |
|---|---|---|
| Questionnaire et réponses | § 5 | Hors étude design : questionnaire usagers du pôle Marketing (ISM-175), en [français](https://docs.google.com/forms/d/e/1FAIpQLSdi6iV5qWReOox6eNO1fytXIFaiV65vnnZpRNDXPsAsmSQlpA/viewform), [anglais](https://docs.google.com/forms/d/e/1FAIpQLScTGYC6Txs9jtqGym3WTHLEtc7k8tj7ba1LrQliD2mK6k7vLQ/viewform) et [espagnol](https://docs.google.com/forms/d/e/1FAIpQLSdhI1cILe2IFdSLdNGfznDD9iIsw-QJO6iewJ0ossOLNCLqpw/viewform) ; pas de version arabe. Les réponses appartiennent au pôle Marketing et restent à exploiter. Elles vérifient en partie les hypothèses de l'étude ([01 § 1.3](01-discovery.md#13-scène-dusage--hypothèses-à-confirmer-par-ism-175-et-les-tests-de-mars), Q1 : [01 § 6](01-discovery.md#6-questions-ouvertes), [02 § 8](02-definition.md#8-questions-ouvertes)) : langue, niveau de français écrit, préférence site ou application ; l'appareil réel, les sessions interrompues et le stress restent aux tests de mars. |
| Fonctionnalités prioritaires (MoSCoW) | § 6 | User stories US-1 à US-13 : [02 § 5](02-definition.md#5-user-stories-moscow) ; règle de priorité : [02 annexe A](02-definition.md#annexe-a-décisions-mcda-2026-12-18) ; mesures de succès : [02 § 6](02-definition.md#6-mesures-de-succès). |
| Cahier des charges fonctionnel | § 7 | Cas d'utilisation : [03 § 2](03-information-architecture.md#2-cas-dutilisation), qui remplace les cas provisoires de [02 § 4](02-definition.md#4-cas-dutilisation) ; écrans : [03 § 4](03-information-architecture.md#4-plan-des-écrans) ; parcours : [03 § 6](03-information-architecture.md#6-parcours-principaux) ; écrans et états : [04 § 3](04-wireframes.md#3-écrans-et-états). |
| Tableau Kanban | § 9 | Vue Linear « Kanban soutenance » : tâches ISM-166 à ISM-172, une par étape (ISM-171 couvre l'architecture et les wireframes). |
| Diagramme de Gantt | § 11 | Vue Linear « Gantt soutenance » : jalon « Soutenance Ydays — 14 janvier », échéances du [README](README.md#étapes-et-livrables). |

## 4. Décisions en attente

| ID | Sujet | État | Source |
|---|---|---|---|
| Q3 | Registre : vouvoiement | provisoire : accord de principe d'Ismail, à confirmer après le questionnaire | [03 annexe A.1](03-information-architecture.md#a1-q3-registre) |
| Q4 | Audio : bouton « Écouter », synthèse vocale du navigateur | provisoire : accord de principe d'Ismail, à confirmer après le questionnaire | [03 annexe A.2](03-information-architecture.md#a2-q4-audio) |
| Q10 | Prix : dossier gratuit, le pack ajoute la pré-vérification par IA et l'assistant sans limite | provisoire : à trancher avec le marketing (ISM-90) | [03 annexe A.6](03-information-architecture.md#a6-prix) |
| Q2 | Écrans de l'accompagnant et de l'administrateur | ouverte | [03 § 9](03-information-architecture.md#9-questions-ouvertes) |
| Q6 | Porteur des constats « Front » | ouverte | [03 § 9](03-information-architecture.md#9-questions-ouvertes) |
| Q9 | Consentement du bénéficiaire avant que l'accompagnant voie son dossier (RGPD) | ouverte | [03 § 9](03-information-architecture.md#9-questions-ouvertes) |
| Q13 | Application : lecture des pièces par l'IA ; registre RGPD, AIPD et, si l'OCR est chez un fournisseur, DPA avec hébergement UE | ouverte, préalable au codage | [03b § 8](03b-app-information-architecture.md#8-questions-ouvertes) |
| Q14 | Application : notifications ; jeton de l'appareil et destinataires (Apple, Google) à inscrire au registre RGPD | ouverte, préalable au codage | [03b § 8](03b-app-information-architecture.md#8-questions-ouvertes) |

L'étude UX de l'application ajoute quatre questions, à trancher par l'équipe avant la publication de l'application ([04b § 6.6](04b-app-wireframes.md#66-questions-ouvertes)) : durée de conservation des données, destinataires, éditeur, fournisseur de l'assistant. Elle demande aussi si l'application doit permettre de contester un contrôle (M6).

Q1, Q5 et Q7 sont portées par les étapes suivantes ([02 § 8](02-definition.md#8-questions-ouvertes)). Ismail a tranché le 2026-12-25 Q11 (pas d'achat dans l'application en première version, le pack s'achète sur le site) et Q12 (application en Flutter). Les autres décisions sont validées par Benoît ; Ismail a approuvé en revue de PR les documents qui les portent. Q3, Q4 et Q10 restent provisoires.

La validation des wireframes par un parcours sans aide reste à faire, pour le site ([04 § 6](04-wireframes.md#6-validation)) et pour l'application ([04b § 5](04b-app-wireframes.md#5-validation)).

## 5. Exports

Captures des planches Figma, sans donnée réelle.

| Fichier | Contenu | Planche Figma |
|---|---|---|
| [`exports/v1-plan-du-site.png`](exports/v1-plan-du-site.png) | Plan du site de la v1 | [v1 as built, 00 Sitemap](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=24-2) |
| [`exports/v1-parcours.png`](exports/v1-parcours.png) | Parcours par profil de la v1 | [v1 as built, 01 Flows](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=24-91) |
| [`exports/v2-plan-du-site.png`](exports/v2-plan-du-site.png) | Plan du site de la v2 | [v2 as built, 00 Sitemap](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=19-2) |
| [`exports/v2-parcours.png`](exports/v2-parcours.png) | Parcours par profil de la v2 | [v2 as built, 01 Flows](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=92-2) |
| [`wireframes/`](wireframes/) | 29 images : une par écran (26) et 3 de variantes de langue | [IADAF — 04 Wireframes](https://www.figma.com/design/8ywDkkqBVp7FgEfeAVC1ko) |
| [`prototype/app/videos/`](prototype/app/videos/) | 4 vidéos de l'application mobile : premier lancement, rappel et photo d'une pièce, usager connecté, achat du pack (hors première version) ; premier jet, avec les anciens mots | [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp), page « 60 Prototype » |
| [`wireframes/app/`](wireframes/app/) | 18 images : 57 planches de l'application mobile, dont 4 hors première version (SCR-04 et SCR-05, achat du pack) ; premier jet, avec les anciens mots | [IADAF — Mobile](https://www.figma.com/design/5IKxh0DfIGjinElYLK3TRp), page « 50_work » |
| [`prototype/videos/`](prototype/videos/) | 6 vidéos des parcours, de 38 à 83 s, calculées à partir des planches du prototype ; elles montrent encore les 6 documents et les mots d'avant le 2026-12-31 | [IADAF — 04 Wireframes](https://www.figma.com/design/8ywDkkqBVp7FgEfeAVC1ko), page « 60 Prototype » |

Le plan des écrans et les parcours de la version suivante sont des diagrammes Mermaid, lisibles directement dans [03 § 4](03-information-architecture.md#4-plan-des-écrans) et [03 § 6](03-information-architecture.md#6-parcours-principaux).

## 6. Après la soutenance

| Étape | Tâche |
|---|---|
| Direction artistique | à créer sous PIL-26 |
| Design system, dont la bibliothèque de composants (après la direction artistique) | ISM-56 |
| Maquettes haute fidélité web, puis mobile | ISM-58, ISM-57 |
| Prototype haute fidélité (reprend les liens et les vidéos d'ISM-213 et d'ISM-217), tests utilisateurs (M1, M2), passage aux développeurs, contrôle qualité design, mesure (M3 à M6) | à créer sous PIL-26 |
