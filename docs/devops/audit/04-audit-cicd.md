# 04 — Audit CI/CD et supply chain

> Branche `207-audit-docker-devops`, commit `c0c70d8`. Workflows : [`ci.yml`](../../../.github/workflows/ci.yml), [`deploy.yml`](../../../.github/workflows/deploy.yml), [`release.yml`](../../../.github/workflows/release.yml), [`e2e.yml`](../../../.github/workflows/e2e.yml), [`kb-sync.yml`](../../../.github/workflows/kb-sync.yml). Scripts : [`deploy/`](../../../deploy/).
> Les réglages GitHub (protections de branches et de tags, environnements, visibilité des paquets GHCR, secret scanning, Dependabot alerts) ne sont **pas visibles dans le dépôt** : ils sont classés « Non vérifiable statiquement ».

## 1. Vue d'ensemble du pipeline

```mermaid
flowchart LR
  PR["pull_request (toutes branches)"] --> FE["frontend<br/>tsc, eslint, build,<br/>bundle check, npm audit"]
  PR --> JV["java<br/>mvn verify"]
  PR --> PY["python<br/>pytest + Postgres"]
  PR --> DP["deploy files<br/>shellcheck, compose config,<br/>caddy validate"]
  FE & JV & PY & DP --> IMG["images (x8)<br/>buildx, Trivy CRITICAL bloquant,<br/>Trivy HIGH informatif"]
  IMG -->|"push develop/main"| GHCR["GHCR :sha<br/>(+ :latest sur main)"]
  GHCR --> SHIP["ship → deploy.yml<br/>develop → staging<br/>main → prod (approbation)"]
  SHIP --> SSH["SSH: git checkout sha<br/>deploy/deploy.sh"]
  SSH --> BK["backup.sh"] --> UP["compose up --wait"] --> SMK["smoke-test.sh"]
  TAG["tag vX.Y.Z"] --> REL["release.yml<br/>retag images, release notes"]
  CRON1["cron 03:00"] --> E2E["e2e.yml<br/>stack dev complète,<br/>tests/e2e, CSP navigateur"]
  CRON2["cron lundi"] --> KB["kb-sync.yml<br/>PR fiches service-public"]
```

## 2. Analyse par workflow

### `ci.yml`

