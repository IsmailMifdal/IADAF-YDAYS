# Diagramme d'états — authentication — jeton de rafraîchissement

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : `docs/architecture/specs/authentication-use-cases.md` (§ Jetons et
> sessions ; § Conservation)
> **ADR liés** : ADR-0002 (Jeton de rafraîchissement ; questions 2 et 5)
> **Réalise** : cycle de vie des sessions : ouverture et renouvellement (UC1, UC2, UC3),
> révocation (UC4, UC5, UC6, UC7, UC9, UC10) · **Voir aussi** :
> `02-sequence-sign-in-and-refresh.md`, `03-component.md`

## Contexte

Le cycle de vie d'un jeton de rafraîchissement dans `user-service`. Un jeton est créé à la
connexion (nouvelle famille) ou par le rafraîchissement de son prédécesseur (même famille).
La révocation d'une famille est un événement reçu par chacun de ses jetons, pas une machine à
part. Durées et causes de révocation : spec § Jetons et sessions et § Conservation ; ce
diagramme ne les répète pas. Hors champ : le jeton d'accès et le jeton anonyme (sans ligne en
base), l'ordre des messages (`02-sequence-sign-in-and-refresh.md`).

## Diagramme

```mermaid
---
title: stm — jeton de rafraîchissement (user-service)
---
stateDiagram-v2
  [*] --> Actif
  Actif --> Utilise : rafraîchir / créer le successeur dans la famille
  Actif --> Expire : after(durée du jeton)
  Utilise --> Expire : after(durée du jeton)
  Utilise --> [*] : rafraîchir / révoquer la famille
  Actif --> [*] : famille révoquée / effacer
  Utilise --> [*] : famille révoquée / effacer
  Expire --> [*] : famille révoquée ou purge quotidienne / effacer

  Utilise : Utilisé
  Expire : Expiré
  note right of Expire
    rafraîchir / refuser, sans effet sur la famille
  end note
```

## Notes

- « Famille révoquée » : jeton réutilisé, déconnexion de cet appareil (sa famille) ou
  révocation de toutes les sessions du compte, dont l'effacement, ou de tous les comptes au rejeu
  après une restauration (UC9) (spec § Jetons et sessions).
- Une famille révoquée est effacée aussitôt (spec § Conservation) : un jeton présenté ensuite
  est inconnu, refusé, sans effet.
- Un jeton reste Utilisé jusqu'à son expiration, pour repérer la réutilisation, signe d'un
  vol ; chaque successeur repart pour sa propre durée.
- Après une révocation, le jeton d'accès déjà émis vit jusqu'à son expiration (spec § Jetons
  et sessions).
- Deux rafraîchissements simultanés : le front n'en lance qu'un par session et partage la paire
  (ADR-0002, question 2) ; la transition « Utilisé, rafraîchir » ne change pas.
- Restauration d'une sauvegarde : la commande de rejeu révoque toutes les familles (ADR-0002,
  question 5) ; aucune famille révoquée ni aucun jeton déjà utilisé ne revient.
