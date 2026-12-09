# Diagramme de séquence — authentication — réinitialisation du mot de passe

> **Feature** : ISM-155 (étape 3 de l'ADR-0002), ISM-164
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC4 ; § Comptes et
> mots de passe ; § Jetons et sessions ; § Limitation de débit ; § Conservation)
> **ADR liés** : ADR-0002, ADR-0003 (R1, R2, R4 ; PR #204)
> **Réalise** : UC4 · **Voir aussi** : `01a-use-case-account.md`, `02-sequence-sign-up.md`,
> `03-component.md`, `05-state-refresh-token.md`, `06-data-flow.md`

## Contexte

Comment `user-service` envoie un lien de réinitialisation sans révéler si l'adresse a un compte,
puis enregistre le nouveau mot de passe, vérifie l'adresse et révoque toutes les sessions. Le
lien pointe vers une page du client web (URL prise dans la configuration : spec § Comptes et mots
de passe). Côté web, le front relaie ; le mobile appelle `api.<domaine>` directement, avec les
mêmes messages à partir de la gateway.

## Diagrammes

Deux scénarios, un diagramme chacun. Les gardes d'un `alt` sont évaluées dans l'ordre.

### Demande

```mermaid
sequenceDiagram
  title sd — UC4 Réinitialiser un mot de passe, pas 1 et 2 (backend)
  actor V as Visiteur
  participant F as front (relais web)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant M as serveur SMTP

  V->>F: adresse e-mail
  F->>G: POST /api/auth/password-reset/request (langue, X-Forwarded-For)
  G->>U: POST /api/auth/password-reset/request (langue, X-Forwarded-For)
  U->>DB: compter l'essai (empreintes HMAC de l'IP et de l'adresse normalisée)
  DB-->>U: compteurs
  alt trop de demandes (2a)
    U-->>G: 429, Retry-After
    G-->>F: 429
    F-->>V: réessayer plus tard
  else sous la limite
    U-->>G: 200, même message pour tous
    G-->>F: 200
    F-->>V: consulter son courrier
    Note over U,M: après la réponse, rien de ce qui suit n'en change le contenu ni la durée
    U->>DB: lire le compte par adresse normalisée
    DB-->>U: compte ou rien
    alt compte à mot de passe, vérifié, ou non vérifié de moins de 7 jours
      U->>DB: annuler les liens précédents, créer le lien (empreinte SHA-256, langue, adresse vérifiée ou non à la demande) (une transaction)
      DB-->>U: lien enregistré
      U-)M: e-mail avec le lien, le nom seulement si l'adresse est vérifiée
    else pas de compte, compte Google seul, ou non vérifié de plus de 7 jours (2b)
      Note over U: rien n'est écrit ni envoyé
    end
  end
```

### Nouveau mot de passe

```mermaid
sequenceDiagram
  title sd — UC4 Réinitialiser un mot de passe, pas 3 à 5 (backend)
  actor V as Visiteur
  participant F as front (page de réinitialisation)
  participant G as api-gateway
  participant U as user-service
  participant DB as PostgreSQL (schéma accounts)
  participant M as serveur SMTP

  V->>F: ouvre le lien (jeton dans l'URL de la page)
  F-->>V: formulaire du nouveau mot de passe, aucun appel au backend
  V->>F: nouveau mot de passe
  F->>G: POST /api/auth/password-reset/confirm (jeton et mot de passe dans le corps, X-Forwarded-For)
  G->>U: POST /api/auth/password-reset/confirm (X-Forwarded-For)
  U->>DB: compter l'essai (empreinte HMAC de l'IP)
  DB-->>U: compteur
  alt trop de tentatives (4c)
    U-->>G: 429, Retry-After
    G-->>F: 429
    F-->>V: réessayer plus tard
  else mot de passe hors règles (4b)
    U-->>G: 400, règle non respectée (lien gardé)
    G-->>F: 400
    F-->>V: corriger le mot de passe
  else règles respectées
    U->>U: bcrypt du nouveau mot de passe (coût 12)
    U->>DB: si le lien est connu, inutilisé, de moins de 30 min, et le compte vérifié ou de moins de 7 jours : le consommer, enregistrer le mot de passe, marquer l'adresse vérifiée, annuler les autres liens du compte, révoquer toutes les sessions (une transaction)
    alt lien consommé
      DB-->>U: mot de passe changé
      U-->>G: 200, mot de passe changé
      G-->>F: 200
      F-->>V: mot de passe changé, se connecter (UC2)
      U-)M: e-mail d'alerte dans la langue du lien, le nom seulement si l'adresse était vérifiée à la demande (après la réponse)
      opt l'envoi échoue (5a)
        Note over U: échec journalisé, le changement tient
      end
    else inconnu, expiré ou déjà utilisé (4a)
      DB-->>U: aucune ligne modifiée
      U-->>G: 400, lien invalide
      G-->>F: 400
      F-->>V: faire une nouvelle demande
    end
  end
```

## Notes

- Règles (mot de passe, durées, débit, contenu des e-mails) : spec UC4, § Comptes et mots de
  passe, § Jetons et sessions, § Limitation de débit et § Conservation ; ce diagramme ne les
  répète pas.
- Noms des routes et codes : proposés selon l'ADR-0003 (R1, R2), fixés avec le code de l'étape 3.
  Les deux routes gardent les noms des routes actuelles du front (`/api/auth/password-reset/request`
  et `/confirm`) ; ce sont des actions (200).
- Même réponse, même temps (2b) : `user-service` répond dès que les compteurs passent, avant de
  lire le compte ; lecture, écriture du lien et e-mail viennent après, comme le front aujourd'hui.
- Le lien garde :
  - si l'adresse était vérifiée à la demande : l'e-mail d'alerte en dépend, alors que l'adresse
    est vérifiée au pas 4 (spec UC4, Règles) ;
  - la langue reçue à la demande, pour l'e-mail d'alerte.
- Le jeton du lien :
  - voyage dans le corps de la requête, jamais dans l'URL d'un appel au backend (ADR-0003, R4) ;
  - figure dans l'URL de la page : la page répond `Referrer-Policy: no-referrer`, et Caddy
    retire l'URI de ses journaux (ADR-0003, R4).
- Le mot de passe est contrôlé avant le lien : un mot de passe refusé (4b) ne consomme pas le
  lien, le visiteur réessaie avec le même.
- Au pas 4, plus aucun lien du compte n'est utilisable (spec UC4, Succès) : réinitialisation et
  confirmation de l'adresse.
- Un compte non vérifié de plus de 7 jours est traité comme sans compte, à la demande comme au
  pas 4, même avant la purge suivante (spec § Conservation).
- Révocation : les jetons de rafraîchissement du compte sont supprimés dans la même transaction ;
  un jeton d'accès déjà émis vit encore 15 minutes au plus (spec § Jetons et sessions ; états :
  `05-state-refresh-token.md`).
- `user-service` ou la base indisponible : 503 (la demande répond 503 seulement si les compteurs
  ne s'écrivent pas) ; mot de passe inchangé.
- Données personnelles qui traversent : adresse e-mail et nouveau mot de passe (visiteur → front
  → gateway → `user-service`) ; adresse, et nom si l'adresse était vérifiée, vers le serveur
  SMTP ; IP et adresse (`X-Forwarded-For`, compteurs T5) ; jeton du lien (boîte du visiteur →
  front → `user-service`, gardé en empreinte). Repris dans `06-data-flow.md`.
