# Étude design — étape 2 : définition

Problème, principe directeur, profils, user stories priorisées (MoSCoW), mesures de succès et hors périmètre du front IADAF (ISM-170, epic PIL-26).

Entrées : [01-discovery.md](01-discovery.md), [00-as-built-v1.md](00-as-built-v1.md), [00-as-built-v2.md](00-as-built-v2.md), [ADR-0001](../architecture/decisions/0001-adopt-proportional-clean-architecture.md), [ORGANISATION.md](../equipe/ORGANISATION.md).

## 1. Problème

- Une personne non francophone doit mener une démarche administrative française sans savoir quels documents fournir, dans quel ordre, ni où elle en est.
- Le front v2 (`c0c70d8`) obtient 23/45 à l'audit ; il n'a ni parcours guidé visible de bout en bout, ni écrans pour l'accompagnant et l'administrateur, et plusieurs textes restent non traduits (constats 7, 16 de 01-discovery).

## 2. Principes

| Rang | Principe |
|---|---|
| **Directeur** | **L'usager sait à tout moment où il en est et quelle est l'étape suivante, dans sa langue.** |
| Secondaire 1 | Compris dès la première lecture, dans sa langue. |
| Secondaire 2 | Les règles décident, l'IA explique (ADR-0001). |

Choix validé par le propriétaire le 2026-12-18 : matrice MCDA, A 445/500, B 385, C 310. Secours : C.

## 3. Profils

Langues de l'interface : FR, EN, ES, AR (RTL). Hypothèses à confirmer par le questionnaire ISM-175 et les tests de mars (Q1).

| Profil | Besoin principal | Présent en v2 |
|---|---|---|
| Usager non francophone | Savoir quoi fournir et suivre son dossier dans sa langue | Oui |
| Accompagnant (association) | Suivre plusieurs bénéficiaires | Non |
| Back-office / administrateur | Gérer les contenus, lire la qualité de l'IA et les statistiques | Non |
| Visiteur / acheteur | Comprendre l'offre, choisir et payer un pack | Oui |

## 4. Cas d'utilisation provisoires

Le dépôt ne contient aucun diagramme de cas d'utilisation (seulement ADR-0001 et des diagrammes de composants). Les stories renvoient donc à des cas d'utilisation provisoires `P<n>`, à modéliser en UML avant ISM-171 (Q8).

| UC | Nom | Acteur |
|---|---|---|
| P1 | Comprendre une démarche | Visiteur |
| P2 | Obtenir sa liste de documents | Usager |
| P3 | Suivre son dossier | Usager |
| P4 | Déposer et pré-vérifier un document | Usager |
| P5 | Interroger l'assistant | Usager |
| P6 | Changer de langue | Tous |
| P7 | Acheter un pack | Acheteur |
| P8 | Créer un compte et se connecter | Usager |
| P9 | Exporter ou supprimer ses données | Usager |
| P10 | Suivre plusieurs bénéficiaires | Accompagnant |
| P11 | Consulter statistiques et qualité de l'IA | Administrateur |
| P12 | Gérer les contenus des démarches | Administrateur |
| P13 | Recevoir un rappel | Usager |

## 5. User stories (MoSCoW)

Règle validée le 2026-12-18 : parcours usager en Must, accompagnant / pack / rappels en Should, administration en Could (MCDA A 445/500, C 335, B 295 ; secours : C).
Colonne « Constats » : numéros des constats de 01-discovery.

