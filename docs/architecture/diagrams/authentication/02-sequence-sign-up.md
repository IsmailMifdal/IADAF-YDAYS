# Diagramme de séquence — authentication — inscription et confirmation de l'adresse

> **Feature** : ISM-155 (étape 3 de l'ADR-0002), ISM-164
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC1 ; § Comptes et
> mots de passe ; § Limitation de débit ; § Conservation)
> **ADR liés** : ADR-0002 (question 7), ADR-0003 (R1, R2, R4 ; PR #204)
> **Réalise** : UC1 · **Voir aussi** : `01a-use-case-account.md`,
> `02-sequence-sign-in-and-refresh.md`, `02-sequence-password-reset.md`, `03-component.md`,
> `06-data-flow.md`

## Contexte

Comment `user-service` crée un compte non vérifié, envoie le lien de confirmation, puis vérifie
l'adresse quand le visiteur confirme. Le lien pointe vers une page du client web (URL prise dans
la configuration : spec § Comptes et mots de passe) ; la page n'appelle le backend que quand le
visiteur appuie sur le bouton. Côté web, le front relaie ; le mobile appelle `api.<domaine>`
directement, avec les mêmes messages à partir de la gateway.

## Diagrammes

Deux scénarios, un diagramme chacun. Les gardes d'un `alt` sont évaluées dans l'ordre.

### Inscription

```mermaid
sequenceDiagram
  title sd — UC1 Créer un compte, pas 1 et 2 (backend)
  actor V as Visiteur
  participant F as front (relais web)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant M as serveur SMTP

  V->>F: nom, adresse e-mail, mot de passe
  F->>G: POST /api/auth/register (langue, X-Forwarded-For)
  G->>U: POST /api/auth/register (langue, X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP)
  DB-->>U: compteur
  alt trop d'inscriptions (2a)
    U-->>G: 429, Retry-After
    G-->>F: 429
    F-->>V: réessayer plus tard
  else mot de passe hors règles (2b)
    U-->>G: 400, règle non respectée
    G-->>F: 400
    F-->>V: corriger le mot de passe
  else règles respectées
    U->>U: bcrypt du mot de passe (coût 12)
    U->>DB: créer le compte non vérifié et le lien (empreinte SHA-256), si l'adresse normalisée est libre (une transaction)
    alt adresse déjà prise, compte vérifié ou non (2c)
      DB-->>U: conflit d'unicité
      U-->>G: 409, adresse déjà prise
      G-->>F: 409
      F-->>V: proposer la réinitialisation (UC4)
    else compte créé
      DB-->>U: compte et lien enregistrés
      U-->>G: 201, consulter son courrier
      G-->>F: 201
      F-->>V: consulter son courrier
      U-)M: e-mail de confirmation dans la langue reçue, sans le nom (après la réponse)
      opt l'envoi échoue (2d)
        Note over U: échec journalisé, le compte attend (nouveau lien : UC2, 2c)
      end
    end
  end
```

### Confirmation de l'adresse

```mermaid
sequenceDiagram
  title sd — UC1 Créer un compte, pas 3 et 4 (backend)
  actor V as Visiteur
  participant F as front (page de confirmation)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)

  V->>F: ouvre le lien (jeton dans l'URL de la page)
  F-->>V: page avec un bouton « Confirmer », aucun appel au backend
  V->>F: appuie sur « Confirmer »
  F->>G: POST /api/auth/verify-email (jeton dans le corps, X-Forwarded-For)
  G->>U: POST /api/auth/verify-email (X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP)
  DB-->>U: compteur
  alt trop de tentatives (4b)
    U-->>G: 429, Retry-After
    G-->>F: 429
    F-->>V: réessayer plus tard
  else sous la limite
    U->>DB: si le lien est connu, inutilisé, de moins de 24 h, et le compte de moins de 7 jours : consommer le lien, marquer l'adresse vérifiée, annuler les autres liens de confirmation (une transaction)
    alt lien consommé
      DB-->>U: adresse vérifiée
      U-->>G: 200, adresse confirmée
      G-->>F: 200
      F-->>V: adresse confirmée, se connecter (UC2)
    else inconnu, expiré, déjà utilisé, ou compte de plus de 7 jours (4a)
      DB-->>U: aucune ligne modifiée
      U-->>G: 400, lien invalide
      G-->>F: 400
      F-->>V: se connecter (UC2), réinitialiser (UC4) ou s'inscrire de nouveau
    end
  end
```

## Notes

- Règles (mot de passe, liste des mots de passe compromis, durées, débit, contenu de l'e-mail) :
  spec UC1, § Comptes et mots de passe, § Limitation de débit et § Conservation ; ce diagramme
  ne les répète pas.
- Noms des routes et codes : proposés selon l'ADR-0003 (R1, R2), fixés avec le code de l'étape 3.
  `POST /api/auth/register` garde le nom de la route actuelle du front ; il crée un compte
  (201, `Location` vers la route du profil, UC11, fixée à l'étape 3). `POST /api/auth/verify-email`
  est une action (200), sans jeton ni session dans la réponse (spec UC1, « Pourquoi »).
- Le jeton du lien :
  - voyage dans le corps de la requête, jamais dans l'URL d'un appel au backend (ADR-0003, R4) ;
  - figure dans l'URL de la page : la page répond `Referrer-Policy: no-referrer`, et Caddy
    retire l'URI de ses journaux (ADR-0003, R4).
- L'unicité de l'adresse normalisée est tenue par la base (index unique, sans tenir compte de la
  casse) ; deux inscriptions simultanées à la même adresse donnent un compte et un 409.
- L'e-mail part après la réponse : un serveur SMTP lent ou en panne ne bloque pas l'inscription
  (2d).
- Les durées sont vérifiées dans la transaction, pas seulement par la purge : un lien de plus de
  24 heures, ou un compte de plus de 7 jours (même avec un lien récent d'UC2, 2c), tombe dans 4a
  avant la purge suivante (spec § Conservation).
- Production avant l'étape 5 : l'inscription est fermée par un réglage (ADR-0002, question 7) ;
  le code de refus est fixé avec le code de l'étape 3.
- `user-service` ou la base indisponible : 503, aucun compte créé ni vérifié.
- Données personnelles qui traversent : nom, adresse e-mail et mot de passe (visiteur → front →
  gateway → `user-service`) ; adresse vers le serveur SMTP ; IP (`X-Forwarded-For`, compteurs
  T5) ; jeton du lien (boîte du visiteur → front → `user-service`, gardé en empreinte). Repris
  dans `06-data-flow.md`.
