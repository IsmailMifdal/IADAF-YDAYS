# Étude design — étape 4 : wireframes basse fidélité

Wireframes en gris de chaque écran et de ses états clés, à 390 px et sur ordinateur, dans les 4 langues pour les écrans principaux (ISM-171, epic PIL-26).

Entrée : [03-information-architecture.md](03-information-architecture.md) (écrans `SCR-<nn>`, parcours, priorité du contenu). Fichier Figma : [IADAF — 04 Wireframes](https://www.figma.com/design/8ywDkkqBVp7FgEfeAVC1ko), dossier `50_work`. Étape suivante : direction artistique (tâche à créer sous PIL-26).

## 1. Règles appliquées

- **Gris seulement** : une palette de gris, une seule police (Inter ; Noto Sans Arabic pour l'arabe), aucune couleur ni icône finale. Un état qui aura une couleur est écrit en toutes lettres (`SEMBLE CONFORME`, `À CORRIGER`).
- **Tailles réelles** : 390 × 844 (téléphone) et 1440 × 900 (ordinateur). Une planche plus haute défile : ce qui dépasse 844 ou 900 px est sous la ligne de flottaison. Boutons de 48 px de haut, texte courant 16 px.
- **Contenu réel** : démarche à 7 étapes et 6 pièces sur toutes les planches, libellés complets, dates et tailles de fichier ; prix provisoires notés `XX €` ; aucune donnée personnelle réelle (adresses masquées `a•••@exemple.fr`, bénéficiaires A, B, C).
- **Une action principale par écran**, au rang 1 du § 7 de 03 : bouton foncé quand c'est un bouton ; sinon un élément de liste, un lien ou un sélecteur (SCR-02, SCR-07, SCR-31, SCR-41, SCR-42). Sur SCR-04 à 1440, chaque offre a son bouton « Choisir ».
- **Annotations** en cadre pointillé « Note : » : choix provisoires (Q4, Q10) et points ouverts (Q2, Q9).
- **Vouvoiement** (Q3) et bouton « Écouter » (Q4) : provisoires, accord de principe d'Ismail le 2026-12-21, à confirmer après le questionnaire.

## 2. Disposition de SCR-21 « Mon dossier »

Retenu : **A, carte « Étape suivante » en tête**, puis les dossiers et leur avancement (validé par Benoît le 2026-12-18).

| Critère | Poids | A carte | B frise d'étapes | C liste « À faire » |
|---|---|---|---|---|
| Principe directeur : étape suivante vue en premier | 30 | 5 | 4 | 4 |
| Gère plusieurs dossiers | 20 | 4 | 2 | 5 |
| Lisible à 390 px et en RTL | 20 | 5 | 3 | 4 |
| Tient avec les libellés longs (es, ar) | 15 | 4 | 2 | 4 |
| Simplicité | 15 | 5 | 3 | 4 |
| **Total /500** | 100 | **465** | 295 | 420 |

Sensibilité : poids « plusieurs dossiers » 20 → 40 (autres × 60/80) : A 449, C 440 ; C passe devant au-delà d'environ 45.

## 3. Écrans et états

Une image par écran, ses états côte à côte. Les écrans hors connexion n'ont pas d'onglets ; l'espace connecté a les 4 onglets en bas à 390 px, en barre latérale sur ordinateur.

| Écran | États dessinés | Image |
|---|---|---|
| SCR-01 Accueil | 390, 1440 ; assistant sans compte, limite atteinte (UC8, UC14) | [scr-01-accueil.png](wireframes/scr-01-accueil.png) |
| SCR-02 Démarches | 390, 1440 ; aucun résultat | [scr-02-demarches.png](wireframes/scr-02-demarches.png) |
| SCR-03 Fiche démarche | 390 (7 étapes), 1440 | [scr-03-fiche-demarche.png](wireframes/scr-03-fiche-demarche.png) |
| SCR-04 Packs | 390, 1440 | [scr-04-packs.png](wireframes/scr-04-packs.png) |
| SCR-05 Paiement | récapitulatif, réussi, échec | [scr-05-paiement.png](wireframes/scr-05-paiement.png) |
| SCR-06 Questionnaire | question 390 et 1440, liste des pièces 390 et 1440, réponses absentes (autre navigateur) | [scr-06-questionnaire.png](wireframes/scr-06-questionnaire.png) |
| SCR-07 Pages légales | confidentialité | [scr-07-pages-legales.png](wireframes/scr-07-pages-legales.png) |
| SCR-08 Désinscription | défaut, confirmé | [scr-08-desinscription.png](wireframes/scr-08-desinscription.png) |
| SCR-11 Connexion | 390, 1440 ; identifiants erronés ; compte non confirmé ; après inscription | [scr-11-connexion.png](wireframes/scr-11-connexion.png) |
| SCR-12 Inscription | 390, 1440 ; « Vérifiez votre boîte » 390 et 1440 | [scr-12-inscription.png](wireframes/scr-12-inscription.png) |
| SCR-13 Mot de passe oublié | défaut, envoyé | [scr-13-mot-de-passe-oublie.png](wireframes/scr-13-mot-de-passe-oublie.png) |
| SCR-14 Nouveau mot de passe | défaut, lien expiré | [scr-14-nouveau-mot-de-passe.png](wireframes/scr-14-nouveau-mot-de-passe.png) |
| SCR-15 Confirmer mon adresse | défaut, confirmé, lien expiré | [scr-15-confirmer-adresse.png](wireframes/scr-15-confirmer-adresse.png) |
| SCR-21 Mon dossier | rempli 390 et 1440, vide, chargement, suivi indisponible, compte neuf, après dépôt | [scr-21-mon-dossier.png](wireframes/scr-21-mon-dossier.png) |
| SCR-22 Dossier | 390, 1440, service en erreur ; dossier neuf, après dépôt, pièce déposée sans pack, pack payé, pièce contestée 1 et 2, pièce corrigée | [scr-22-dossier.png](wireframes/scr-22-dossier.png) |
| SCR-23 Déposer | 390 : défaut, envoi en cours, fichier refusé, conforme, alerte, contestée ; sans pack (défaut, envoi, déposée) ; titre de séjour (alerte, contestée, remplacer, conforme) ; autre pièce à déposer ; 1440 | [scr-23-deposer.png](wireframes/scr-23-deposer.png) |
| SCR-24 Mes documents | rempli, vide, après dépôt | [scr-24-mes-documents.png](wireframes/scr-24-mes-documents.png) |
| SCR-25 Assistant | 390, 1440, réponse de repli, compte neuf | [scr-25-assistant.png](wireframes/scr-25-assistant.png) |
| SCR-26 Compte | 390, 1440, effacer le compte, compte neuf | [scr-26-compte.png](wireframes/scr-26-compte.png) |
| SCR-31 Mes bénéficiaires | 390, 1440, vide | [scr-31-mes-beneficiaires.png](wireframes/scr-31-mes-beneficiaires.png) |
| SCR-32 Dossier d'un bénéficiaire | 390 | [scr-32-dossier-beneficiaire.png](wireframes/scr-32-dossier-beneficiaire.png) |
| SCR-41 Statistiques | 1440, 390 | [scr-41-statistiques.png](wireframes/scr-41-statistiques.png) |
| SCR-42 Contenus | 1440 | [scr-42-contenus.png](wireframes/scr-42-contenus.png) |
| SCR-43 Modifier une démarche | 1440 | [scr-43-modifier-demarche.png](wireframes/scr-43-modifier-demarche.png) |
| SCR-91 Page introuvable | 390 | [scr-91-page-introuvable.png](wireframes/scr-91-page-introuvable.png) |
| SCR-92 Hors ligne | 390 | [scr-92-hors-ligne.png](wireframes/scr-92-hors-ligne.png) |

Total : 99 planches, 26 écrans. Les états du § 8 de 03 ont leur planche (« service indisponible » de SCR-25 = planche « réponse de repli »), sauf trois qui reprennent une mise en page déjà dessinée : chargement de SCR-22 et SCR-25 (comme SCR-21), erreur de SCR-24 (comme SCR-22). L'échec d'envoi de SCR-23 avec « Réessayer » (§ 6.3 de 03, hors § 8) reprend l'échec de SCR-05.

## 4. Langues et sens de lecture

| Écran | Variantes | Image |
|---|---|---|
| SCR-21 Mon dossier | EN, ES (libellés les plus longs), AR 390, AR 1440 | [langues-scr-21.png](wireframes/langues-scr-21.png) |
| SCR-03 Fiche démarche | EN, ES, AR | [langues-scr-03.png](wireframes/langues-scr-03.png) |
| SCR-23 Déposer, alerte | AR | [langues-scr-23.png](wireframes/langues-scr-23.png) |

En arabe, tout passe de droite à gauche : texte aligné à droite, en-tête, onglets, barre latérale, flèche de retour et barres d'avancement inversés. Les traductions sont des brouillons de wireframe, à relire par un locuteur natif (mesure M4).

## 5. Limites

- **768 px non dessiné** : la tablette reprend la mise en page ordinateur (barre latérale dès 768 px, § 5 de 03) ; à vérifier en maquette haute fidélité (ISM-58).
- **Langues** : EN, ES et AR sur les 3 écrans du parcours principal seulement ; les autres écrans sont en français.
- **Écrans accompagnant et administrateur** : minimum en attendant Q2 et Q9.
- **Packs et prix** : écrans conformes à la proposition A.6 de 03, provisoire (Q10), à trancher avec le marketing (ISM-90).
- **Application mobile** : les planches à 390 px servent de base mobile pour la soutenance. Écrans propres à une application, dessinés dans [04b-app-wireframes.md](04b-app-wireframes.md) (haute fidélité : ISM-57) : appareil photo pour photographier une pièce (SCR-23), notifications de rappel d'échéance, premier lancement avec choix de la langue, demandes d'autorisation (appareil photo, notifications), connexion biométrique, bouton retour d'Android. Le choix site ou application reste ouvert (Q1).

Le prototype cliquable de ces planches et ses vidéos sont dans [prototype/](prototype/README.md) (ISM-213).

## 6. Validation

Le propriétaire parcourt chaque parcours principal (§ 6 de 03) planche par planche, sans explication ; chaque hésitation est notée ici. L'étape se ferme quand les parcours se font sans aide et que la priorité du contenu de chaque écran est validée.

| Parcours | Planches | Résultat |
|---|---|---|
| 6.1 Suivre son dossier | SCR-21 → SCR-23 | à parcourir |
| 6.2 Obtenir sa liste de documents | SCR-01 → SCR-02 → SCR-03 → SCR-06 → SCR-12 → SCR-15 → SCR-11 → SCR-22 | à parcourir |
| 6.3 Déposer et pré-vérifier | SCR-22 → SCR-23 | à parcourir |
| 6.4 Comprendre une démarche | SCR-01 → SCR-02 → SCR-03 | à parcourir |
| 6.5 Interroger l'assistant | SCR-25, widget de SCR-01 | à parcourir |
