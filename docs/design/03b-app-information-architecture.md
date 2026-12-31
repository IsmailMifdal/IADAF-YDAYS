# Étude design — étape 3 bis : architecture de l'information de l'application mobile

Périmètre, plan des écrans, navigation native et parcours propres à l'application mobile d'IADAF (ISM-214, epic PIL-26).

Entrées : [03-information-architecture.md](03-information-architecture.md) (cas d'utilisation, écrans `SCR-<nn>`, navigation A.3), [04-wireframes.md](04-wireframes.md) § 5 (écarts de l'application). Étape suivante : [04b-app-wireframes.md](04b-app-wireframes.md). Haute fidélité : ISM-57.

## 1. Décisions de l'étape

| Sujet | Décision | Statut | Matrice |
|---|---|---|---|
| Rôles dans l'application | Visiteur et usager seulement ; accompagnant et administrateur restent sur le site | validé par Benoît le 2026-12-22 | annexe B.1 |
| Achat d'un pack (UC12) | Aucun achat dans l'application en première version : le pack s'achète sur le site, avec Stripe | Q11 validée par Ismail le 2026-12-25 | annexe B.2 |
| Lecture des pièces par l'IA | A : SCR-23 montre ce que l'IA a lu, la vérification et quoi corriger ; B « Comprendre un courrier officiel » dans sa propre tâche (nouveau cas, UML d'abord) | validé par Benoît le 2026-12-22 | annexe B.4 |
| Contenu d'une notification | Discret par défaut, détail activable dans SCR-26 | validé par Benoît le 2026-12-22, poids à valider | annexe B.5 |
| Documents | Fichiers 03b et 04b, à côté de 03 et 04 | validé par Benoît le 2026-12-22 | annexe B.3 |
| Écrans et navigation | § 3 et § 4 | validé par Benoît le 2026-12-22 | — |

## 2. Cas d'utilisation servis

- Tous les cas du Visiteur et de l'Usager du § 2 de 03, sauf UC12 (acheter un pack, reste sur le site : Q11) et UC15 (désinscription, reste sur le site : aucun compte, aucun intérêt à ouvrir l'application).
- UC13 « Consulter ses achats » : SCR-26 Compte, pour les achats faits sur le site. Avec un pack, l'application affiche son statut et la pré-vérification fonctionne ; elle ne montre ni prix du pack ni bouton « Acheter ».
- P10, P11, P12 (accompagnant, administrateur) : hors application. Un compte de ces rôles qui se connecte voit SCR-59.
- Aucun cas nouveau dans cette étape (« Comprendre un courrier officiel » : ISM-215) : photographier une pièce, recevoir un rappel, se connecter par biométrie sont des moyens de P4, P13 et UC2, pas des buts.

## 3. Plan des écrans

Préfixe `SCR-5x` réservé aux écrans propres à l'application. Les autres écrans gardent leur identifiant de 03 ; leur planche d'application n'est dessinée que si l'application diffère du site à 390 px, ou si l'écran est sur un parcours principal.

### 3.1 Écrans propres à l'application

| ID | Écran | UC servis |
|---|---|---|
| SCR-51 | Premier lancement : choix de la langue | exigence transverse P6 |
| SCR-52 | Bienvenue : « Trouver ma démarche » ou « Se connecter » | P1, UC2 |
| SCR-53 | Pré-demande d'autorisation (notifications, appareil photo) | P13, P4 |
| SCR-54 | Photographier une pièce (viseur, recadrage, aperçu) | P4 |
| SCR-55 | Rappels : notification du téléphone et liste dans l'application | P13, P3 |
| SCR-56 | Connexion biométrique (activation, déverrouillage, échec) | UC2 |
| SCR-57 | Hors ligne, dossier lisible depuis la copie locale | P3 |
| SCR-58 | Mise à jour obligatoire ou facultative | tous (se rattraper) |
| SCR-59 | Rôle non pris en charge : « Utilisez le site » | P10, P11, P12 (renvoi) |

