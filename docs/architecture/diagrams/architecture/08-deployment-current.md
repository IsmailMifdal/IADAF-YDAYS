# Diagramme de déploiement — architecture — production, état actuel

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : aucune
> **ADR liés** : ADR-0002 (cible : `../authentication/08-deployment-prod.md`)
> **Réalise** : aucun UC directement (où tournent les composants) · **Voir aussi** :
> `03d-component-containers-current.md`, `docker-compose.prod.yml`, `deploy/Caddyfile`,
> `DEPLOYMENT.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`) : la production telle que la décrivent `docker-compose.prod.yml`
et `DEPLOYMENT.md`. Un serveur, Docker Compose, un seul réseau. Ce diagramme décrit la
configuration ; il ne dit pas qu'un serveur tourne. Hors champ : la recette (serveur à part, mêmes
conteneurs), le poste de développement (sans Caddy) et les volumes.

## Diagramme

```mermaid
---
title: dep — IADAF (prod), état actuel
---
flowchart LR
  subgraph Pc ["«device» poste ou téléphone"]
    Nav["«executionEnvironment» navigateur"]
  end
  Ops["«device» runner GitHub Actions, poste de l'exploitant"]
  subgraph Srv ["«device» serveur de production (VPS, UE)"]
    Cron["«artifact» deploy/backup.sh, chaque nuit"]
    subgraph Dk ["«executionEnvironment» Docker Compose — réseau iadaf-network"]
      Caddy["«artifact» caddy:2.11.4-alpine"]
      Front["«artifact» iadaf-frontend :3000"]
      GW["«artifact» iadaf-api-gateway :8080"]
      Disc["«artifact» iadaf-discovery-service :8761"]
      Java["«artifact» iadaf-{user,demarches,document,analytics}-service :8081, :8082, :8083, :8085"]
      AI["«artifact» iadaf-ai-service :8086"]
      Prov["«artifact» db-provision (postgres:16-alpine), au démarrage"]
      Pg[("«artifact» postgres:16-alpine :5432")]
    end
  end
  Stripe["«device» Stripe"]
  Google["«device» Google"]
  Smtp["«device» serveur SMTP"]
  LLM["«device» fournisseur de LLM"]
  OCR["«device» fournisseur d'OCR (facultatif)"]
  HF["«device» Hugging Face, modèles"]
  Acme["«device» Let's Encrypt"]
  Ghcr["«device» GHCR, registre d'images"]
  S3["«device» stockage objet, sauvegardes"]

  Nav ---|"HTTPS :443, site"| Caddy
  Nav ---|"HTTPS :443, paiement"| Stripe
  Nav ---|"HTTPS :443, connexion"| Google
  Caddy ---|"HTTPS :443, notification"| Stripe
  Ops ---|"SSH :22"| Srv
  Caddy ---|"HTTP :80 et HTTPS :443, certificat"| Acme
  Caddy ---|"HTTP :3000"| Front
  Front ---|"HTTP :8080"| GW
  Front ---|"PostgreSQL :5432"| Pg
  Front ------|"HTTPS :443"| Stripe
  Front ------|"HTTPS :443"| Google
  Front ------|"SMTP"| Smtp
  GW ---|"HTTP :8761"| Disc
  GW ---|"HTTP :8081 à :8085"| Java
  GW ---|"HTTP :8086, et :8080 en retour"| AI
  Java ---|"HTTP :8761"| Disc
  AI ---|"HTTP :8761"| Disc
  Prov ---|"comptes et schémas"| Pg
  Java ---|"PostgreSQL :5432"| Pg
  AI ---|"PostgreSQL :5432"| Pg
  AI ----|"HTTPS :443"| LLM
  AI ----|"HTTPS :443"| OCR
  AI ----|"HTTPS :443, premier démarrage"| HF
  Cron ---|"copie de la base"| Pg
  Cron ---|"HTTPS :443, copie chiffrée, facultatif"| S3
  Srv ---|"HTTPS :443, images"| Ghcr
```

## Notes

- Seul Caddy publie des ports (80 et 443) ; les autres conteneurs n'ont que le réseau interne.
- **Ce qui change dans la cible** : Stripe, Google et SMTP sont joints par `user-service` ; le front
  ne parle plus à PostgreSQL ; `api.<domaine>` ouvre la passerelle à l'application mobile et à
  Stripe.
- Un seul exemplaire de chaque conteneur : l'arrêt de PostgreSQL, de la passerelle ou du front
  arrête le service.
- Les images sont construites et contrôlées par la CI ; rien n'est compilé sur le serveur.
- Mémoire : 512 Mo par service Java et pour le front, 384 Mo pour Eureka, 2 Go pour `ai-service`,
  1 Go pour PostgreSQL.
- La connexion avec Google et l'OCR sont facultatifs : sans leurs clés, le reste fonctionne.
