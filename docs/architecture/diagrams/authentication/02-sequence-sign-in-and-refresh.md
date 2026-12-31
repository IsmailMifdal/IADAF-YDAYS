# Diagramme de séquence — authentication — connexion et renouvellement

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC2 ; § Comptes et
> mots de passe ; § Jetons et sessions ; § Limitation de débit)
> **ADR liés** : ADR-0002
> **Réalise** : UC2 ; le renouvellement de session d'UC2 et UC3 · **Voir aussi** :
> `01a-use-case-account.md`, `03-component.md`, `05-state-refresh-token.md`

## Contexte

Comment `user-service` ouvre une session après un mot de passe, puis la renouvelle sans mot de
passe. Ne couvre pas l'échange avec Google (UC3, `02-sequence-google-sign-in.md` ; le client
obtient le jeton d'identité, ADR-0002, question 3) ni le jeton anonyme
(`02-sequence-anonymous-token.md`). Côté web, le front relaie ; le mobile appelle `api.<domaine>`
directement, avec les mêmes messages à partir de la gateway.

## Diagrammes

Deux scénarios, un diagramme chacun. Les gardes d'un `alt` sont évaluées dans l'ordre.

### Connexion

```mermaid
sequenceDiagram
  title sd — UC2 Se connecter avec un mot de passe (backend)
  actor V as Visiteur
  participant F as front (relais web)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)

  V->>F: adresse e-mail, mot de passe
  F->>G: POST /api/auth/login (X-Forwarded-For)
  G->>U: POST /api/auth/login (X-Forwarded-For)
  U->>DB: compter l'essai (empreintes HMAC de l'IP et de l'adresse normalisée)
  DB-->>U: compteurs
  alt trop d'essais
    U-->>G: 429, Retry-After
    G-->>F: 429
    F-->>V: réessayer plus tard
  else sous la limite
    U->>DB: lire le compte par adresse normalisée
    DB-->>U: compte ou rien
    U->>U: bcrypt (empreinte du compte, sinon hash factice au même coût)
    alt mot de passe juste, adresse vérifiée
      U->>DB: créer la famille et le jeton de rafraîchissement (empreinte SHA-256)
      DB-->>U: session enregistrée
      U->>U: signer le jeton d'accès (RS256)
      U-->>G: 200 jeton d'accès, jeton de rafraîchissement
      G-->>F: 200
      F-->>V: cookies httpOnly, connecté
    else mot de passe juste, adresse non vérifiée
      U-->>G: 403, adresse à confirmer
      G-->>F: 403
      F-->>V: confirmer l'adresse, demander un nouveau lien
    else pas de compte, compte Google seul ou mot de passe faux
      U-->>G: 401, même message, même temps
      G-->>F: 401
      F-->>V: identifiants refusés
    end
  end
```

### Renouvellement

```mermaid
sequenceDiagram
  title sd — Renouveler la session (succès d'UC2, UC3) (backend)
  participant F as front (relais web)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)

  Note over F,U: le jeton d'accès a expiré
  F->>G: POST /api/auth/refresh (jeton de rafraîchissement, X-Forwarded-For)
  G->>U: POST /api/auth/refresh (X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP)
  DB-->>U: compteur
  alt trop d'essais
    U-->>G: 429, Retry-After
    G-->>F: 429
    Note over F: garde les cookies, réessaie après Retry-After
  else sous la limite
    U->>DB: si encore valide et inutilisé, le marquer et créer le suivant (une transaction)
    DB-->>U: nouveau jeton, ou état trouvé (utilisé, expiré, inconnu)
    alt nouveau jeton créé
      U->>U: signer le jeton d'accès (RS256)
      U-->>G: 200 nouveaux jetons
      G-->>F: 200 nouveaux jetons
      Note over F: remplace les cookies
    else déjà utilisé
      U->>DB: révoquer toute la famille
      DB-->>U: fait
      U-->>G: 401
      G-->>F: 401
      Note over F: efface les cookies, renvoie vers la connexion
    else inconnu ou expiré
      U-->>G: 401
      G-->>F: 401
      Note over F: efface les cookies, renvoie vers la connexion
    end
  end
```

## Notes

- Règles (durées, débit, hash factice, familles) : spec § Comptes et mots de passe, § Jetons et
  sessions et § Limitation de débit ; ce diagramme ne les répète pas. Les noms de routes sont
  fixés à l'étape 3.
- La transaction conditionnelle rend le renouvellement sûr en concurrence : de deux requêtes avec
  le même jeton, une seule le marque ; l'autre tombe dans « déjà utilisé ».
- `user-service` ou la base indisponible : 503, aucune session ouverte.
- Données personnelles qui traversent : adresse e-mail et mot de passe (visiteur → front →
  gateway → `user-service`) ; IP (`X-Forwarded-For`, compteurs T5) ; jetons (cookies `httpOnly`
  côté web). Repris dans `06-data-flow.md`.
- Deux renouvellements simultanés : le front n'en lance qu'un par session, dans son proxy, et
  partage la paire (ADR-0002, question 2) ; un jeton réutilisé révoque toujours sa famille.