| Élément | Constat | Preuve |
|---|---|---|
| Déclencheurs | `pull_request` (toutes branches) + `push` sur `dev_v1`, `develop`, `main` | [`#L10-L13`](../../../.github/workflows/ci.yml#L10-L13) |
| Permissions | `contents: read` global ; `packages: write` limité au job `images` ✅ | [`#L15-L16`](../../../.github/workflows/ci.yml#L15-L16), [`#L143-L145`](../../../.github/workflows/ci.yml#L143-L145) |
| Concurrence | annule les PR obsolètes, jamais les runs de branches permanentes ✅ | [`#L21-L23`](../../../.github/workflows/ci.yml#L21-L23) |
| Actions tierces | toutes épinglées par SHA de commit avec version en commentaire ✅ | ex. [`#L33-L34`](../../../.github/workflows/ci.yml#L33-L34) |
| Images d'outils | `koalaman/shellcheck:v0.11.0`, `caddy:2.11.4-alpine`, `aquasec/trivy:0.74.0` épinglées par **tag** seulement | [`#L108`](../../../.github/workflows/ci.yml#L108), [`#L129`](../../../.github/workflows/ci.yml#L129), [`#L175`](../../../.github/workflows/ci.yml#L175) |
| Tests obligatoires avant image | `needs: [frontend, java, python, deploy]` ✅ | [`#L141`](../../../.github/workflows/ci.yml#L141) |
| Contrôles frontend | `tsc`, `eslint`, build de prod, absence de contenu payant dans le bundle, `npm audit --omit=dev --audit-level=high` ✅ | [`#L39-L55`](../../../.github/workflows/ci.yml#L39-L55) |
| Contrôles déploiement | shellcheck des scripts, résolution du Compose de prod avec toutes les variables, **frontend sans port publié**, validation du Caddyfile prod et recette ✅ | [`#L99-L137`](../../../.github/workflows/ci.yml#L99-L137) |
| Build | `docker/build-push-action` avec `load: true`, cache GHA par service | [`#L163-L171`](../../../.github/workflows/ci.yml#L163-L171) |
| Scan | Trivy `--severity CRITICAL --ignore-unfixed --exit-code 1` (bloquant) ; HIGH en informatif | [`#L172-L182`](../../../.github/workflows/ci.yml#L172-L182) |
| Publication | `docker push :sha` sur develop et main ; `:latest` sur main | [`#L183-L197`](../../../.github/workflows/ci.yml#L183-L197) |
| Déploiement | workflow réutilisable `deploy.yml`, `secrets: inherit` | [`#L201-L208`](../../../.github/workflows/ci.yml#L201-L208) |

### `deploy.yml`

- `workflow_call` (depuis la CI) et `workflow_dispatch` (redéploiement, retour arrière) ✅ ; `environment: staging|prod` (approbation **déclarée** dans la doc, non vérifiable) ; concurrence par environnement sans annulation ✅.
- Validation du SHA, `StrictHostKeyChecking=yes` avec `known_hosts` fourni en secret ✅ ([`#L57-L64`](../../../.github/workflows/deploy.yml#L57-L64)).
- Si `DEPLOY_HOST` est vide : `exit 0` avec une simple notice ([`#L53-L56`](../../../.github/workflows/deploy.yml#L53-L56)). Le pipeline est vert alors que rien n'a été déployé.
- Commande distante : `git fetch` + `git checkout $GITHUB_SHA` + `deploy/deploy.sh`. Le serveur exécute les scripts du commit déployé.

### `deploy/deploy.sh`

- Réécrit `IMAGE_TAG`, `docker compose pull` (abandon propre si les images manquent), **sauvegarde avant mise à jour** (sauf `DEPLOY_BACKUP=0`), `up -d --wait --remove-orphans`, smoke test externe ✅ ([`deploy.sh`](../../../deploy/deploy.sh)).
- En cas d'échec après le démarrage : affiche une **indication** de retour arrière (`rollback_hint`), **sans retour arrière automatique** ([`#L73-L84`](../../../deploy/deploy.sh#L73-L84)). La nouvelle version reste en service.
- Images tirées par tag, sans vérification de digest ni de signature.

### `release.yml`

- Tag `vX.Y.Z` validé (regex + ancêtre de `main`), retag des images existantes par `imagetools create` (pas de reconstruction) ✅, notes de version générées. Permissions `contents: write` + `packages: write` limitées au job ✅.
- La protection des tags `v*` (« seuls les administrateurs ») est **non vérifiable statiquement**.

### `e2e.yml`

- Nuit et manuel ; stack complète **avec l'override de dev** (`docker compose up --build`), secrets jetables, suite `tests/e2e`, test CSP dans Chrome, `down -v` systématique ✅.
- Il n'est **pas** un prérequis au déploiement et ne teste pas la surcouche de prod (images GHCR + Caddy + limites mémoire).

### `kb-sync.yml`

- Hebdomadaire ; `contents: write` + `pull-requests: write` au niveau du workflow ; `git push --force` sur la branche `kb-sync` ; ouvre une PR relue par un humain ✅. Les PR ouvertes par `GITHUB_TOKEN` ne déclenchent pas la CI (documenté).

## 3. Inventaire des contrôles de sécurité

| Contrôle | État | Détail |
|---|---|---|
| Tests unitaires et d'intégration | ✅ Implémenté | Java (`mvn verify`), Python (`pytest` + Postgres), TypeScript (`tsc`, `eslint`) |
| Tests de sécurité E2E | ✅ Implémenté (nuit) | `tests/e2e/security.sh`, `tests/browser/csp-check.mjs` |
| Scan d'images (Trivy) | ✅ Partiel | CRITICAL corrigeable bloquant ; HIGH non bloquant ; pas d'export SARIF ; pas de re-scan planifié des images publiées |
| Audit des dépendances npm | ✅ Implémenté | `npm audit --omit=dev --audit-level=high` |
| Audit des dépendances Maven / Python | ⚠️ Indirect | Couvert seulement par Trivy sur l'image (JAR et paquets Python présents dans l'image) ; pas d'`osv-scanner`, de `pip-audit` ni d'OWASP Dependency-Check |
| Lint Dockerfile (Hadolint) | ❌ Absent | Aucune occurrence dans le dépôt |
| Lint shell (ShellCheck) | ✅ Implémenté | `deploy/*.sh`, entrypoint |
| Validation Compose et Caddy | ✅ Implémenté | |
| SAST (CodeQL, Semgrep) | ❌ Absent du dépôt | « Default setup » CodeQL dans GitHub Settings : non vérifiable |
| Détection de secrets | ❌ Absent du dépôt | Pas de gitleaks ou trufflehog ; secret scanning et push protection GitHub : non vérifiables |
| Mises à jour automatiques (Dependabot, Renovate) | ❌ Absent | Pas de `.github/dependabot.yml` ni de `renovate.json` |
| SBOM | ❌ Absent | |
| Signature d'images (cosign) | ❌ Absent | |
| Provenance (SLSA, attestations) | ❌ Absent | `load: true` + `docker push` ne produit pas d'attestation buildx |
| Déploiement par digest | ❌ | Par tag SHA (tags GHCR mutables) |
| Épinglage des actions par SHA | ✅ Implémenté | |
| Moindre privilège `GITHUB_TOKEN` | ✅ Implémenté | |
| Approbation avant prod | ✅ Déclaré | Environnement `prod`, non vérifiable statiquement |
| Sauvegarde avant mise à jour | ✅ Implémenté | `deploy.sh` |
| Smoke test après déploiement | ✅ Implémenté | 14 contrôles externes |
| Retour arrière | ⚠️ Manuel | Redéploiement d'un SHA ou d'un tag ; restauration de la base si une migration a eu lieu |
| Séparation staging / prod | ✅ Déclaré | Serveurs, clés, Stripe et environnements distincts (doc) ; non vérifiable |

## 4. Politique de tags et digests

- Tags publiés : `:<sha40>` (develop et main), `:latest` (main, avant approbation), `:vX.Y.Z` (release).
- Production : `IMAGE_TAG=<sha>` écrit par `deploy.sh` ; fallback `latest` dans le Compose (CMP-06).
- Aucune immuabilité : un porteur de `packages: write` peut réécrire `:<sha>`. Aucun digest n'est enregistré ni vérifié.

## 5. Risques supply chain (synthèse)

1. **Dépendances amont non verrouillées** : images de base (DOCK-01), Python transitif (DOCK-05), scripts npm (DOCK-06).
2. **Images d'outils CI par tag** : Trivy, ShellCheck et Caddy pourraient changer sous le même tag (CI-09).
3. **Pas d'intégrité de bout en bout** : ni SBOM, ni signature, ni provenance, ni déploiement par digest (CI-02).
4. **Vulnérabilités HIGH tolérées sans suivi** et images publiées jamais rescannées (CI-01).
5. **Chemin CI → serveur** : clé SSH sans commande forcée, compte `deploy` équivalent root (CI-10).

## 6. Constats

| ID | Priorité | Composant | Problème | Preuve | Impact | Recommandation | Statut CSV |
|---|---|---|---|---|---|---|---|
| CI-01 | ~~P1~~ **P2** | Scan d'images | Trivy ne bloque que les CRITICAL corrigeables ; les HIGH ne sont que journalisés ; pas de SARIF (onglet Security) ; pas de `.trivyignore` justifié ; aucun re-scan planifié des images déployées | [`ci.yml#L172-L182`](../../../.github/workflows/ci.yml#L172-L182) | Des HIGH exploitables partent en prod sans décision tracée ; une CVE publiée après le déploiement n'est jamais détectée | Bloquer aussi HIGH corrigeable, avec une liste d'exceptions datée et revue (`.trivyignore` + justification) ; upload SARIF ; workflow planifié quotidien qui scanne les images `:<sha>` en prod | Aucun CSV disponible |
| CI-02 | ~~P1~~ **P2** | Intégrité des artefacts | Ni SBOM, ni signature, ni provenance ; push par `docker push` d'une image chargée localement ; déploiement par tag mutable, sans vérification | [`ci.yml#L163-L197`](../../../.github/workflows/ci.yml#L163-L197), [`deploy.sh#L64`](../../../deploy/deploy.sh#L64) | Impossible de prouver que l'image en prod est celle testée ; un tag réécrit sur GHCR serait déployé | `build-push-action` avec `push: true`, `provenance: mode=max`, `sbom: true` après le scan (ou `actions/attest-build-provenance`) ; `cosign sign` keyless (OIDC, `id-token: write`) ; enregistrer le digest et déployer `image@sha256` ; `cosign verify` ou `gh attestation verify` sur le serveur | Aucun CSV disponible |
| CI-03 | ~~P1~~ **P2** | Validation | La suite E2E (sécurité, CSP, parcours) n'est pas un prérequis au déploiement et ne teste que la configuration de dev ; la surcouche de prod n'est jamais démarrée en CI | [`e2e.yml#L5-L8`](../../../.github/workflows/e2e.yml#L5-L8), [`#L41-L42`](../../../.github/workflows/e2e.yml#L41-L42) | Une régression de sécurité ou de configuration prod (limites mémoire, Caddy, absence d'override) n'est vue qu'en recette, voire en prod | Exécuter E2E avant `ship` sur `develop` et `main` (ou exiger un E2E vert du SHA) ; ajouter une variante E2E sur `docker-compose.prod.yml` (images du SHA, domaine `localhost`, `SMOKE_INSECURE=1`) | Aucun CSV disponible |
| CI-04 | ~~P1~~ **P2** | Déploiement | Aucun retour arrière automatique : si la stack n'est pas « healthy » ou si le smoke test échoue, la nouvelle version reste en service ; migrations Flyway et Alembic irréversibles | [`deploy.sh#L73-L84`](../../../deploy/deploy.sh#L73-L84), [`DEPLOYMENT.md#L312-L317`](../../../DEPLOYMENT.md#L312-L317) | Service dégradé jusqu'à une intervention humaine ; retour arrière complexe si le schéma a changé | Retour arrière automatique vers `PREVIOUS` quand aucune migration n'est présente ; migrations « expand/contract » rétrocompatibles ; runbook chronométré ; alerte sur échec du job | Aucun CSV disponible |
| CI-05 | ~~P0~~ **P2** | Réglages GitHub | **Non vérifiable statiquement** : protection des branches `dev_v1`/`develop`/`main` (CI requise, reviews, pas de force push), règles d'environnement `prod` (reviewers, branches autorisées), protection des tags `v*`, visibilité des paquets GHCR, secret scanning et push protection | Affirmé dans [`DEPLOYMENT.md#L297-L300`](../../../DEPLOYMENT.md#L297-L300), [`#L340-L341`](../../../DEPLOYMENT.md#L340-L341) | Sans ces règles, tout push sur `main` part en prod sans approbation, et un tag `v*` peut être posé par n'importe quel contributeur | Capture ou export des réglages (`gh api repos/{owner}/{repo}/rulesets`, `…/environments`) joint au dossier de mise en production ; critère Go/No-Go | Aucun CSV disponible |
| CI-06 | P2 | Lint Dockerfile | Hadolint absent | Aucune occurrence | Régressions de bonnes pratiques non détectées | Job `hadolint` (action épinglée par SHA) avec seuil `warning`, sur les 8 Dockerfiles | Aucun CSV disponible |
| CI-07 | P2 | SAST et secrets | Pas d'analyse statique ni de détection de secrets dans la CI | Aucune occurrence de CodeQL, Semgrep, gitleaks | Failles de code et secrets commités non détectés automatiquement (un export Keycloak avec secret est déjà présent, SEC-08) | CodeQL (java, python, javascript-typescript) ; gitleaks sur PR et sur l'historique ; activer secret scanning et push protection | Aucun CSV disponible |
| CI-08 | P2 | Mises à jour | Ni Dependabot ni Renovate : les SHA d'actions, les images de base, Maven, pip et npm ne sont pas proposés à la mise à jour | Pas de `.github/dependabot.yml` | Dépendances et actions épinglées qui vieillissent ; correctifs de sécurité appliqués tard | `dependabot.yml` (écosystèmes `github-actions`, `docker`, `maven`, `pip`, `npm`), regroupements, cooldown cohérent avec la règle « versions mûres » de `SECURITY.md` | Aucun CSV disponible |
| CI-09 | P2 | Images d'outils CI | Trivy, ShellCheck et Caddy lancés par `docker run` sur un tag, sans digest ; base Trivy téléchargée à chaque run | [`ci.yml#L108`](../../../.github/workflows/ci.yml#L108), [`#L129`](../../../.github/workflows/ci.yml#L129), [`#L175`](../../../.github/workflows/ci.yml#L175) | Incohérent avec l'épinglage SHA des actions ; dépendance à la disponibilité du registre de la base Trivy | Épingler par digest, ou utiliser `aquasecurity/trivy-action` épinglée par SHA avec cache de la base | Aucun CSV disponible |
| CI-10 | P2 | Accès serveur | La clé SSH de la CI n'est pas limitée par `command="…"` (la doc ne prévoit que `restrict`) ; le compte `deploy` appartient au groupe `docker` (équivaut à root) ; le serveur stocke un jeton GitHub « classic » `read:packages` en clair dans `~/.docker/config.json` | [`deploy.yml#L62-L64`](../../../.github/workflows/deploy.yml#L62-L64), [`DEPLOYMENT.md#L77`](../../../DEPLOYMENT.md#L77), [`#L130-L133`](../../../DEPLOYMENT.md#L130-L133), [`#L330-L332`](../../../DEPLOYMENT.md#L330-L332) | Fuite du secret `DEPLOY_SSH_KEY` = contrôle total du serveur | `command="/opt/iadaf/deploy/ci-entry.sh",restrict` avec le SHA en argument validé ; jeton à granularité fine ou paquets publics ; rotation documentée des clés | Aucun CSV disponible |
| CI-11 | ~~P2~~ **P3** | Déploiement | Succès silencieux quand `DEPLOY_HOST` est vide | [`deploy.yml#L53-L56`](../../../.github/workflows/deploy.yml#L53-L56) | Faux sentiment de déploiement ; une variable supprimée par erreur passe inaperçue | Échouer (`exit 1`) pour `prod`, ou au moins pour `prod` une fois l'environnement déclaré « actif » | Aucun CSV disponible |
| CI-12 | P3 | `kb-sync.yml` | `contents: write` au niveau du workflow et `push --force` ; nécessite l'autorisation « Allow GitHub Actions to create pull requests » | [`kb-sync.yml#L16-L18`](../../../.github/workflows/kb-sync.yml#L16-L18), [`#L49`](../../../.github/workflows/kb-sync.yml#L49) | Portée de jeton plus large que nécessaire (limitée par la relecture de la PR) | Permissions au niveau du job ; envisager une GitHub App dédiée qui déclenche la CI | Aucun CSV disponible |
| CI-13 | ~~P3~~ **faux positif** | Cache de build | `cache-to: type=gha` également sur `pull_request` | [`ci.yml#L170-L171`](../../../.github/workflows/ci.yml#L170-L171) | Risque théorique d'empoisonnement de cache entre branches (portée GHA limitée) | Écrire le cache uniquement sur `push` vers les branches permanentes | Aucun CSV disponible |
| CI-14 | P3 | Robustesse | Pas de `timeout-minutes` sauf pour E2E (défaut GitHub : 360 min) | [`ci.yml`](../../../.github/workflows/ci.yml), [`deploy.yml`](../../../.github/workflows/deploy.yml) | Un job bloqué (SSH, build) consomme des minutes et retient la file `deploy-<env>` | Timeouts explicites (ex. 30 min pour un build, 25 min pour le déploiement) | Aucun CSV disponible |

## 7. Recommandations pour la V1 (ordre conseillé)

1. Vérifier et documenter les réglages GitHub (CI-05). Prérequis Go/No-Go.
2. Trivy : seuil HIGH, SARIF et re-scan planifié (CI-01).
3. Push par buildx avec SBOM et provenance, signature cosign, déploiement par digest (CI-02).
4. E2E obligatoire avant `ship` et variante prod (CI-03).
5. Retour arrière automatique sans migration et alerte d'échec (CI-04).
6. Hadolint, CodeQL, gitleaks, Dependabot (CI-06 à CI-08).
7. Commande forcée SSH et jeton GHCR à granularité fine (CI-10).

## Contre-audit (phase 2, 9 décembre 2026)

Relecture critique détaillée dans [`docs/DevOps/01-contre-audit.md`](../../DevOps/01-contre-audit.md). Les identifiants sont conservés ; une priorité barrée indique la valeur de phase 1.

| ID | Phase 1 | Phase 2 | Motif |
|---|---|---|---|
| CI-01 | P1 | ~~P1~~ **P2** | Reclassé P2 : politique cohérente et documentée ; enjeu confirmé par Trivy (CRITICAL sans correctif de chromadb non bloquée, images publiées jamais rescannées). |
| CI-02 | P1 | ~~P1~~ **P2** | Reclassé P2 ; confirmé par observation : manifestes GHCR sans attestation ni SBOM. |
| CI-03 | P1 | ~~P1~~ **P2** | Reclassé P2 : amélioration du processus, 4 jeux de tests déjà requis sur chaque PR. |
| CI-04 | P1 | ~~P1~~ **P2** | Reclassé P2 : disponibilité ; retour arrière manuel documenté, sauvegarde avant chaque déploiement. |
| CI-05 | P0 | ~~P0~~ **P2** | Reclassé P2 : en grande partie vérifié par l'API GitHub (contrôles requis, environnement `prod` avec approbation, ruleset de tags). Résiduel non vérifiable sans droit d'administration ; écarts vérifiés isolés dans CI-15. |
| CI-11 | P2 | ~~P2~~ **P3** | Reclassé P3 : comportement voulu et documenté ; un `::warning::` suffit. |
| CI-13 | P3 | ~~P3~~ **faux positif** | Faux positif : le cache GitHub Actions écrit depuis une PR est limité à la référence de la PR et illisible depuis `develop` et `main`. |

**Nouveaux constats** (preuves et recommandations dans le contre-audit) :

| ID | Priorité | Constat |
|---|---|---|
| CI-15 | P2 | Jobs « Image … » (scan Trivy) absents des contrôles requis ; protection de branches en `non_admins` (contournable par un administrateur) |
