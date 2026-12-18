# Étude design — étape 2 : définition

Problème, principe directeur, profils, user stories priorisées (MoSCoW), mesures de succès et hors périmètre du front IADAF (ISM-170, epic PIL-26).

Entrées : [01-discovery.md](01-discovery.md), [00-as-built-v1.md](00-as-built-v1.md), [00-as-built-v2.md](00-as-built-v2.md), [ADR-0001](../architecture/decisions/0001-adopt-proportional-clean-architecture.md), [ORGANISATION.md](../equipe/ORGANISATION.md).

## 1. Problème

- Une personne non francophone doit mener une démarche administrative française sans savoir quels documents fournir, dans quel ordre, ni où elle en est.
- Le front v2 (`c0c70d8`) obtient 23/45 à l'audit : l'avancement des dossiers est affiché (`/dashboard`, `/myFolders`), mais aucune étape suivante n'est proposée ; il n'a pas d'écrans pour l'accompagnant ni l'administrateur ; des textes restent en français seulement et l'arabe s'affiche dans la mauvaise police (constats 7, 15, 16 de 01-discovery).

## 2. Principes

| Rang | Principe |
|---|---|
| **Directeur** | **L'usager sait à tout moment où il en est et quelle est l'étape suivante, dans sa langue.** |
| Secondaire 1 | Chaque texte se comprend dès la première lecture. |
| Secondaire 2 | Les règles décident, l'IA explique (ADR-0001). |

