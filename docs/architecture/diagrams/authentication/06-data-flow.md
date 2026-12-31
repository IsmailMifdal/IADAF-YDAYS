# Diagramme de flux de données — authentication — données personnelles

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (§ Conservation ;
> rubriques « Données » des UC)
> **ADR liés** : ADR-0002 (Décision ; Protection des données dès la conception ; Questions
> ouvertes)
> **Réalise** : UC1 à UC15 (données personnelles) · **Voir aussi** : `03-component.md`,
> `02-sequence-sign-in-and-refresh.md`, `02-sequence-anonymous-token.md`,
> `02-sequence-account-erasure.md`, `02-sequence-sign-up.md`, `02-sequence-password-reset.md`,
> `02-sequence-google-sign-in.md`, `docs/rgpd/registre-des-traitements.md`

## Contexte

Quelles données personnelles entrent, où elles sont gardées et vers qui elles sortent, une fois
l'étape 6 de l'ADR-0002 livrée. Un diagramme de flux de données (DFD) n'est pas un diagramme
UML : il complète les séquences (l'ordre) et les composants (la structure). Niveau 1, sans
niveau 0 : le contexte C4 du README montre l'état actuel (redessiné aux étapes 3 et 5,
ADR-0002). Chaque flux porteur de données personnelles est marqué `PII:` (Personally
Identifiable Information) ou `SECRET:` (mot de passe, jeton, lien), en pointillés ; un flux sans
marque n'en porte pas. Les conditions générales de vente (CGV) sont citées par leur version. Les
lectures internes d'un dépôt par son processus sont omises. Hors champ : le contenu des
démarches et des pièces (T3 bis, T6, T7), sauf leur effacement ; les sauvegardes (T8, registre).

## Diagramme

```mermaid
---
title: DFD — authentication, état cible après l'étape 6 de l'ADR-0002 (niveau 1)
---
flowchart LR
  Pers["personne : visiteur ou titulaire du compte"]
  Ops["exploitant"]
  Google["Google"]
  Stripe["Stripe"]
  Mail["service d'e-mail"]
  LLM["fournisseur LLM"]
  subgraph Srv ["frontière de confiance — serveur IADAF"]
    P1(("1 Authentifier une personne"))
    P2(("2 Gérer le compte"))
    P3(("3 Vendre un pack"))
    P4(("4 Recueillir le consentement à la prospection"))
    P5(("5 Effacer un compte"))
    P6(("6 Limiter le débit"))
    P7(("7 Répondre à un visiteur"))
    D1[("D1 comptes, sessions, liens et nonces — T1")]
    D2[("D2 droits aux packs — T2")]
    D7[("D7 registre des ventes — T2")]
    D3[("D3 prospection — T4")]
    D4[("D4 compteurs de débit — T5")]
    D5[("D5 journal des effacements et second passage — T8")]
    D6[("D6 données des autres services — T3, T3 bis, T6")]
  end

  Pers -.->|"PII: adresse, nom ; SECRET: mot de passe, jeton de rafraîchissement"| P1
  Pers -.->|"SECRET: jeton d'identité Google ; PII: identifiant Google, adresse, nom, photo"| P1
  Google -->|"clés publiques"| P1
  P1 -.->|"SECRET: nonce Google"| Pers
  P1 -.->|"SECRET: jetons d'accès et de rafraîchissement"| Pers
  P1 -.->|"PII: adresse, nom, photo, identifiant Google ; SECRET: empreintes"| D1
  Pers -.->|"PII: nom, adresse ; SECRET: jeton d'accès, mot de passe, liens de confirmation et de réinitialisation"| P2
  P2 -.....->|"PII: nom, adresse ; SECRET: liens de confirmation et de réinitialisation"| Mail
  P2 -.->|"PII: profil ; SECRET: empreintes"| D1
  P2 -.->|"PII: profil"| Pers
  Pers -.->|"pack ; SECRET: jeton d'accès"| P3
  P3 -.....->|"PII: adresse, identifiant du compte, version des CGV, heure"| Stripe
  Stripe -.....->|"montant ; PII: identifiant du compte, session Stripe, e-mail et nom d'acheteur"| P3
  P3 -.->|"pack ; PII: identifiant du compte"| D2
  P3 -.->|"pack, montant ; PII: identifiant de session Stripe, CGV, date de renonciation"| D7
  P3 -.->|"PII: achats"| Pers
  P3 -.......->|"PII: identifiant de session Stripe, remboursement à faire"| Ops
  Pers -.->|"PII: adresse, consentement ; SECRET: jeton de désinscription"| P4
  P4 -.->|"PII: adresse, version du texte, date ; SECRET: jeton de désinscription"| D3
  P4 -.->|"PII: adresse (effacement, UC15)"| D3
  Pers -.->|"SECRET: jeton d'accès, preuve d'identité"| P5
  P5 -.->|"SECRET: nonce d'effacement"| Pers
  Google -->|"clés publiques"| P5
  P5 -.->|"PII: identifiant du compte (effacement) ; SECRET: nonce d'effacement"| D1
  P5 -.->|"PII: identifiant du compte (effacement)"| D2
  P5 -.->|"PII: identifiant du compte (effacement)"| D3
  P5 -.->|"PII: identifiant du compte"| D5
  P5 -.->|"PII: identifiant du compte (effacement) ; SECRET: jeton account:erase"| D6
  P5 -...->|"PII: identifiant du compte (alerte), journal des effacements"| Ops
  Ops -...->|"PII: journal exporté"| P5
  Pers -.->|"PII: IP, adresse de connexion, identifiant du compte"| P6
  P6 -.->|"PII: empreintes HMAC"| D4
  Pers -.->|"PII: question ou texte d'un document, parfois sensible ; SECRET: jeton anonyme"| P7
  P7 -.....->|"PII: question ou texte d'un document"| LLM
  LLM -.....->|"PII: réponse"| P7
  P7 -.->|"PII: réponse"| Pers
  P7 -.->|"PII: conversation"| D6
```

## Notes

- Traitement du registre de chaque flux externe : `Mail` et `Google` T1 ; `Stripe` et
  remboursement T2 ; `LLM` T3 ; débit T5 ; journal des effacements : T8, ligne « Droit à
  l'effacement ». Base légale, finalité, destinataires et durées : registre
  (`docs/rgpd/registre-des-traitements.md`) ; durées côté code : spec § Conservation.
- Sorties hors UE et garanties : `docs/rgpd/sous-traitants.md`, colonnes Localisation et
  Garantie de transfert.
- D7 est hors de l'effacement : spec UC7, données conservées. D5 garde l'identifiant du compte,
  pas son adresse (spec § Conservation).
- Jamais gardés : le mot de passe en clair, le jeton Google, la preuve d'identité ; les jetons
  de rafraîchissement et les liens le sont sous forme d'empreinte (spec § Jetons et sessions ; UC1, UC4).
  Stockage du jeton de désinscription : question ouverte (spec § Questions ouvertes).
- Compteurs de débit : chaque service qui limite garde les siens (ADR-0002, ligne « Limitation
  de débit ») ; D4 les regroupe.
- Échange avec Google : le client obtient le jeton d'identité et l'envoie (ADR-0002,
  question 3) ; les données d'identité passent par le client.
- E-mails de prospection : pas encore envoyés (`01b-use-case-billing-and-consent.md`) ; un flux
  `P4 → Mail` s'ajoutera alors.