### 3.2 Écrans repris du site

**Mots affichés** : les planches du site (depuis le 2026-12-31) et la page 62 de l'application disent « document », « Ajouter », « Il manque », « À changer », « contrôle automatique » ([04 § 1.1](04-wireframes.md#11-mots-de-linterface)). Ce document garde les mots d'origine (« pièce », « déposer », « pré-vérification »). L'étude UX a ajouté des parcours et des écrans à l'application : [04b § 6](04b-app-wireframes.md#6-étude-ux-de-lapplication).

| Écran | Ce qui change dans l'application |
|---|---|
| SCR-01 Accueil | Pas de pied de page ; lien « Pages légales » en bas de l'écran, car un visiteur ne voit SCR-52 qu'au premier lancement |
| SCR-02, SCR-03, SCR-06 | En-tête natif avec retour ; réponses du questionnaire gardées sur le téléphone (règle A.5 de 03, « navigateur » devient « application ») |
| SCR-11 Connexion | Proposition de biométrie après la première connexion (SCR-56) |
| SCR-12 Inscription | « Ouvrez le lien sur ce téléphone » au lieu de « revenez dans cet onglet » |
| SCR-13, SCR-14, SCR-15 | SCR-14 et SCR-15 s'ouvrent par lien profond (§ 4.3) |
| SCR-21 Mon dossier | Barre d'onglets native ; bandeau hors ligne (SCR-57) |
| SCR-04 Pack | **Hors première version** (Q11). Contenu du pack, ce qui reste gratuit, « Acheter », « Restaurer mes achats » |
| SCR-05 Paiement | **Hors première version** (Q11). Feuille de paiement du store (écran du système), puis « Pack activé » ou « Paiement non effectué » |
| SCR-22 Dossier | Statut du pack, sans prix ; « Voir le pack » (SCR-04) hors première version |
| SCR-23 Déposer | Deux choix : « Photographier » (SCR-54) et « Choisir un fichier » ; résultat : « Ce que l'IA a lu », vérification, « La corriger » ; état « À corriger » avec quoi faire et « Contester ce contrôle » (6.3 de 03). Sans pack : « Déposée, sans pré-vérification » ; « Voir ce que le pack ajoute » et « Ajouter la pré-vérification » (SCR-04) hors première version |
| SCR-24, SCR-25 | Barre d'onglets native |
| SCR-26 Compte | Ajouts : biométrie, notifications et leur détail (masqué par défaut, § 5.3) ; pages légales ; mes achats, faits sur le site |
| SCR-07 Pages légales | Ouvertes dans une vue web intégrée |
| SCR-91, SCR-92 | SCR-92 seulement si aucune copie locale (sinon SCR-57) |

SCR-08 (désinscription) et SCR-31 à SCR-43 (rôles hors application) ne sont pas dans l'application.

### 3.3 Carte

Flèches pleines : navigation ; pointillées : erreur, refus, redirection ou lien profond.

```mermaid
flowchart LR
  subgraph Lancement
    S58[SCR-58 Mise à jour]
    S51[SCR-51 Langue] --> S52[SCR-52 Bienvenue]
  end
  S52 -->|Trouver ma démarche| S01
  S52 -->|Se connecter| S11
  subgraph Public
    S01[SCR-01 Accueil] --> S02[SCR-02 Démarches] --> S03[SCR-03 Fiche] --> S06[SCR-06 Questionnaire]
  end
  subgraph Auth
    S12[SCR-12 Inscription] -.->|lien profond| S15[SCR-15 Confirmer] --> S11[SCR-11 Connexion]
    S11 --> S13[SCR-13 Mot de passe oublié] -.->|lien profond| S14[SCR-14 Nouveau mot de passe] --> S11
    S56[SCR-56 Biométrie]
  end
  S06 -->|Enregistrer mon dossier| S12
  S11 -->|pas de compte| S12
  S11 -->|1re connexion| S56
  S11 -->|usager| S21
  S56 -->|1er dossier enregistré| S53N
  S56 -->|liste à enregistrer, dossier suivant| S22
  S56 -->|déverrouillé| S21
  S11 -.->|accompagnant, administrateur| S59[SCR-59 Utilisez le site]
  S59 -->|Se déconnecter| S52
  subgraph Usager
    S21[SCR-21 Mon dossier] --> S22[SCR-22 Dossier] --> S23[SCR-23 Déposer]
    S23 --> S53A[SCR-53 Autorisation appareil photo] --> S54[SCR-54 Photographier] --> S23
    S21 -->|Étape suivante| S23
    S21 --> S24[SCR-24 Documents]
    S21 --> S25[SCR-25 Assistant]
    S21 --> S26[SCR-26 Compte]
    S21 --> S55[SCR-55 Rappels]
    S53N[SCR-53 Autorisation notifications] -->|autoriser ou plus tard| S22
  end
  S55 -.->|tap sur la notification| S22
  S21 -->|aucun dossier| S02
  S21 -.->|sans réseau| S57[SCR-57 Hors ligne]
  S26 -->|Se déconnecter| S52
```

Au lancement, SCR-58 passe avant tout ; SCR-51 ne s'affiche qu'au premier lancement, SCR-52 au premier lancement et après une déconnexion. Ensuite l'application s'ouvre sur SCR-21 (connecté, après SCR-56 si la biométrie est active) ou sur SCR-01 (visiteur).

SCR-04 et SCR-05, hors première version, ne sont pas sur la carte.

## 4. Navigation

### 4.1 Structure

- **Visiteur** : pile d'écrans depuis SCR-01, sans onglets, comme le site ; en-tête avec langue et « Se connecter ».
- **Usager** : les 4 onglets de A.3 (Mon dossier, Documents, Assistant, Compte) en barre native en bas, visibles sauf sur les écrans ouverts par-dessus un onglet (questionnaire, SCR-23, SCR-53, SCR-54, SCR-55) et pendant la saisie dans l'assistant.
- **Rappels (SCR-55)** : ouverts depuis une icône de cloche dans l'en-tête de SCR-21, avec le nombre de rappels non lus ; pas de cinquième onglet.
- **Langue** : sélecteur dans l'en-tête pour le visiteur, sauf dans le questionnaire (retour à SCR-03, réponses gardées) ; dans SCR-26 Compte pour l'usager. Écart avec le § 5 de 03 (sélecteur sur chaque écran) : l'en-tête natif est étroit et la langue est déjà choisie au premier lancement.
- **Arabe** : barre d'onglets, en-tête, flèches et gestes inversés.

### 4.2 Retour

| Situation | Android (bouton ou geste retour) | iOS |
|---|---|---|
| Écran dans une pile | Écran précédent | Flèche de l'en-tête, ou balayage depuis le bord gauche (droit en arabe) |
| Feuille SCR-23, viseur SCR-54 | Ferme la feuille ou le viseur | « Annuler », ou glissement vers le bas |
| Racine d'un onglet autre que Mon dossier | Onglet Mon dossier | Sans objet (pas de bouton retour) |
| Racine de Mon dossier ou de SCR-01 | Quitte l'application | Sans objet |
| Questionnaire SCR-06 | Question précédente ; à la 1re, SCR-03 (réponses gardées) | Idem par la flèche |
| Écran ouvert par lien profond | Écran parent logique (SCR-11 pour SCR-14 et SCR-15, SCR-21 pour SCR-22), jamais l'application d'e-mail | Idem par la flèche de l'en-tête ; « ◀ Mail » dans la barre d'état appartient au système |

### 4.3 Liens profonds

Les liens des e-mails utilisent les adresses du site : l'application s'ouvre si elle est installée, sinon le site (liens universels iOS, App Links Android).

| Lien | Ouvre | Si l'usager n'est pas connecté |
|---|---|---|
| Confirmer mon adresse (e-mail d'UC1) | SCR-15 | Normal : SCR-15 ne demande pas de session (A.5 de 03) |
| Nouveau mot de passe (e-mail d'UC4) | SCR-14 | Normal |
| Notification de rappel (SCR-55) | SCR-22 à l'étape concernée | SCR-11 (ou SCR-56), puis SCR-22 |
| Désinscription (UC15) | Site, SCR-08 | Sans objet |

Lien expiré : les états « lien expiré » de SCR-14 et SCR-15 de 04, dans le cadre d'application.

## 5. Parcours propres à l'application

### 5.1 Premier lancement

```mermaid
flowchart TD
  A([Ouvrir l'application]) --> V{Version acceptée ?}
  V -->|non| U[SCR-58 Mise à jour obligatoire] --> S([Store])
  V -->|oui| L[SCR-51 Langue : celle du téléphone pré-choisie si fr, en, ar ou es]
  L --> B[SCR-52 Bienvenue]
  B -->|Trouver ma démarche| P([SCR-01, parcours P1 et P2 de 03])
  B -->|Se connecter| C[SCR-11 Connexion] --> D[SCR-56 Activer la biométrie ?]
  D -->|oui ou plus tard| E([SCR-21 Mon dossier])
  C -.->|accompagnant, administrateur| R([SCR-59 Utilisez le site])
```

Profondeur : 2 taps jusqu'à SCR-01 (langue, « Trouver ma démarche »). Aucune autorisation n'est demandée au lancement : chacune l'est au moment où elle sert (§ 5.2, § 5.3).

Après une inscription depuis le questionnaire : SCR-12, SCR-15, SCR-11, SCR-56, puis SCR-53 (rappels, § 5.3) et enfin SCR-22 « Dossier créé » (6.2 de 03).

### 5.2 P4 Photographier une pièce

```mermaid
flowchart TD
  A[SCR-23 Déposer : pièce attendue] --> B{Choix}
  B -->|Choisir un fichier| F[SCR-23 Fichier prêt] -->|Envoyer| G
  B -->|Photographier| P{Autorisation appareil photo ?}
  P -->|jamais demandée| Q[SCR-53 Pré-demande : pourquoi l'appareil photo] --> S{Système}
  S -->|refusée| R[SCR-53 Refusée : ouvrir les réglages, ou choisir un fichier] -.-> B
  S -->|accordée| V
  P -->|accordée| V[SCR-54 Viseur avec cadre de la page]
  V --> C[SCR-54 Recadrer]
  C --> K{Lisible ?}
  K -->|flou ou coupé : conseil| V
  K -->|utiliser quand même| E
  K -->|oui| E[SCR-54 Aperçu : Ajouter une page ou Utiliser]
  E -->|Ajouter une page| V
  E -->|Utiliser| H[SCR-23 Photo prête]
  H -->|Envoyer| G([SCR-23 Envoi en cours, puis suite de 6.3 de 03, sans l'offre du pack])
```

Profondeur : déposer une pièce manquante par photo prend **6 taps** depuis SCR-21 (« Déposer », « Photographier », déclencheur, « Valider le cadrage », « Utiliser », « Envoyer »), contre 4 par fichier (« Déposer », « Choisir un fichier », le fichier, « Envoyer ») et 3 sur le site (6.1 de 03), où l'envoi part dès le choix du fichier ; la première photo ajoute l'autorisation. La vérification « lisible » est faite sur le téléphone avant l'envoi ; le verdict de pré-vérification reste celui du serveur, avec pack : SCR-23 montre alors ce que l'IA a lu (type, nom, adresse, date), la vérification et, si besoin, quoi corriger (annexe B.4).

**« La corriger »** : l'usager signale une erreur de lecture ; la valeur est marquée « déclarée par l'usager » et le contrôle passe à « contesté » (M6). Elle ne change pas le verdict à elle seule : il repose sur ce qui est lu dans la pièce.

**Achat du pack sur le site** : les pièces déjà déposées sont vérifiées après l'achat ; un rappel (SCR-55) prévient si l'une est à corriger.

### 5.3 P13 Recevoir un rappel

```mermaid
flowchart TD
  A([1er dossier enregistré]) --> Q[SCR-53 Pré-demande : recevoir les rappels d'échéance ?]
  Q -->|Plus tard| X([Aucune notification ; rappels visibles dans SCR-55 ; à activer dans SCR-26])
  Q -->|Oui| S{Système}
  S -->|refusée| X
  S -->|accordée| N([Notifications actives])
  N --> T[Échéance proche : notification sur le téléphone]
  T -->|tap| C{Session ?}
  C -->|oui| D([SCR-22 à l'étape concernée])
  C -->|non| L[SCR-56 ou SCR-11] --> D
```

SCR-53 s'affiche juste après l'enregistrement du premier dossier ; quelle que soit la réponse, SCR-22 suit. Choix de Benoît le 2026-12-22.

Contenu d'une notification : par défaut « Une échéance approche dans IADAF », sans nom de démarche ni date (« Vous avez un nouveau rappel dans IADAF » pour une pièce à corriger), car l'écran verrouillé est visible par d'autres et une démarche comme « Renouveler un titre de séjour » révèle la situation de la personne. Le détail s'active dans SCR-26 (« Détail des notifications »). Jamais le contenu d'une pièce. Choix de Benoît le 2026-12-22 : annexe B.5.

Les notifications ajoutent un traitement : jeton de l'appareil, transmis à Apple ou Google. À inscrire au registre RGPD avant le codage (Q14).

### 5.4 Hors ligne

- **Copie locale** : la dernière version de SCR-21, de SCR-22 et de la liste de SCR-24 (titres et verdicts, pas les fichiers), chiffrée sur le téléphone, effacée à la déconnexion, à la révocation de la session et à l'effacement du compte, ainsi qu'après une durée maximale sans connexion (à fixer), car un téléphone hors ligne ne peut pas savoir que sa session est révoquée. Les conversations de l'assistant n'y sont pas.
- **Sans réseau** : bandeau « Hors ligne, données du <date> » ; lecture possible ; « Déposer », « Envoyer » et l'assistant désactivés avec la raison écrite.
- **Rien en copie** (premier lancement sans réseau) : SCR-92.

## 6. Priorité du contenu des écrans propres à l'application

Même règle que le § 7 de 03 : 1 vu en premier, action principale en gras.

| Écran | 1 | 2 | 3 |
|---|---|---|---|
| SCR-51 Langue | 4 langues, chacune écrite dans sa langue, **Continuer** | Langue du téléphone pré-choisie | — |
| SCR-52 Bienvenue | Promesse en une phrase, **Trouver ma démarche** | Se connecter | Pages légales |
| SCR-53 Autorisation | Pourquoi on la demande, en une phrase, **Autoriser** | Plus tard | Refusée : ouvrir les réglages |
| SCR-54 Photographier | Viseur et cadre, **Déclencher** ; puis **Utiliser** | Conseil (lumière, page entière), recadrage | Ajouter une page, Annuler |
| SCR-55 Rappels | Rappels, échéance la plus proche en tête, **Ouvrir** | Date de chaque rappel | Régler les rappels (SCR-26) |
| SCR-56 Biométrie | **Déverrouiller** (ou **Activer**) | Utiliser le mot de passe | Plus tard |
| SCR-57 Hors ligne | Bandeau et date des données, dossier lisible (retour du réseau détecté seul) | Actions désactivées et raison | — |
| SCR-58 Mise à jour | Ce qui change, **Mettre à jour** | Plus tard (facultative seulement) | — |
| SCR-59 Utilisez le site | Raison, adresse du site, **Ouvrir le site** | Se déconnecter | — |

## 7. États à dessiner (étape 4 bis)

- SCR-51 en arabe (RTL).
- SCR-53 : notifications, appareil photo, refusée.
- SCR-54 : viseur, recadrage, photo floue, aperçu à 2 pages.
- SCR-55 : notification sur l'écran verrouillé, liste, aucune notification.
- SCR-56 : proposition d'activation, déverrouillage, échec.
- SCR-57 : SCR-21 et SCR-25 hors ligne.
- SCR-58 : obligatoire, facultative.
- SCR-04, SCR-05 : pack, feuille du store, pack activé, paiement non effectué. Dessinés, hors première version (Q11).
- Repris : SCR-21, SCR-22 (statut du pack ; « Voir le pack », hors première version), SCR-23 (deux choix, résultat « Ce que l'IA a lu », à corriger), SCR-26 (ajouts de l'application), SCR-12 (« Ouvrez le lien sur ce téléphone »), SCR-14 et SCR-15 ouverts par lien profond ; SCR-01, SCR-02, SCR-03, SCR-06, SCR-11, SCR-24, SCR-25 (parcours principaux, cadre natif).

## 8. Questions ouvertes

| ID | Question | Porteur | Effet ici |
|---|---|---|---|
| Q11 | ~~Achat d'un pack dans l'application~~ tranchée par Ismail le 2026-12-25 : aucun achat dans l'application en première version. Reste, avant le codage : règles d'Apple et de Google sur l'accès, dans l'application, à un contenu acheté sur le site, et sur ce que l'application peut dire du pack à un usager qui n'en a pas ; et, si « Continuer avec Google » est proposé, règle d'Apple sur l'autre moyen de connexion à offrir | Ismail | SCR-11, SCR-22, SCR-23, SCR-25, SCR-26 |
| Q12 | ~~Pile de l'application~~ tranchée par Ismail le 2026-12-25 : Flutter. `01-discovery.md` et `ORGANISATION.md` disent encore React Native + Expo : à corriger dans une PR à part | Ismail | aucun sur les wireframes |
| Q13 | Lecture par l'IA (B.4, option A) : le registre RGPD T7 ne retient ni le nom ni l'adresse et note l'OCR désactivé. Avant le codage : registre, AIPD, et DPA avec hébergement UE si l'OCR est chez un fournisseur | Ismail, pôle IA | SCR-23 |
| Q14 | Notifications : jeton de l'appareil et destinataires (Apple, Google) à inscrire au registre | Ismail | SCR-53, SCR-55 |

Q1 (scène d'usage, dont le choix site ou application, [02 § 8](02-definition.md#8-questions-ouvertes)) et Q10 (contenu du pack, 03 § 9) restent ouvertes : Q1 concerne toute l'application, Q10 concerne SCR-22, SCR-23 et SCR-25 (et SCR-04, hors première version). Q2 et Q9 de 03 n'ont plus d'effet sur l'application (rôles hors application).

## Annexe B. Décisions MCDA (2026-12-22, B.2 revue le 2026-12-25)

Notes 0–5 × poids, total /500.

### B.1 Rôles dans l'application

A usager seul (retenu), B usager et accompagnant, C les trois rôles.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Tâches faites au téléphone | 25 | 5 | 4 | 2 |
| Effort avant la soutenance du 2027-01-14 | 20 | 5 | 3 | 1 |
| Dépendance aux questions ouvertes Q2, Q9 | 20 | 5 | 2 | 1 |
| Navigation simple, un seul jeu d'onglets | 15 | 5 | 3 | 2 |
| Rôles couverts | 10 | 2 | 4 | 5 |
| RGPD, données de tiers sur un téléphone | 10 | 5 | 3 | 2 |
| **Total** | 100 | **470** | 315 | 190 |

Sensibilité : poids « rôles couverts » 10 → 40 (autres × 60/90) : A 380, B 343, C 293.

### B.2 Achat d'un pack

A lien vers le paiement du site, B achat intégré Apple et Google (choisi par Benoît le 2026-12-22, puis écarté), C aucun achat dans l'application (**retenu**, validé par Ismail le 2026-12-25, Q11). Notes « stores » : estimations, règles à vérifier avant le codage.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Acceptation par les stores | 30 | 3 | 5 | 4 |
| Effort, une seule facturation (Stripe) | 25 | 4 | 1 | 5 |
| Parcours de l'usager | 20 | 3 | 5 | 1 |
| Commissions | 15 | 4 | 2 | 5 |
| Cohérence avec UC12 | 10 | 5 | 1 | 4 |
| **Total** | 100 | 360 | 315 | **380** |

Sensibilité : décision fragile. Poids « parcours » 20 → 40 (autres × 60/80) : B 361, A 345, C 310.

Pourquoi C : pas de commission Apple ou Google, une seule facturation, moins de travail pour la première version. L'achat dans l'application pourra être réétudié ensuite.

### B.3 Emplacement des documents

A fichiers 03b et 04b (retenu), B un § dans 03 et 04.

| Critère | Poids | A | B |
|---|---|---|---|
| Fichiers courts, faciles à lire | 30 | 5 | 2 |
| Aucun conflit avec la PR ouverte de 03 | 30 | 5 | 1 |
| Une seule source, traçabilité | 25 | 3 | 5 |
| Nommage cohérent avec 03 et 04 | 15 | 4 | 4 |
| **Total** | 100 | **435** | 275 |

### B.4 Lecture des documents par l'IA

Besoin : scanner un document officiel ; l'IA le lit, l'analyse et le traite. La lecture se fait sur le serveur (`ai-service` : OCR, règles, explication) ; le téléphone ne contrôle que la qualité de la photo.

A résultat de SCR-23 enrichi (pièces du dossier seulement), B A + cas « Comprendre un courrier officiel » (tout courrier reçu : résumé, échéance, quoi faire, ajout au dossier) (**retenu**), C lecture et analyse sur le téléphone.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Répond au besoin (lire, analyser, traiter) | 30 | 3 | 5 | 4 |
| Cohérence avec l'architecture validée | 20 | 5 | 4 | 1 |
| RGPD, minimisation des données | 15 | 4 | 3 | 5 |
| Effort avant la soutenance du 2027-01-14 | 20 | 5 | 3 | 1 |
| Valeur pour l'usager | 15 | 3 | 5 | 4 |
| **Total** | 100 | 395 | **410** | 295 |

Sensibilité : décision fragile. Poids « effort » 20 → 30 et « besoin » 30 → 20 : A 415, B 390. A est fait ici, mais change aussi le traitement T7 du registre RGPD (nom et adresse affichés et comparés au compte, OCR activé) : Q13. B demande d'abord un cas d'utilisation, un diagramme d'activité et une ligne au registre RGPD, dans sa propre tâche ; le modèle et les prompts reviennent au pôle IA.

### B.5 Contenu d'une notification

A discret par défaut, détail activable dans SCR-26 (**retenu**), B détail toujours affiché, C toujours discret, sans réglage.

| Critère | Poids | A | B | C |
|---|---|---|---|---|
| Vie privée sur l'écran verrouillé | 35 | 5 | 1 | 5 |
| Rappel utile sans ouvrir l'application | 30 | 4 | 5 | 3 |
| Choix laissé à l'usager | 15 | 5 | 2 | 2 |
| Simplicité (réglage à dessiner et à coder) | 20 | 3 | 4 | 5 |
| **Total** | 100 | **430** | 295 | 395 |

Sensibilité : poids « simplicité » 20 → 40 (autres × 60/80) : A 398, C 421 ; C passe devant au-delà d'environ 32. Matrice calculée après le choix, poids à valider par Benoît.