Choix par matrice MCDA (annexe A), validé par Benoît (porteur de l'étude) le 2026-12-18 ; l'approbation d'Ismail passe par la revue du PR.

## 3. Profils

Langues de l'interface : FR, EN, ES, AR (RTL). Hypothèses à confirmer par le questionnaire ISM-175 et les tests de mars (Q1).

| Profil | Besoin principal | Présent en v2 |
|---|---|---|
| Usager non francophone | Savoir quoi fournir et suivre son dossier dans sa langue | Oui |
| Accompagnant (association) | Suivre plusieurs bénéficiaires | Non |
| Back-office / administrateur | Gérer les contenus, lire la qualité de l'IA et les statistiques | Non |
| Visiteur / acheteur | Comprendre l'offre, choisir et payer un pack | Oui |

## 4. Cas d'utilisation

Sur `DEV`, aucun diagramme de cas d'utilisation (seulement ADR-0001 et des diagrammes de composants). Les cas de compte existent dans les fichiers de la PR #196 (ISM-107, `01a-use-case-account.md` fermée lors du passage à `DEV`, non fusionnée) : les stories de compte y renvoient. Les autres renvoient à des cas provisoires `P<n>`, à modéliser en UML (Q8).

| UC | Nom | Acteur | Statut |
|---|---|---|---|
| P1 | Comprendre une démarche | Visiteur | provisoire |
| P2 | Obtenir sa liste de documents | Usager | provisoire |
| P3 | Suivre son dossier | Usager | provisoire |
| P4 | Déposer et pré-vérifier un document | Usager | provisoire |
| P5 | Interroger l'assistant | Usager | provisoire |
| P6 | Changer de langue | Tous | provisoire |
| P7 | Acheter un pack | Acheteur | provisoire |
| UC1–UC3 | Créer un compte, se connecter | Visiteur | ISM-107 |
| UC7 | Effacer son compte | Usager | ISM-107 |
| P9 | Exporter ses données | Usager | provisoire |
| P10 | Suivre plusieurs bénéficiaires | Accompagnant | provisoire |
| P11 | Consulter statistiques et qualité de l'IA | Administrateur | provisoire |
| P12 | Gérer les contenus des démarches | Administrateur | provisoire |
| P13 | Régler ses rappels d'échéance | Usager | provisoire |

## 5. User stories (MoSCoW)

Règle : parcours usager en Must, accompagnant / pack / rappels en Should, administration en Could (annexe A).
Colonne « Constats » : numéros des constats de 01-discovery.

| ID | Story | UC | Constats | Priorité |
|---|---|---|---|---|
| US-1 | En tant que visiteur, je veux comprendre une démarche en étapes numérotées, afin de savoir si IADAF m'aide avant de créer un compte. | P1 | benchmark (étapes, lecture sans compte) | Must |
| US-2 | En tant qu'usager, je veux répondre à quelques questions et obtenir la liste exacte de mes documents, afin de ne rien oublier. | P2 | benchmark (questions conditionnelles), 16 | Must |
| US-3 | En tant qu'usager, je veux voir l'étape où j'en suis et la suivante, afin de savoir quoi faire ensuite. | P3 | benchmark (« Et après ? ») | Must |
| US-4 | En tant qu'usager, je veux déposer un document et savoir s'il est recevable, afin de corriger avant l'envoi. | P4 | 12, 18, RGPD (as-built v2 : pièces sensibles) | Must |
| US-5 | En tant qu'usager, je veux poser une question dans ma langue et recevoir une réponse fondée sur les règles, afin de comprendre sans intermédiaire. | P5 | 14 | Must |
| US-6 | En tant qu'usager, je veux utiliser tout le service dans ma langue, sens de lecture compris, afin de ne buter sur aucun texte. | P6 | 7, 15, 16 | Must |
| US-7 | En tant que visiteur, je veux créer un compte et me connecter simplement, afin de retrouver mon dossier. | UC1–UC3 | as-built v2 (routes d'authentification), 18 | Must |
| US-8 | En tant qu'usager, je veux exporter ou effacer mes données, afin de garder la maîtrise de mes informations. | P9, UC7 | 9, 15 | Must |
| US-9 | En tant qu'acheteur, je veux choisir un pack et savoir si mon paiement a réussi, afin de commencer sans doute. | P7 | 6 (corrigé à part, #257) | Should |
| US-10 | En tant qu'accompagnant, je veux voir l'avancement de chacun de mes bénéficiaires, afin d'aider celui qui bloque. | P10 | profil absent en v2 | Should |
| US-11 | En tant qu'usager, je veux choisir quand être rappelé avant une échéance, afin de ne pas perdre mon dossier. | P13 | ORGANISATION (rappels) | Should |
| US-12 | En tant qu'administrateur, je veux lire le taux de contrôles contestés, afin de suivre la qualité de l'IA. | P11 | profil absent en v2 | Could |
| US-13 | En tant qu'administrateur, je veux mettre à jour le contenu d'une démarche dans les 4 langues, afin de garder les guides exacts. | P12 | 16 | Could |

Won't cette année : écrans propres au mobile (étape mobile ISM-57, après la soutenance).

## 6. Mesures de succès

Validées le 2026-12-18. Relues à l'étape 12.

| # | Mesure | Cible | Lecture | Lecteur | Date |
|---|---|---|---|---|---|
| M1 | Réussite des tâches principales (US-1 à US-3) | ≥ 80 % | 20 tests utilisateurs | Benoît, pôle Marketing | 2027-03 |
| M2 | Temps pour obtenir sa liste de documents (US-2) | ≤ 3 min, **provisoire** : recalé après les 5 premiers tests | Chronomètre pendant les tests | Benoît | 2027-03 |
| M3 | Score accessibilité Lighthouse, chaque page, 4 langues | ≥ 90 | Audit d'accessibilité | Benoît | 2027-04 |
| M4 | Libellés non traduits, 4 langues | 0 | Relecture de chaque page en ar/en/es, comparaison des clés des dictionnaires, relecture des contenus de packs | Benoît | 2027-04 |
| M5 | Dossiers complétés | 30 | Back-office (US-12) ; sans lui, requête en base | Ismail | 2027-06 |
| M6 | Contrôles contestés | < 10 % | Back-office (US-12) ; sans lui, requête en base | Ismail | 2027-06 |

Sources des seuils : M3, M5, M6 dans `ORGANISATION.md` ; M4 constats 15, 16 et benchmark ; M1 et M2 estimations, recalées après les tests de mars.

## 7. Hors périmètre de l'étape

- Design system et maquettes haute fidélité : ISM-56, ISM-58 (étapes 6 et 7).
- Toute modification du code `front/`.

## 8. Questions ouvertes

Q3, Q4 étaient attribuées à ISM-170 par 01-discovery : reportées, faute de décision d'Ismail.

| ID | Question | Porteur | Étape |
|---|---|---|---|
| Q1 | Scène d'usage réelle ; refaire le benchmark à 390 px | Marketing, Benoît | étape 9 (tests de mars, ISM-175) |
| Q2 | Périmètre des écrans accompagnant et admin au-delà de US-10, US-12, US-13 | Ismail | ISM-171 (étape 3) |
| Q3 | Tutoiement ou vouvoiement (constat 17, reporté d'ISM-170) | Ismail | ISM-171 (étape 3) |
| Q4 | Lecture audio (reporté d'ISM-170) | Ismail | ISM-171 (étape 3) |
| Q5 | Règles de `DESIGN.md` → jetons ; emojis remplacés par des icônes (constat 18) | Benoît | ISM-56 (étape 6) |
| Q6 | Qui porte les constats Front sans tâche 9, 15, 22 | Kylian, Ismail | ISM-171 (étape 3) |
| Q7 | Mesures ar/en/es, lecteur d'écran, deux points v1 | Benoît | audit d'avril, ISM-209 |
| Q8 | Modéliser en UML les cas provisoires P1–P7, P9–P13 | Benoît, Ismail | ISM-171 (étape 3) |

## 9. Bilan des suivis

| Liste | Nombre | Détail |
|---|---|---|
| Questions ouvertes | 8 | Q1–Q7 reprises de 01-discovery, Q8 nouvelle |
| User stories | 13 | 8 Must, 3 Should, 2 Could |
| Won't cette année | 1 | écrans mobiles (§ 5) |
| Hors périmètre | 2 | § 7 |
| Tâches déjà ouvertes | 6 | ISM-204..209 (constats 6, 7, 13, 14, 16, 19 ; Q7) |
| Constats sans tâche | 3 | 9, 15, 22 : rattachés à Q6 |

## Annexe A. Décisions MCDA (2026-12-18)

Notes 0–5 × poids, total /500.

**Principe directeur.** A orientation (retenu), B compréhension, C « les règles décident ».

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Aide à trancher les conflits | 25 | 5 | 4 | 3 |
| Lien avec 01-discovery | 20 | 5 | 4 | 2 |
| Mesurable à l'étape 12 | 20 | 4 | 4 | 3 |
| Cohérence ADR-0001 / ORGANISATION | 15 | 4 | 3 | 5 |
| Couvre les 4 profils | 10 | 4 | 3 | 2 |
| Court et mémorisable | 10 | 4 | 5 | 4 |
| **Total** | 100 | **445** | 385 | 310 |

Sensibilité : poids « cohérence ADR » 15 → 30 (autres × 70/85) : A 437, B 370, C 344. Bascule A/B si la note de A sur « conflits » descend à 2,6 (445 − 25 × (5 − x) = 385). Secours : B, second, déjà repris comme principe secondaire 1.

**Règle MoSCoW.** A parcours usager en Must (retenu), B existant v2 en Must, C tout l'objectif annuel en Must.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Fidèle à l'objectif annuel | 25 | 5 | 2 | 4 |
| Faisable d'ici juin | 20 | 4 | 5 | 1 |
| Couvre les Must de 01-discovery | 20 | 5 | 3 | 4 |
| Lisible pour le jury | 15 | 4 | 3 | 3 |
| RGPD | 10 | 5 | 3 | 4 |
| Traite accompagnant et admin | 10 | 3 | 1 | 5 |
| **Total** | 100 | **445** | 295 | 335 |

Sensibilité : poids « faisable » 20 → 40 (autres × 60/80) : A 434, B 346, C 276. Bascule A/C si la note de A sur « faisable » descend à 0,5 (445 − 20 × (4 − x) = 335). Secours : C, si Ismail exige l'accompagnant dès cette année.