| ID | Story | UC | Constats | Priorité |
|---|---|---|---|---|
| US-1 | En tant que visiteur, je veux comprendre une démarche en étapes numérotées, afin de savoir si IADAF m'aide avant de créer un compte. | P1 | benchmark (étapes, lecture sans compte) | Must |
| US-2 | En tant qu'usager, je veux répondre à quelques questions et obtenir la liste exacte de mes documents, afin de ne rien oublier. | P2 | benchmark (questions conditionnelles), 16 | Must |
| US-3 | En tant qu'usager, je veux voir l'étape où j'en suis et la suivante, afin de savoir quoi faire ensuite. | P3 | benchmark (« Et après ? »), 13 | Must |
| US-4 | En tant qu'usager, je veux déposer un document et savoir s'il est recevable, afin de corriger avant l'envoi. | P4 | 12, GDPR v2 (pièces sensibles) | Must |
| US-5 | En tant qu'usager, je veux poser une question dans ma langue et recevoir une réponse fondée sur les règles, afin de comprendre sans intermédiaire. | P5 | 14 | Must |
| US-6 | En tant qu'usager, je veux utiliser tout le service dans ma langue, sens de lecture compris, afin de ne buter sur aucun texte. | P6 | 7, 16, 17 | Must |
| US-7 | En tant qu'usager, je veux créer un compte et me connecter simplement, afin de retrouver mon dossier. | P8 | 8, 10, 11 | Must |
| US-8 | En tant qu'usager, je veux exporter ou supprimer mes données, afin de garder la maîtrise de mes informations. | P9 | 9, 15 | Must |
| US-9 | En tant qu'acheteur, je veux choisir un pack et savoir si mon paiement a réussi, afin de commencer sans doute. | P7 | 6 | Should |
| US-10 | En tant qu'accompagnant, je veux voir l'avancement de chacun de mes bénéficiaires, afin d'aider celui qui bloque. | P10 | profil absent en v2 | Should |
| US-11 | En tant qu'usager, je veux recevoir un rappel avant une échéance, afin de ne pas perdre mon dossier. | P13 | ORGANISATION (rappels) | Should |
| US-12 | En tant qu'administrateur, je veux lire le taux de contrôles contestés, afin de suivre la qualité de l'IA. | P11 | profil absent en v2 | Could |
| US-13 | En tant qu'administrateur, je veux mettre à jour le contenu d'une démarche dans les 4 langues, afin de garder les guides exacts. | P12 | 16 | Could |

Won't (cette année) : voir § 7.

## 6. Mesures de succès

Validées le 2026-12-18. Relues à l'étape 12.

| # | Mesure | Cible | Lecture | Lecteur | Date |
|---|---|---|---|---|---|
| M1 | Réussite des tâches principales (US-1 à US-3) | ≥ 80 % | 20 tests utilisateurs | Benoît, pôle Marketing | 2027-03 |
| M2 | Temps pour obtenir sa liste de documents (US-2) | ≤ 3 min, **provisoire** : recalé après les 5 premiers tests | Chronomètre pendant les tests | Benoît | 2027-03 |
| M3 | Score accessibilité Lighthouse, chaque page, 4 langues | ≥ 90 | Audit d'accessibilité | Benoît | 2027-04 |
| M4 | Libellés non traduits, 4 langues | 0 | Même audit | Benoît | 2027-04 |
| M5 | Dossiers complétés | 30 | Analytics | Ismail | 2027-07 |
| M6 | Contrôles contestés | < 10 % | Back-office (US-12) ; sans lui, requête en base | Ismail | 2027-07 |

Sources des seuils : M3, M5, M6 dans `ORGANISATION.md` ; M1 repère courant des tests d'utilisabilité ; M4 constat 16 et benchmark ; M2 estimation.

## 7. Hors périmètre

- Écrans propres au mobile (React Native) : étape mobile ISM-57, après la soutenance.
- Lecture audio des textes : en attente de Q4.
- Design system et maquettes haute fidélité : ISM-56, ISM-58.
- Toute modification du code `front/`.

## 8. Questions ouvertes

| ID | Question | Porteur | Étape |
|---|---|---|---|
| Q1 | Scène d'usage réelle (questionnaire, tests) | Marketing | ISM-175, tests de mars |
| Q2 | Périmètre des écrans accompagnant et admin au-delà de US-10, US-12, US-13 | Ismail | ISM-171 |
| Q3 | Tutoiement ou vouvoiement | Ismail | avant ISM-171 |
| Q4 | Lecture audio | Ismail | avant ISM-171 |
| Q5 | Règles de `DESIGN.md` → tokens | Benoît | ISM-56 |
| Q6 | Qui porte les constats Front 6, 7, 9, 13–16, 19, 22 | Kylian, Ismail | ISM-171 |
| Q7 | Mesures ar/en/es, lecteur d'écran, deux points v1 | Benoît | audit d'avril, ISM-209 |
| Q8 | Modéliser les cas d'utilisation P1–P13 en UML | Benoît, Ismail | avant ISM-171 |

## 9. Bilan des suivis

| Liste | Nombre | Détail |
|---|---|---|
| Questions ouvertes | 8 | Q1–Q7 reprises de 01-discovery, Q8 nouvelle |
| User stories | 13 | 8 Must, 3 Should, 2 Could |
| Hors périmètre | 4 | § 7 |
| Tâches déjà ouvertes | 6 | ISM-204..209 (constats 6, 7, 13, erreur du chat, 19, Q7) |
| Constats sans tâche | 5 | 9, 14, 15, 16, 22 : rattachés à Q6 |
