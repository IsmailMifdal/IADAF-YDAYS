# Diagramme de cas d'utilisation — authentication — achats, prospection et droits sur les données

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC12 ;
> § Règles communes pour UC14 et UC15)
> **ADR liés** : ADR-0002 (étape 3 bis : packs, prospection et ventes passent à `user-service`)
> **Voir aussi** : `01a-use-case-account.md`, `03-component.md`,
> `../billing/02-sequence-pack-purchase.md`, `../overview/01-use-case-overview.md`

## Contexte

Les objectifs qui suivent le compte dans `user-service` sans être la connexion : acheter un pack,
laisser son adresse pour la prospection, exercer ses droits sur ses données. Comptes et
connexion : `01a-use-case-account.md`. La notification de Stripe n'est pas un cas
d'utilisation : c'est le pas d'UC12 où Stripe confirme le paiement.

## Diagramme

```mermaid
---
title: uc — IADAF — achats, prospection et droits sur les données
---
flowchart LR
  Visitor["👤 Visiteur"]
  EndUser["👤 Usager"]
  Stripe["«actor» Stripe (paiement)"]
  Operator["👤 Exploitant"]
  subgraph SUBJECT ["IADAF"]
    subgraph Billing ["Domaine achats"]
      UC12(["UC12 Acheter un pack"])
      UC13(["UC13 Consulter ses achats"])
    end
    subgraph Consent ["Domaine vie privée"]
      UC14(["UC14 Laisser son e-mail pour être tenu informé"])
      UC15(["UC15 Se désinscrire des e-mails de prospection"])
      UC16(["UC16 Exporter ses données"])
    end
  end
  EndUser --- UC12
  EndUser --- UC13
  EndUser --- UC16
  Visitor --- UC14
  Visitor --- UC15
  UC12 --- Stripe
  UC12 --- Operator
```

## Notes

| UC | Objectif | Acteur | Résultat observable |
|---|---|---|---|
| UC12 | Acheter un pack (spec UC12) | Usager | Accès ouvert dès que Stripe confirme le paiement |
| UC13 | Consulter ses achats (pack, montant, date, référence Stripe) | Usager | Historique affiché |
| UC14 | Laisser son adresse e-mail en cochant le consentement | Visiteur | Adresse enregistrée |
| UC15 | Se désinscrire par le lien de chaque e-mail de prospection | Visiteur | Adresse effacée |
| UC16 | Recevoir une copie de ses données dans un format réutilisable (RGPD, art. 15 et 20) | Usager | Fichier d'export |

- Règles d'UC14 et UC15 (prospection, débit, conservation) : spec § Règles communes.
- Acteurs secondaires d'UC12 : Stripe, qui confirme le paiement ; l'exploitant, à qui un
  remboursement est signalé (spec UC12, 5c, 6b, 6c).
- La page de désinscription et l'effacement existent ; aucun e-mail de prospection n'est encore
  envoyé.
- UC16 (à faire, tâche Linear) : aujourd'hui, demande à l'adresse de contact RGPD, réponse sous un
  mois (art. 12.3). Le cas la rendrait directe ; sa réalisation sort de l'ADR-0002.
- Limitation (art. 18), opposition hors prospection (art. 21.1) et rectification de l'adresse
  (art. 16, tâche Linear, voir `01a-use-case-account.md`) : par l'adresse de contact RGPD, à la
  main.
- Pas d'achat dans l'application mobile en première version (question Q11 de l'étude de design,
  tranchée par Ismail le 2026-12-25) : le pack s'achète sur le site, l'application en montre
  seulement l'état.
- Aujourd'hui, le front réalise UC12 seul : `../billing/02-sequence-pack-purchase.md`.
