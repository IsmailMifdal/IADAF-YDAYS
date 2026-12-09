# Matrice de traçabilité

Chaque cas d'utilisation relié à ses règles, sa réalisation, ses composants et ses tests.

- **Format réduit** (choix de Benoît, validé par Ismail le 2026-11-29 avec la PR #196) : écart
  au format complet du dossier de conception, sans identifiants `REQ-<n>` ni paires exigence →
  réalisation → test ; règles citées par section ; source en pied de tableau. Les tests de
  l'étape 3 pourront numéroter les règles qu'ils vérifient.
- **Documents** : spec `specs/authentication-use-cases.md` ; diagrammes
  `diagrams/authentication/` ; composants `03-component.md` ; états du jeton de rafraîchissement
  `05-state-refresh-token.md` ; flux de données `06-data-flow.md` ; déploiement en production
  `08-deployment-prod.md`. Classes : à venir, rattachées ici quand elles existent.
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
| UC3 Se connecter avec Google | spec UC3, § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit | renouvellement de session seulement : `02-sequence-sign-in-and-refresh.md` ; états du jeton : `05-state-refresh-token.md` ; échange avec Google : voir Écarts | front, gateway, `user-service`, Google | à venir, étape 3 | prévu |
| UC4 Réinitialiser un mot de passe oublié | spec UC4, § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit, § Conservation | `02-sequence-password-reset.md` ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service`, service d'e-mail | à venir, étape 3 | prévu |
| UC5 Changer son mot de passe | spec § Comptes et mots de passe, § Jetons et sessions, § Limitation de débit | cas simple (ligne de 01a) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service`, service d'e-mail | à venir, étape 3 | prévu |
| UC6 Se déconnecter de tous ses appareils | spec § Jetons et sessions | cas simple (ligne de 01a) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC7 Effacer son compte | spec UC7, § Jetons et sessions, § Limitation de débit, § Conservation | `02-sequence-account-erasure.md` ; états du jeton : `05-state-refresh-token.md` ; preuve Google : voir Écarts | front, gateway, `user-service`, Google, `ai-service`, `demarches-service`, `document-service` | à venir, étapes 3, 3 bis et 4 | prévu |
| UC8 Utiliser l'assistant sans compte | spec § Jetons et sessions, § Limitation de débit, ADR-0002 (Jeton anonyme ; Routes du jeton anonyme ; Limitation de débit, pour `ai-service`) | `02-sequence-anonymous-token.md` | front, gateway, `user-service`, `ai-service`, fournisseur LLM | à venir, étapes 3 et 4 | prévu |
| UC9 Restaurer une sauvegarde sans faire revenir les comptes effacés | spec § Conservation, spec UC7 (Relations), ADR-0002 (rejeu) | `02-sequence-account-erasure.md` (pas 4 et 5) | `user-service`, gateway, `ai-service`, `demarches-service`, `document-service` | à venir, étapes 3 et 4 | prévu |
| UC10 Se déconnecter de cet appareil | spec § Jetons et sessions | cas simple (ligne de 01a) ; états du jeton : `05-state-refresh-token.md` | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC11 Consulter et modifier son profil | 01a (ligne UC11) | cas simple (ligne de 01a) | front, gateway, `user-service` | à venir, étape 3 | prévu |
| UC12 Acheter un pack | spec UC12, § Conservation | séquence à l'étape 3 bis (voir Écarts) | front, gateway, `user-service` (`PaymentProvider`), Stripe | à venir, étape 3 bis | prévu |
| UC13 Consulter ses achats | 01b (ligne UC13) | cas simple (ligne de 01b) | front, gateway, `user-service` | à venir, étape 3 bis | prévu |
| UC14 Laisser son e-mail pour être tenu informé | spec § Prospection, § Limitation de débit, § Conservation | cas simple (ligne de 01b) | front, gateway, `user-service` | à venir, étape 3 bis | prévu |
| UC15 Se désinscrire des e-mails de prospection | spec § Prospection, § Limitation de débit | cas simple (ligne de 01b) | front, gateway, `user-service` | à venir, étape 3 bis | prévu |
| UC16 Exporter ses données | 01b (ligne UC16) | hors ADR-0002 | à décider | hors ADR-0002 | à faire |
| Vérification des jetons et rotation de la clé (exigence sans cas) | ADR-0002 (Décision ; Deux jetons jusqu'à l'étape 6) | ADR-0002 | `iadaf-security`, gateway, `ai-service`, `user-service` (JWKS) | à venir, étapes 2, 3 et 4 | prévu |
| Purge quotidienne (exigence sans cas) | spec § Conservation, ADR-0002 (Limitation de débit) | ADR-0002 (Purges) ; `05-state-refresh-token.md` (jetons) | `user-service` ; compteurs : `document-service`, `analytics-service`, `ai-service` | à venir, étapes 3, 3 bis et 4 | prévu |

Source de chaque ligne : ISM-107 (GitHub #142).

## Écarts

- UC12 a un texte dans la spec mais pas de diagramme de séquence ; il sera dessiné avec le code
  de l'étape 3 bis (ADR-0002).
- UC2, 2c (nouveau lien de confirmation, mot de passe juste exigé) : la séquence de connexion ne
  dessine que le refus ; la demande du nouveau lien est dessinée avec le code d'UC2, à l'étape 3.
- UC3, et UC7 pour sa preuve Google : le client obtient le jeton d'identité, `user-service` émet
  le nonce (ADR-0002, question 3) ; leur séquence est dessinée à l'étape 3.
- UC9 : la commande de rejeu est testée aux étapes 3 (démarches, documents) et 4 (`ai-service`),
  mais ne sert qu'à partir de l'étape 5 (comptes copiés) ; d'ici là, `deploy/replay-erasures.sh`
  rejoue.
