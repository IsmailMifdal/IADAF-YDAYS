# Diagramme de cas d'utilisation — authentication — comptes et connexion

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (UC1, UC2, UC3, UC4, UC7)
> **ADR liés** : ADR-0002
> **Réalisé par** : `02-sequence-sign-in-and-refresh.md`,
> `02-sequence-anonymous-token.md`, `02-sequence-account-erasure.md`, `02-sequence-sign-up.md`,
> `02-sequence-password-reset.md`, `02-sequence-google-sign-in.md`
> **Voir aussi** : `01b-use-case-billing-and-consent.md`, `03-component.md`,
> `../overview/01-use-case-overview.md`

## Contexte

Ce que les personnes font avec leur compte, sur le site ou l'application mobile : le sujet est
IADAF entier. UC8 et UC9 y figurent parce que l'ADR-0002 les change (jeton anonyme, rejeu par
`user-service`). Achats, prospection et export : `01b-use-case-billing-and-consent.md`.

Le renouvellement de session et le second passage d'effacement ne sont pas des cas d'utilisation :
personne ne les déclenche. Le premier relève du succès d'UC2 et UC3 ; le second est un pas
d'UC7.

## Diagramme

```mermaid
---
title: uc — IADAF — comptes et connexion
---
flowchart LR
  Visitor["👤 Visiteur"]
  EndUser["👤 Usager"]
  Operator["👤 Exploitant"]
  GoogleIdP["«actor» Google (fournisseur d'identité)"]
  MailService["«actor» Service d'e-mail"]
  subgraph SUBJECT ["IADAF"]
    subgraph Account ["Domaine compte"]
      UC1(["UC1 Créer un compte avec un mot de passe"])
      UC2(["UC2 Se connecter avec un mot de passe"])
      UC3(["UC3 Se connecter avec Google"])
      UC4(["UC4 Réinitialiser un mot de passe oublié"])
      UC5(["UC5 Changer son mot de passe"])
      UC6(["UC6 Se déconnecter de tous ses appareils"])
      UC10(["UC10 Se déconnecter de cet appareil"])
      UC11(["UC11 Consulter et modifier son profil"])
      UC7(["UC7 Effacer son compte"])
    end
    subgraph Assistant ["Domaine assistant"]
      UC8(["UC8 Utiliser l'assistant sans compte"])
    end
    subgraph Operations ["Domaine exploitation"]
      UC9(["UC9 Restaurer une sauvegarde sans faire revenir les comptes effacés"])
    end
  end
  Visitor --- UC1
  Visitor --- UC2
  Visitor --- UC3
  Visitor --- UC4
  Visitor --- UC8
  EndUser --- UC5
  EndUser --- UC6
  EndUser --- UC10
  EndUser --- UC11
  EndUser --- UC7
  Operator --- UC9
  Operator --- UC7
  UC3 --- GoogleIdP
  UC7 --- GoogleIdP
  UC1 --- MailService
  UC4 --- MailService
  UC5 --- MailService
```

## Notes

Règles (jetons, mots de passe, débit, conservation) : spec § Règles communes. Chaque ligne ne dit
que l'objectif et le résultat.

| UC | Objectif | Acteur | Résultat observable |
|---|---|---|---|
| UC1 | Créer un compte avec un mot de passe, l'adresse e-mail confirmée par un lien reçu par e-mail (spec UC1) | Visiteur | Compte à l'adresse vérifiée ; connexion possible |
| UC2 | Se connecter avec un mot de passe (spec UC2) | Visiteur | Connecté |
| UC3 | Se connecter avec Google (spec UC3) | Visiteur | Connecté |
| UC4 | Réinitialiser un mot de passe oublié par un lien reçu par e-mail (spec UC4) | Visiteur | Nouveau mot de passe ; toutes les sessions révoquées ; titulaire prévenu |
| UC5 | Changer son mot de passe en donnant l'actuel (compte à mot de passe) | Usager | Nouveau mot de passe ; toutes les sessions révoquées, celle-ci comprise ; titulaire prévenu |
| UC6 | Se déconnecter de tous ses appareils | Usager | Toutes les sessions révoquées |
| UC10 | Se déconnecter de cet appareil | Usager | Cet appareil n'a plus de session ; les autres restent ouvertes |
| UC11 | Consulter son profil (nom, adresse, mode de connexion, date de création) et modifier son nom | Usager | Profil à jour |
| UC7 | Effacer son compte et ses données (RGPD, art. 17) après une preuve d'identité (spec UC7) | Usager | Compte et données effacés, sauf ce que la loi ou la sécurité garde (spec UC7) ; identifiant au journal des effacements |
| UC8 | Discuter, traduire ou analyser un document sans compte | Visiteur | Réponse de l'assistant ; rien n'est rattaché à un compte |
| UC9 | Exporter le journal des effacements, restaurer une sauvegarde, puis rejouer le journal exporté | Exploitant | Aucun compte effacé ne revient |

- Usager : la personne qui a une session, « End user » du glossaire (« Utilisateur » avant le
  2026-12-31).
- Visiteur et usager : deux rôles d'une même personne, avant et après la connexion ; pas de
  généralisation.
- Pas d'« inclure : s'authentifier » : la connexion est un objectif (UC2, UC3) ; UC5, UC6, UC7,
  UC10 et UC11 ont une session pour précondition.
- Acteurs secondaires d'UC7 : Google, par qui un compte sans mot de passe prouve son identité ;
  l'exploitant, alerté si le second passage échoue (spec UC7, 7a).
- UC1, UC2, UC3, UC4 et UC7 ont un texte abrégé dans la spec ; les autres tiennent en une ligne ici.
- Hors ADR-0002, en tâches Linear : changer son adresse e-mail (RGPD, art. 16), voir ses
  appareils connectés, second facteur.
