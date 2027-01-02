# Diagramme de composants — architecture — analytics-service

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `../procedures/01-use-case.md` (UC20, UC30)
> **ADR liés** : ADR-0001 (étape 1, faite)
> **Réalise** : UC30, comptage d'UC20 ; UC23 dans la cible · **Voir aussi** :
> `../procedures/02-sequence-document-check.md`, `04-class-data-model.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : l'intérieur d'`analytics-service`, depuis que l'ADR-0001
(étape 1) l'a réduit aux compteurs anonymes. Flèches pleines : dépendances de code ; `runtime:` :
appels réseau.

## Diagramme

```mermaid
---
title: cmp — analytics-service, niveau composants (état actuel)
---
flowchart LR
  AI["ai-service, par la passerelle"]
  Front["front, par la passerelle"]
  subgraph Web ["bord web"]
    Ctrl["DocumentCheckStatsController — catégorie et statut d'une liste fermée, nom de contrôle au format imposé"]
    Sec["SecurityConfig, InternalJwt"]
    Exc["GlobalExceptionHandler, SecurityExceptionHandler"]
  end
  Jdbc["NamedParameterJdbcTemplate (Spring)"]
  Pg[("PostgreSQL — schéma analytics")]
  AI -.->|"runtime: résultat d'un contrôle"| Ctrl
  Front -.->|"runtime: contrôle contesté"| Ctrl
  Ctrl --> Jdbc
  Jdbc -.->|"runtime: SQL, ajouter un au compteur du jour"| Pg
```

## Notes

- Pas de couche service ni d'entité : une seule classe écrit et lit deux tables de compteurs.
- La lecture des totaux demande le droit `analytics:read`, qu'aucun jeton de l'application ne
  porte : l'écran des statistiques (UC23) n'existe pas encore.
- Rien ici n'identifie une personne : ni compte, ni document, ni valeur lue.
