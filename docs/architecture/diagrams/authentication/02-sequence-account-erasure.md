# Diagramme de séquence — authentication — effacement du compte

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC7 ; § Jetons et
> sessions ; § Limitation de débit ; § Conservation)
> **ADR liés** : ADR-0002 (questions 3 et 10), ADR-0003 (R1, R2 ; PR #204)
> **Réalise** : UC7 ; les pas 4 et 5 rejoués par UC9 · **Voir aussi** : `01a-use-case-account.md`,
> `02-sequence-google-sign-in.md` (vérification d'un jeton d'identité), `03-component.md`

## Contexte

Comment `user-service` orchestre l'effacement d'un compte : services d'abord, compte en dernier,
puis un second passage. État visé après l'étape 5 de l'ADR-0002 (comptes copiés) ; jusque-là, le
front efface et `deploy/replay-erasures.sh` rejoue. Pour un compte sans mot de passe, la preuve
est un jeton d'identité Google obtenu par le client avec un nonce de `user-service` (ADR-0002,
question 3). Le mobile appelle `api.<domaine>` directement, avec les mêmes messages à partir de
la gateway.

## Diagrammes

Trois diagrammes : la preuve Google (compte sans mot de passe seulement), l'effacement, le second
passage. Les gardes d'un `alt` sont évaluées dans l'ordre.

### Preuve Google (pas 1, compte sans mot de passe)

```mermaid
sequenceDiagram
  title sd — UC7 Effacer son compte, preuve Google (backend)
  actor Ut as Utilisateur
  participant C as client (front côté serveur, ou mobile)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant Go as Google

  Ut->>C: effacer mon compte
  C->>G: POST /api/auth/account/erasure-nonce (jeton d'accès)
  G->>U: POST /api/auth/account/erasure-nonce (jeton d'accès)
  U->>DB: remplacer le nonce d'effacement du compte (empreinte SHA-256, usage effacement, 5 min)
  DB-->>U: fait
  U-->>G: 200, nonce
  G-->>C: 200, nonce
  C->>Go: authentification (nonce, prompt=select_account)
  Go-->>Ut: choix du compte
  alt annulation ou refus chez Google
    Go-->>C: refus
    C-->>Ut: rien n'est effacé
  else accord
    Go-->>C: jeton d'identité (identifiant, nonce, date d'émission)
    Note over C: preuve envoyée avec la demande d'effacement : diagramme suivant
  end
```

### Effacement (pas 1 à 6)

```mermaid
sequenceDiagram
  title sd — UC7 Effacer son compte (backend)
  actor Ut as Utilisateur
  participant F as front (relais web)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant S as service[i] (ai, démarches, documents)

  Ut->>F: effacer mon compte, preuve d'identité
  F->>G: DELETE /api/auth/account (jeton d'accès, preuve)
  G->>U: DELETE /api/auth/account (jeton d'accès, preuve)
  U->>DB: identifiant au journal des effacements ?
  DB-->>U: oui ou non
  alt déjà effacé : nouvelle demande (ADR-0002, question 10)
    U-->>G: 204, sans demander de preuve
    G-->>F: 204
    F-->>Ut: compte effacé et cookies effacés
  else compte présent
  U->>DB: compter l'essai (par compte)
  DB-->>U: compteur
  alt 2b trop d'essais
    U-->>G: 429, Retry-After
    G-->>F: 429
    F-->>Ut: réessayer plus tard
  else sous la limite
    U->>U: vérifier la preuve (empreinte du compte, ou jeton Google comme dans UC3)
    opt preuve Google
      U->>DB: consommer le nonce s'il est connu, inutilisé, d'usage effacement, de ce compte et de moins de 5 min
      DB-->>U: consommé, ou aucune ligne
    end
    alt 2a preuve fausse, pas récente ou d'un autre compte
      U-->>G: 403, rien n'est effacé
      G-->>F: 403
      F-->>Ut: preuve refusée, rien n'est effacé
    else preuve acceptée
      U->>DB: supprimer les jetons de rafraîchissement du compte
      DB-->>U: fait
      loop chaque service
        U->>U: signer un jeton account:erase (RS256, 60 s)
        U->>S: effacer les données du compte (account:erase)
        S-->>U: 2xx, ou échec
      end
      alt un service a échoué (4a)
        U-->>G: échec (5xx), compte gardé
        G-->>F: échec
        F-->>Ut: échec, compte gardé, recommencer
      else tous ont réussi
        U->>DB: une transaction : compte, droits aux packs, prospection, journal, tâche du second passage
        DB-->>U: validée, ou annulée (5a)
        U-->>G: 204, ou échec (5xx) si annulée
        G-->>F: même code
        F-->>Ut: compte effacé et cookies effacés, ou échec
      end
    end
  end
  end
```

### Second passage (pas 7)

```mermaid
sequenceDiagram
  title sd — UC7 Second passage d'effacement (backend)
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant S as service[i] (ai, démarches, documents)
  actor Op as Exploitant

  Note over U,DB: 20 minutes après la transaction
  U->>DB: prendre une tâche due
  DB-->>U: tâche (identifiant du compte)
  loop chaque service
    U->>U: signer un jeton account:erase (RS256, 60 s)
    U->>S: effacer les données du compte (account:erase)
    S-->>U: 2xx, ou échec
  end
  alt tous ont réussi
    U->>DB: tâche supprimée
    DB-->>U: fait
  else un service a échoué (7a)
    U->>DB: tâche reprogrammée, essai compté
    DB-->>U: fait
    U-)Op: alerte (effacement à la main si l'échec dure)
  end
```

## Notes

- Règles (preuve d'identité, délai, données conservées) et extensions 2a, 2b, 4a, 5a, 7a : spec
  UC7 ; débit : spec § Limitation de débit ; ce diagramme ne les répète pas. Les noms de routes
  sont fixés à l'étape 3, comme le chemin vers les services (par la gateway ou en direct).
- Preuve Google (spec UC7, Preuve d'identité) : signature, `iss`, `aud` et `exp` comme dans UC3 ;
  émise il y a moins de 5 minutes (`iat`) ; `sub` égal à l'identifiant Google du compte connecté ;
  nonce consommé, d'usage effacement et de ce compte. Un seul nonce d'effacement par compte : un
  nouveau remplace le précédent, ce qui borne les nonces sans limite de débit propre (proposé,
  fixé avec le code de l'étape 3).
- Route du nonce proposée selon l'ADR-0003 (R1, R2) : `POST /api/auth/account/erasure-nonce`,
  action (200), jeton d'accès exigé.
- Un jeton `account:erase` par appel : un service lent ne fait pas expirer le jeton du suivant.
- La tâche du second passage est écrite dans la même transaction que la suppression du compte :
  pas de compte effacé sans second passage programmé.
- Données personnelles qui traversent : preuve (mot de passe ou jeton Google, jamais gardée) ;
  identifiant du compte (vers les services, au journal et dans la tâche du second passage, T8).
  Repris dans `06-data-flow.md`.
- Un service répond 200 avec le nombre de lignes effacées (ADR-0003, effacement `/me`) :
  `user-service` accepte toute réponse 2xx.
- Nouvelle demande après un effacement réussi : 204 si l'identifiant est au journal des
  effacements, sans preuve (ADR-0002, question 10).
