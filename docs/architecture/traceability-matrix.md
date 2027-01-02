# Matrice de traçabilité

Chaque cas d'utilisation relié à ses règles, sa réalisation, ses composants et ses tests.

- **Format réduit** (choix de Benoît, validé par Ismail le 2026-11-29 avec la PR #196) : écart
  au format complet du dossier de conception, sans identifiants `REQ-<n>` ni paires exigence →
  réalisation → test ; règles citées par section ; source en pied de tableau. Les tests de
  l'étape 3 pourront numéroter les règles qu'ils vérifient.
- **Documents** : spec `specs/authentication-use-cases.md` ; diagrammes
  `diagrams/authentication/` ; composants `03-component.md` ; états du jeton de rafraîchissement
  `05-state-refresh-token.md` ; flux de données `06-data-flow.md` ; déploiement en production
  `08-deployment-prod.md` ; classes : `diagrams/architecture/04-class-data-model.md` (état actuel), cible
  à venir avec le code.
- **Statut « prévu »** : réalisé dans le backend (`user-service` d'abord) à l'étape indiquée
  (ADR-0002) ; le front fait aujourd'hui l'essentiel.
- **Statut « à faire »** : hors ADR-0002, suivi par une tâche Linear ; rien dans le code
  aujourd'hui.
- **Composants** : « front » = client web, qui relaie `/api/auth/*` ; le mobile appelle
  `api.<domaine>` directement.
- **Tests** : unitaires et d'intégration à l'étape indiquée ; bout en bout réécrits à l'étape 6.

## Authentification (ADR-0002)

| UC | Règles | Réalisation | Composants | Tests | Statut |
|---|---|---|---|---|---|
| UC1 Créer un compte avec un mot de passe | spec UC1, § Comptes et mots de passe, § Limitation de débit, § Conservation | `02-sequence-sign-up.md` | front, gateway, `user-service`, service d'e-mail | à venir, étape 3 | prévu |
| UC2 Se connecter avec un mot de passe | spec UC2, § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit | `02-sequence-sign-in-and-refresh.md` ; états du jeton : `05-state-refresh-token.md` ; nouveau lien (2c) : voir Écarts | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC3 Se connecter avec Google | spec UC3, § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit | `02-sequence-google-sign-in.md` ; renouvellement : `02-sequence-sign-in-and-refresh.md` ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service`, Google | à venir, étape 3 | prévu |
| UC4 Réinitialiser un mot de passe oublié | spec UC4, § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit, § Conservation | `02-sequence-password-reset.md` ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service`, service d'e-mail | à venir, étape 3 | prévu |
| UC5 Changer son mot de passe | spec § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit | cas simple (ligne de 01a) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service`, service d'e-mail | à venir, étape 3 | prévu |
| UC6 Se déconnecter de tous ses appareils | spec § Jetons et sessions | cas simple (ligne de 01a) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC7 Effacer son compte | spec UC7, § Jetons et sessions, § Limitation de débit, § Conservation | `02-sequence-account-erasure.md` (preuve Google comprise) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service`, Google, `ai-service`, `demarches-service`, `document-service` | à venir, étapes 3, 3 bis et 4 | prévu |
| UC8 Utiliser l'assistant sans compte | spec § Jetons et sessions, § Limitation de débit, ADR-0002 (Jeton anonyme ; Routes du jeton anonyme ; Limitation de débit, pour `ai-service`) | aujourd'hui : `diagrams/assistant/02-sequence-chat.md` ; jeton anonyme, cible : `02-sequence-anonymous-token.md` | front, gateway, `user-service`, `ai-service`, fournisseur LLM | `tests/e2e/chat.sh` ; à venir, étapes 3 et 4 | fait par le front ; jeton anonyme prévu |
| UC9 Restaurer une sauvegarde sans faire revenir les comptes effacés | spec § Conservation, spec UC7 (Relations), ADR-0002 (rejeu) | `02-sequence-account-erasure.md` (pas 4 et 5) | `user-service`, gateway, `ai-service`, `demarches-service`, `document-service` | à venir, étapes 3 et 4 | prévu |
| UC10 Se déconnecter de cet appareil | spec § Jetons et sessions | cas simple (ligne de 01a) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC11 Consulter et modifier son profil | 01a (ligne UC11) | cas simple (ligne de 01a) | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC12 Acheter un pack | spec UC12, § Conservation | aujourd'hui : `diagrams/billing/02-sequence-pack-purchase.md` ; cible : étape 3 bis (voir Écarts) | front, gateway, `user-service` (`PaymentProvider`), Stripe | à venir, étape 3 bis | prévu |
| UC13 Consulter ses achats | 01b (ligne UC13) | cas simple (ligne de 01b) | front, gateway, `user-service` | à venir, étape 3 bis | prévu |
| UC14 Laisser son e-mail pour être tenu informé | spec § Prospection, § Limitation de débit, § Conservation | cas simple (ligne de 01b) | front, gateway, `user-service` | à venir, étape 3 bis | prévu |
| UC15 Se désinscrire des e-mails de prospection | spec § Prospection, § Limitation de débit | cas simple (ligne de 01b) | front, gateway, `user-service` | à venir, étape 3 bis | prévu |
| UC16 Exporter ses données | 01b (ligne UC16) | hors ADR-0002 | à décider | hors ADR-0002 | à faire |
| Vérification des jetons et rotation de la clé (exigence sans cas) | ADR-0002 (Décision ; Deux jetons jusqu'à l'étape 6) | ADR-0002 | `iadaf-security`, gateway, `ai-service`, `user-service` (JWKS) | à venir, étapes 2, 3 et 4 | prévu |
| Purge quotidienne (exigence sans cas) | spec § Conservation, ADR-0002 (Limitation de débit) | ADR-0002 (Purges) ; `05-state-refresh-token.md` (jetons) | `user-service` ; compteurs : `document-service`, `analytics-service`, `ai-service` | à venir, étapes 3, 3 bis et 4 | prévu |

Source de chaque ligne : ISM-107 (GitHub #142).

## Dossier, documents, assistant et administration

Cas hors ADR-0002. **Statut « fait »** : dans le code de `DEV` à `c0c70d8`. **« En partie »** : voir la
vue d'ensemble. **« Maquette »** : application mobile, version 22, rien dans le code. Les user stories
US-n sont dans `docs/design/02-definition.md` (PR #269).

| UC | Règles | Réalisation | Composants | Tests | Statut |
|---|---|---|---|---|---|
| UC17 Comprendre une démarche | US-1 | cas simple (`procedures/01`) | front | à venir | en partie |
| UC18 Obtenir sa liste de documents | US-2 | parcours 6.2 de l'étude de design | front | à venir | en partie |
| UC19 Suivre son dossier | US-3 | `procedures/05-state-folder.md`, `procedures/04-class.md` | front, gateway, `demarches-service` | `tests/e2e/documents.sh` | en partie |
| UC20 Ajouter un document et le faire contrôler | US-4 | `procedures/02-sequence-document-check.md`, `procedures/05-state-document.md`, `procedures/04-class.md` | front, gateway, `document-service`, `demarches-service`, `ai-service`, `analytics-service`, fournisseur d'OCR | `tests/e2e/documents.sh`, `precheck.sh` ; unitaires de `document-service` et d'`ai-service` | fait |
| UC21 Interroger l'assistant | US-5 | `assistant/02-sequence-chat.md`, `assistant/04-class.md` | front, gateway, `ai-service`, fournisseur de LLM | `tests/e2e/chat.sh`, `test_chat_stream_route.py` | fait |
| UC22 Suivre plusieurs bénéficiaires | US-10 | à dessiner quand la question Q2 est tranchée | à décider | à venir | à faire |
| UC23 Consulter les statistiques et la qualité de l'IA | US-12 | `architecture/03h-component-analytics-service.md` (données) | front, gateway, `analytics-service` | lecture des totaux : `DocumentCheckStatsControllerTest` | en partie |
| UC24 Gérer les contenus des démarches | US-13 | à dessiner | à décider | à venir | à faire |
| UC25 Régler ses rappels d'échéance | US-11 | à dessiner | à décider | à venir | à faire |
| UC26 Garder ou envoyer sa liste, sans compte | version 22 | cas simple (`procedures/01`) | application | à venir | maquette |
| UC27 Demander un papier à une autre personne | version 22 | `procedures/05-state-document.md` | application | à venir | maquette |
| UC28 Être guidé pour faire sa demande | version 22 | `procedures/07-activity-application.md`, diagramme 1 | application | à venir | maquette |
| UC29 Suivre sa demande jusqu'à la nouvelle carte | version 22 | `procedures/07-activity-application.md`, diagramme 2 ; `procedures/05-state-folder.md` | application, `demarches-service` | à venir | maquette |
| UC30 Contester un contrôle | US-4, mesure M6 | `procedures/02-sequence-document-check.md`, diagramme 3 | front, gateway, `analytics-service` | `tests/e2e/precheck.sh`, `DocumentCheckStatsControllerTest` | fait |
| UC31 Comprendre un courrier officiel | GitHub #279 | `assistant/07-activity-official-letter.md` | à décider | à venir | proposition |

Chemins relatifs à `diagrams/`.

## Diagrammes de structure et vues d'ensemble

Ils ne réalisent pas un cas précis : ils en servent plusieurs.

| Diagramme | Ce qu'il montre | Cas servis |
|---|---|---|
| `overview/01-use-case-overview.md` | tous les cas et leurs acteurs | UC1 à UC31 |
| `authentication/01a-use-case-account.md`, `01b-use-case-billing-and-consent.md` | cas détaillés du compte, des achats et des données | UC1 à UC16 |
| `procedures/01-use-case.md`, `assistant/01-use-case.md` | cas détaillés du dossier et de l'assistant | UC8, UC17 à UC21, UC25 à UC31 |
| `architecture/03d-component-containers-current.md`, `08-deployment-current.md` | conteneurs et production, état actuel | tous les cas faits |
| `architecture/03e-component-front.md` | front | tous les cas faits sur le site |
| `architecture/03a-component-demarches-service.md` | `demarches-service` | UC19 |
| `architecture/03b-component-ai-service.md` | `ai-service` | UC8, UC20, UC21 |
| `architecture/03c-component-gateway-discovery.md` | passerelle et annuaire | tous les cas par la passerelle |
| `architecture/03f-component-user-service.md` | `user-service` | UC1 à UC15 (cible) |
| `architecture/03g-component-document-service.md` | `document-service` | UC7, UC20 |
| `architecture/03h-component-analytics-service.md` | `analytics-service` | UC20, UC23, UC30 |

## Écarts

- UC12 : la séquence dessinée (`billing/02-sequence-pack-purchase.md`) est celle du front
  aujourd'hui ; celle de la cible sera dessinée avec le code de l'étape 3 bis (ADR-0002). Ses notes
  donnent les écarts du code avec la spec.
- UC19, UC29 : les statuts « Demande faite » et « Demande à confirmer » de la version 22 n'existent
  pas dans `demarches-service` (`procedures/05-state-folder.md`).
- UC20 : l'état d'un document affiché par la version 22 n'est pas gardé en base
  (`procedures/05-state-document.md`).
- UC2, 2c (nouveau lien de confirmation, mot de passe juste exigé) : la séquence de connexion ne
  dessine que le refus ; la demande du nouveau lien est dessinée avec le code d'UC2, à l'étape 3.
- UC9 : la commande de rejeu est testée aux étapes 3 (démarches, documents) et 4 (`ai-service`),
  mais ne sert qu'à partir de l'étape 5 (comptes copiés) ; d'ici là, `deploy/replay-erasures.sh`
  rejoue.
