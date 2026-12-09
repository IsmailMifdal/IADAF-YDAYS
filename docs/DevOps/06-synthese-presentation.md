# 06 — Synthèse pour la présentation du 14 janvier 2027

> Support de discours pour le pôle DevOps : une diapositive par section. Chiffres au 9 décembre 2026, commit `c0c70d8`. Chaque chiffre renvoie à sa source.

## 1. Le message en une phrase

IA-DAF part d'une **base de sécurité solide**. L'audit, outillé et contre-vérifié, ne trouve **aucune vulnérabilité critique dans le code** et **aucun P0**. Il reste des **preuves d'exploitation à apporter** (sauvegardes, AIPD) et une **surface exposée à mettre à jour** (Caddy).

## 2. Ce qui est déjà bien fait

- Une seule porte d'entrée en production : Caddy, en HTTPS automatique, avec CSP à nonce et en-têtes de sécurité. La CI vérifie qu'aucun autre port n'est publié.
- Des jetons internes de 60 secondes, revalidés par chaque service. Un compte PostgreSQL par service, limité à son schéma.
- Des pièces d'identité chiffrées en AES-256-GCM. Des sauvegardes chiffrées, avec un test de restauration scripté.
- Des images multi-stage, sans compilateur ; **Hadolint : 0 erreur sur 8 Dockerfiles**. **Trivy : aucun secret** dans le dépôt.
- Une CI qui teste, scanne et publie par SHA, puis déploie après approbation du porteur. Protections vérifiées par l'API GitHub.

## 3. Démarche : un audit, puis un contre-audit

| Étape | Méthode | Résultat |
|---|---|---|
| Phase 1 | Lecture statique de tout le dépôt | 61 constats, dont 3 P0 |
| Phase 2 | Hadolint et Trivy (versions épinglées par digest), API GitHub en lecture seule, relecture critique | **66 constats actifs, 0 P0** : 14 reclassés, 1 faux positif, 1 doublon, 7 nouveaux |

Leçon de méthode : un contrôle **invisible** depuis le dépôt n'est pas une **faille**. Les 3 P0 de la phase 1 étaient des points non vérifiables. Une fois vérifiés, les réglages GitHub se sont révélés en grande partie en place.

Sources : [01-contre-audit.md](01-contre-audit.md), [02-hadolint-report.md](02-hadolint-report.md), [03-trivy-report.md](03-trivy-report.md).

## 4. Ce que les outils ont révélé

| Constat | Mesure | Gravité réelle |
|---|---|---|
| Caddy, seul conteneur exposé, a 5 correctifs de retard | Trivy : 1 CRITICAL (bibliothèque non utilisée par Caddy), 40 HIGH dont 28 dans le binaire | **P1** : correction d'une ligne |
| Caddy tourne en root, sans durcissement | `docker inspect` | P1 / P2 |
| Dépendances Python encore vulnérables à HEAD | chromadb (sans correctif, mode embarqué), pypdf (7 HIGH de déni de service) | P2 |
| Le scan Trivy ne bloque pas la fusion d'une PR | API GitHub | P2 |
| Images locales du 28/10 : 2 CRITICAL Next.js, 333 CVE noyau dans l'ai-service | Trivy | **Déjà corrigé à HEAD** (Next 16.4.3, ISM-115) |

## 5. Démonstration proposée : avant / après

1. `trivy image caddy:2.11.4-alpine` → 1 CRITICAL, 40 HIGH.
2. Après QW-01 → nouvelle image, nouveau résultat (à mesurer le jour même, sans l'annoncer d'avance).
3. Une PR dont l'image échoue au scan, **bloquée** après QW-04.
4. Hadolint : 0 erreur ; correction de DL3045 en une ligne.

Voir [05-quick-wins.md](05-quick-wins.md).

## 6. Ce qui reste avant d'ouvrir au public (Go/No-Go)

| Condition | État |
|---|---|
| Restauration réussie depuis la copie hors serveur | À prouver (T02) |
| AIPD validée | En préparation (T03) |
| Caddy à jour et durci | À faire (T27, T04) |
| Supervision et alerte testée | À construire (T12) |
| Runbook d'incident et notification CNIL | À écrire (T13) |
| Protections GitHub | Vérifiées en lecture seule, à confirmer par un administrateur (T01) |

## 7. Ce qui demande un arbitrage du porteur

- Clé asymétrique pour les jetons internes (DEC-1).
- Eureka : authentifier ou supprimer (DEC-2).
- user-service : retirer ou brancher (DEC-3).
- Contrôles GitHub plus stricts et second approbateur de production (DEC-4).
- **Publication des rapports d'audit sur un dépôt public** (DEC-8).

Détails : [roadmap § 3](../devops/audit/07-roadmap-v1.md#3-décisions-à-faire-valider-par-le-porteur-du-projet).

## 8. Limites à annoncer honnêtement

- Les scans d'images portent sur des constructions **du 28 octobre**, antérieures au commit audité. Un rescan à HEAD est prévu (QW-08).
- Une CVE détectée n'est pas une CVE exploitable : l'exploitabilité n'a pas été démontrée.
- Non testé : le serveur lui-même (TLS, ports, crons, sauvegardes distantes). Non lus : les réglages GitHub réservés aux administrateurs.
- Analyse des dépendances du dépôt (`trivy fs`) interrompue par la limitation de débit de Maven Central.
