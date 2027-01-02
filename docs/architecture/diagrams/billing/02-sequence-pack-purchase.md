# Diagramme de séquence — achats — acheter un pack

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `../../specs/authentication-use-cases.md` (UC12)
> **ADR liés** : ADR-0002 (étape 3 bis : la vente passe à `user-service`)
> **Réalise** : UC12 · **Voir aussi** : `../authentication/01b-use-case-billing-and-consent.md`,
> `../architecture/04-class-data-model.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : le front vend seul, sur le site, sans passer par la passerelle.
Deux séquences : ouvrir le paiement, puis recevoir la confirmation de Stripe. Les repères `3a` à
`6b` renvoient aux extensions d'UC12 dans la spécification.

## Diagramme 1 — ouvrir le paiement

```mermaid
sequenceDiagram
  title sd — UC12 Acheter un pack, pas 1 à 4 (état actuel)
  actor Us as Usager
  participant F as front (route /api/checkout)
  participant DB as PostgreSQL (schéma users)
  participant S as Stripe

  Us->>F: pack choisi, case cochée (accès immédiat, conditions de vente)
  alt pas de session
    F-->>Us: 401, se connecter
  else pack inconnu (3a)
    F-->>Us: 404
  else case non cochée (3b)
    F-->>Us: 400, cocher la case
  else demande valable
    F->>DB: l'usager a-t-il déjà ce pack, ou le pack « tous » ?
    DB-->>F: oui ou non
    alt déjà acheté (3c)
      F-->>Us: aller au pack, rien à payer
    else à acheter
      F->>S: créer la session de paiement (prix du catalogue, compte, pack, version des conditions, heure)
      alt Stripe en erreur (3d)
        S-->>F: erreur
        F-->>Us: 502, rien n'est payé
      else session créée
        S-->>F: adresse de la page de paiement
        F-->>Us: aller sur la page de Stripe
        alt abandon (4a)
          Us->>S: annuler
          S-->>Us: retour à la liste des packs, rien n'est payé
        else paiement
          Us->>S: payer
          S-->>Us: retour au site, sans valeur de preuve
        end
      end
    end
  end
```

## Diagramme 2 — recevoir la confirmation

```mermaid
sequenceDiagram
  title sd — UC12 Acheter un pack, pas 5 à 7 (état actuel)
  participant S as Stripe
  participant F as front (route /api/stripe/webhook)
  participant DB as PostgreSQL (schémas users, billing)
  actor Us as Usager

  S->>F: notification signée (session terminée)
  F->>F: vérifier la signature sur le corps brut
  alt signature absente ou fausse (5a)
    F-->>S: 400
  else session non payée (5b), ou compte ou pack illisible (5c)
    F-->>S: 200, rien n'est écrit
  else paiement confirmé
    F->>DB: inscrire la vente (clé : session Stripe)
    F->>DB: ouvrir l'accès au pack (unique par compte et pack)
    alt écriture impossible (6a, 6b)
      DB-->>F: erreur
      F-->>S: 500, Stripe réessaiera
    else écrit, ou déjà écrit (5d)
      DB-->>F: fait
      F-->>S: 200
      Us->>F: ouvrir le pack
      F-->>Us: pack ouvert
    end
  end
```

## Notes

- L'accès n'est ouvert que par la notification signée, jamais par le retour du navigateur.
- Sans clés Stripe dans la configuration, les deux routes répondent 503 : l'achat est fermé.
- Le prix vient toujours du catalogue du serveur, jamais de la requête.
- La vente est écrite d'abord et à part : elle est gardée même si l'accès échoue. Elle ne contient
  ni nom ni adresse, et reste 10 ans pour la comptabilité.
- **Écarts avec la spécification d'UC12, à corriger à l'étape 3 bis** :
  - 5c : la spécification inscrit la vente et signale un remboursement ; le code répond 200 et
    n'écrit rien ;
  - 6b (compte effacé entre-temps) : le code inscrit la vente, puis échoue sur l'accès et répond
    500 ; Stripe réessaie pour rien ;
  - 6c (deux paiements du même pack) : la seconde vente est inscrite, sans signaler le
    remboursement ;
  - 7a : si l'acheteur revient avant la notification, la page du pack le renvoie à la page de
    paiement, sans dire qu'un paiement est en cours de confirmation : il peut croire qu'il doit
    payer de nouveau.
- **Cible** (ADR-0002, étape 3 bis) : Stripe appelle `user-service` par `api.<domaine>` ; le front
  ne fait plus que demander la session de paiement.
- Pas d'achat dans l'application mobile en première version (décision du 2026-12-25).
