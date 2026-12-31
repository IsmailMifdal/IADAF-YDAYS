# Diagramme de déploiement — authentication — production, état cible de l'ADR-0002

> **Feature** : ISM-107 (sous ISM-111), GitHub #142
> **Spécifications** : aucune (règles métier sans effet sur le déploiement)
> **ADR liés** : ADR-0002 (Décision : Clients hors navigateur, IP du client, Paiement, E-mails ;
> Plan de migration, étapes 3, 3 bis, 5 et 6)
> **Réalise** : aucun UC directement (où tournent les composants) · **État actuel** :
> `../architecture/08-deployment-current.md` · **Voir aussi** :
> `03-component.md`, `06-data-flow.md`, `docker-compose.prod.yml`, `deploy/Caddyfile`,
> `DEPLOYMENT.md`

## Contexte

Où tournent les composants en production une fois l'étape 6 de l'ADR-0002 livrée, et par quels
chemins ils se parlent. Un serveur, Docker Compose, un seul réseau. Ce qui change avec
l'ADR-0002 : un second bloc Caddy, `api.<domaine>` ; les sorties vers Stripe, Google et SMTP
partent de `user-service` au lieu du front ; le front ne joint plus PostgreSQL (étapes 5 et 6).
Hors champ : `staging` (serveur à part, mêmes conteneurs, accès restreint ;
`api.recette.<domaine>` derrière un en-tête secret, ADR-0002, question 8) et `local` (sans
Caddy, ports sur la boucle locale) ; les volumes ; le téléchargement des modèles et l'OCR
d'`ai-service`.

## Diagramme

```mermaid
---
title: dep — IADAF (prod), état cible après l'étape 6 de l'ADR-0002
---
flowchart LR
  subgraph Pc ["«device» poste"]
    Nav["«executionEnvironment» navigateur"]
  end
  subgraph Phone ["«device» téléphone"]
    MobApp["«artifact» application mobile (Flutter)"]
  end
  Ops["«device» poste de l'exploitant, runner GitHub Actions"]
  subgraph Srv ["«device» serveur de production (VPS, UE)"]
    subgraph Dk ["«executionEnvironment» Docker Engine et Compose — réseau iadaf-network"]
      Caddy["«artifact» caddy:2.11.4-alpine — site et api.#lt;domaine#gt;"]
      Front["«artifact» iadaf-frontend:IMAGE_TAG :3000"]
      GW["«artifact» iadaf-api-gateway:IMAGE_TAG :8080"]
      Disc["«artifact» iadaf-discovery-service:IMAGE_TAG :8761"]
      US["«artifact» iadaf-user-service:IMAGE_TAG :8081"]
      Others["«artifact» iadaf-{demarches,document,analytics}-service:IMAGE_TAG"]
      AI["«artifact» iadaf-ai-service:IMAGE_TAG :8086"]
      Prov["«artifact» postgres:16-alpine — db-provision, au démarrage"]
      Pg[("«artifact» postgres:16-alpine :5432 — un schéma et un rôle par service")]
    end
  end
  Stripe["«device» Stripe"]
  Google["«device» Google"]
  Smtp["«device» serveur SMTP"]
  LLM["«device» fournisseur LLM"]
  Acme["«device» Let's Encrypt"]
  Ghcr["«device» GHCR, registre d'images"]
  S3["«device» stockage objet, sauvegardes"]

  Nav ---|"HTTPS :443, site"| Caddy
  Nav ---|"HTTPS :443, paiement"| Stripe
  Nav ---|"HTTPS :443, connexion"| Google
  MobApp ---|"HTTPS :443, api.#lt;domaine#gt;"| Caddy
  MobApp ---|"HTTPS :443, connexion"| Google
  Caddy ---|"HTTPS :443, api.#lt;domaine#gt;, notification"| Stripe
  Ops ---|"SSH :22"| Srv
  Caddy ----|"HTTP :80 et HTTPS :443, ACME"| Acme
  Caddy ---|"HTTP :3000"| Front
  Caddy ---|"HTTP :8080, api.#lt;domaine#gt;"| GW
  Front ---|"HTTP :8080"| GW
  GW ---|"HTTP :8081"| US
  GW ---|"HTTP :8082, :8083, :8085"| Others
  GW ---|"HTTP :8086 ; ai-service → gateway :8080"| AI
  GW ---|"HTTP :8761, enregistrement et registre"| Disc
  US ---|"HTTP :8761, enregistrement"| Disc
  Others ---|"HTTP :8761, enregistrement"| Disc
  AI ---|"HTTP :8761, enregistrement"| Disc
  Prov ---|"PostgreSQL :5432, compte d'administration"| Pg
  US ---|"PostgreSQL :5432"| Pg
  Others ---|"PostgreSQL :5432"| Pg
  AI ---|"PostgreSQL :5432"| Pg
  US -----|"HTTPS :443"| Stripe
  US -----|"HTTPS :443, clés publiques"| Google
  US -----|"SMTPS :465, SMTP_URL"| Smtp
  AI -----|"HTTPS :443"| LLM
  Srv ---|"HTTPS :443, images"| Ghcr
  Srv ----|"HTTPS :443, copie chiffrée"| S3
```

## Notes

- Entrées du serveur : 22 (SSH), 80 (redirection et validation Let's Encrypt), 443 en TCP et
  UDP (`DEPLOYMENT.md`, pare-feu). Seul Caddy publie des ports ; les autres conteneurs n'ont que
  le réseau interne.
- Un seul réseau, sans segmentation : tout conteneur joint tout autre, Caddy compris ; seules
  protections internes : un compte par schéma et la vérification des jetons.
- `api.<domaine>` : bloc sans CORS ni `/actuator`, pour le mobile et Stripe ; le site passe par
  le front (ADR-0002, ligne « Clients hors navigateur »). Caddy fixe `X-Forwarded-For`
  (ADR-0002, ligne « IP du client »).
- Caddy ne dépend plus du front pour démarrer (`depends_on` retiré à l'étape 3, ADR-0002) :
  `api.<domaine>` répond même front arrêté.
- Google : le client obtient le jeton d'identité, `user-service` le vérifie (ADR-0002,
  question 3).
- Points uniques de défaillance : un seul `user-service`, `discovery-service` et PostgreSQL ;
  `user-service` est sur le chemin de la connexion, de l'assistant sans compte et du dépôt de
  pièces (ADR-0002, Conséquences).
- Sauvegardes : registre T8 et `docs/rgpd/sous-traitants.md`.
