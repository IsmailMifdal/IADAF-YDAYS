# Diagramme de séquence — authentication — connexion avec Google

> **Feature** : ISM-155 (étape 3 de l'ADR-0002)
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC3 ; § Comptes et
> mots de passe ; § Jetons et sessions ; § Limitation de débit ; § Conservation)
> **ADR liés** : ADR-0002 (question 3), ADR-0003 (R1, R2, R4 ; PR #204)
> **Réalise** : UC3 · **Voir aussi** : `01a-use-case-account.md`,
> `02-sequence-sign-in-and-refresh.md` (renouvellement), `02-sequence-account-erasure.md` (preuve
> Google d'UC7), `03-component.md`, `06-data-flow.md`

## Contexte

Comment `user-service` émet le `nonce`, vérifie le jeton d'identité que le client a obtenu de
Google, puis applique les cas d'UC3 dans l'ordre. Le client obtient le jeton d'identité (ADR-0002,
question 3) : le front par un flux côté serveur, le mobile par le SDK de Google ; `user-service`
ne parle à Google que pour lire ses clés publiques. Le renouvellement de la session suit
`02-sequence-sign-in-and-refresh.md`.

## Diagrammes

Deux scénarios, un diagramme chacun. Les gardes d'un `alt` sont évaluées dans l'ordre.

### Nonce et jeton d'identité (pas 1)

```mermaid
sequenceDiagram
  title sd — UC3 Se connecter avec Google, pas 1 (backend)
  actor V as Visiteur
  participant C as client (front côté serveur, ou mobile)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant Go as Google

  V->>C: choisit « Continuer avec Google »
  C->>G: POST /api/auth/google/nonce (X-Forwarded-For)
  G->>U: POST /api/auth/google/nonce (X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP)
  DB-->>U: compteur
  alt trop de tentatives (1a)
    U-->>G: 429, Retry-After
    G-->>C: 429
    C-->>V: réessayer plus tard
  else sous la limite
    U->>DB: enregistrer le nonce (empreinte SHA-256, usage connexion, 5 min)
    DB-->>U: fait
    U-->>G: 200, nonce
    G-->>C: 200, nonce
    C->>Go: authentification (nonce)
    Go-->>V: choix du compte, consentement
    alt annulation ou refus chez Google (1b)
      Go-->>C: refus
      C-->>V: connexion annulée
    else accord
      Go-->>C: jeton d'identité (identifiant, adresse, adresse vérifiée ou non, nom, photo, nonce)
      Note over C: suite : diagramme « Vérification et cas »
    end
  end
```

### Vérification et cas (pas 2 à 4)

```mermaid
sequenceDiagram
  title sd — UC3 Se connecter avec Google, pas 2 à 4 (backend)
  actor V as Visiteur
  participant C as client (front côté serveur, ou mobile)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant Go as Google (clés publiques)

  C->>G: POST /api/auth/google (jeton d'identité dans le corps, X-Forwarded-For)
  G->>U: POST /api/auth/google (X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP)
  DB-->>U: compteur
  alt trop de tentatives (1a)
    U-->>G: 429, Retry-After
    G-->>C: 429
    C-->>V: réessayer plus tard
  else sous la limite
    opt clés de Google absentes du cache ou kid inconnu
      U->>Go: lire le JWKS de Google
      Go-->>U: clés publiques
    end
    U->>U: vérifier signature, iss, aud parmi les clients d'IADAF, exp
    U->>DB: consommer le nonce s'il est connu, inutilisé, d'usage connexion et de moins de 5 min
    DB-->>U: consommé, ou aucune ligne
    alt jeton d'identité ou nonce invalide (2a)
      U-->>G: 401
      G-->>C: 401
      C-->>V: connexion refusée
    else Google ne déclare pas l'adresse vérifiée (3a)
      U-->>G: 403, adresse non vérifiée chez Google
      G-->>C: 403
      C-->>V: connexion refusée
    else compte rattaché à cet identifiant Google
      U->>DB: remplacer la photo, ouvrir la session (famille, jeton de rafraîchissement)
      DB-->>U: session enregistrée
      U->>U: signer le jeton d'accès (RS256)
      U-->>G: 200 jeton d'accès, jeton de rafraîchissement
      G-->>C: 200
      C-->>V: connecté
    else compte sans mot de passe ni identifiant, même adresse (3b)
      U->>DB: rattacher l'identifiant si aucun n'est encore rattaché, remplacer la photo, ouvrir la session (une transaction)
      DB-->>U: session enregistrée
      U->>U: signer le jeton d'accès (RS256)
      U-->>G: 200 jeton d'accès, jeton de rafraîchissement
      G-->>C: 200
      C-->>V: connecté
    else compte à mot de passe, même adresse (3c)
      U-->>G: 409, compte à mot de passe
      G-->>C: 409
      C-->>V: se connecter avec son mot de passe (UC2) ou le réinitialiser (UC4)
    else compte rattaché à un autre identifiant, même adresse (3d)
      U-->>G: 403, refus sans dire qu'un compte existe
      G-->>C: 403
      C-->>V: connexion refusée, contact des mentions légales
    else aucun compte à cette adresse
      U->>DB: créer le compte (adresse vérifiée, identifiant, nom et photo de Google) et ouvrir la session (une transaction)
      DB-->>U: compte et session enregistrés
      U->>U: signer le jeton d'accès (RS256)
      U-->>G: 200 jeton d'accès, jeton de rafraîchissement
      G-->>C: 200
      C-->>V: connecté
    end
  end
```

## Notes

- Règles (cas dans l'ordre, ce qui est recopié de Google, durées, débit) : spec UC3, § Comptes et
  mots de passe, § Jetons et sessions, § Limitation de débit et § Conservation ; ce diagramme ne
  les répète pas.
- Noms des routes et codes : proposés selon l'ADR-0003 (R1, R2), fixés avec le code de l'étape 3.
  `POST /api/auth/google/nonce` et `POST /api/auth/google` sont des actions (200), même quand la
  connexion crée le compte. Erreurs : 401 jeton invalide ; 403 preuve refusée (3a, 3d) ; 409
  conflit d'état (3c).
- Le nonce est consommé avant les cas : un jeton d'identité ne sert qu'une fois, même refusé
  ensuite (3a à 3d).
- Deux limites distinctes (spec § Limitation de débit) : « Nonce Google » sur la première route,
  « Connexion Google » sur la seconde ; leurs valeurs sont fixées à l'étape 3.
- Clés de Google : gardées en cache selon leur `Cache-Control` ; un `kid` inconnu relit le JWKS
  une fois. Google injoignable sans clé en cache : 503, aucune session.
- Concurrence : l'identifiant Google et l'adresse normalisée sont uniques en base. Deux premières
  connexions simultanées donnent un compte ; la seconde relit le compte et tombe dans « compte
  rattaché à cet identifiant ». Le rattachement de 3b n'écrit que si aucun identifiant n'est
  rattaché : une seule fois.
- Ni le nom ni l'adresse ne sont modifiés après la création (spec UC3, pas 4) ; seule la photo
  l'est.
- Aucun jeton Google n'est gardé : le jeton d'identité sert à la vérification, puis est oublié.
- `user-service` ou la base indisponible : 503, aucune session.
- Données personnelles qui traversent : jeton d'identité (identifiant Google, adresse, nom,
  photo : client → gateway → `user-service`, jamais gardé) ; identifiant, adresse, nom et photo
  gardés dans le compte (T1) ; IP (`X-Forwarded-For`, compteurs T5). Repris dans
  `06-data-flow.md`.
