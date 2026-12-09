# 02 — Rapport Hadolint

> **Résultats réels**, obtenus le 9 décembre 2026 sur le commit `c0c70d8` (branche `207-audit-docker-devops`).
> Aucun Dockerfile n'a été modifié. Aucune exclusion n'a été ajoutée.

## 1. Outil et méthode

| Élément | Valeur |
|---|---|
| Outil | Hadolint **2.14.0** (« Haskell Dockerfile Linter 2.14.0 ») |
| Image | `hadolint/hadolint:v2.14.0@sha256:27086352fd5e1907ea2b934eb1023f217c5ae087992eb59fde121dce9c9ff21e` (officielle, épinglée par digest) |
| Installation | Aucune : conteneur jetable (`docker run --rm`), Dockerfile passé sur l'entrée standard, aucun montage du dépôt |
| Configuration | Configuration par défaut ; le dépôt n'a pas de `.hadolint.yaml` |
| Seuil | Tous les niveaux (`error`, `warning`, `info`, `style`) ; `--no-fail` pour obtenir chaque rapport |
| Sorties brutes | [`reports/hadolint/`](reports/hadolint/) (JSON, un fichier par Dockerfile) |

Commande, pour chaque Dockerfile :

```bash
docker run --rm -i hadolint/hadolint:v2.14.0@sha256:27086352fd5e1907ea2b934eb1023f217c5ae087992eb59fde121dce9c9ff21e \
  hadolint --no-fail --format json - < api-gateway/Dockerfile
```

## 2. Synthèse

| Dockerfile | Erreurs | Avertissements | Info / style | Règles |
|---|---|---|---|---|
| [`discovery-service/Dockerfile`](../../discovery-service/Dockerfile) | 0 | 1 | 0 | DL3018 (L25) |
| [`api-gateway/Dockerfile`](../../api-gateway/Dockerfile) | 0 | 1 | 0 | DL3018 (L25) |
| [`user-service/Dockerfile`](../../user-service/Dockerfile) | 0 | 1 | 0 | DL3018 (L26) |
| [`demarches-service/Dockerfile`](../../demarches-service/Dockerfile) | 0 | 1 | 0 | DL3018 (L25) |
| [`document-service/Dockerfile`](../../document-service/Dockerfile) | 0 | 1 | 0 | DL3018 (L25) |
| [`analytics-service/Dockerfile`](../../analytics-service/Dockerfile) | 0 | 1 | 0 | DL3018 (L25) |
| [`ai-service/Dockerfile`](../../ai-service/Dockerfile) | 0 | 3 | 0 | DL3008 (L6, L25), DL3045 (L15) |
| [`front/DockerFile`](../../front/DockerFile) | 0 | 0 | 0 | — |
| **Total** | **0** | **9** | **0** | 3 règles distinctes |

Les Dockerfiles sont propres au sens de Hadolint : **aucune erreur**, aucun avertissement sur les instructions à risque (pas de `ADD` distant, pas de `sudo`, pas de `latest`, pas de `cd` hors `WORKDIR`, `ENTRYPOINT`/`CMD` en forme exec). Les scripts `RUN`, analysés par le ShellCheck intégré à Hadolint, ne déclenchent aucune alerte.

## 3. Détail par règle

### DL3018 — `Pin versions in apk add` (6 occurrences, services Java)

| Fichier | Ligne | Instruction |
|---|---|---|
| `discovery-service`, `api-gateway`, `demarches-service`, `document-service`, `analytics-service` | L25 (L26 pour `user-service`) | `RUN apk upgrade --no-cache && apk add --no-cache curl && addgroup … && adduser …` |

- **Signification** : `apk add curl` installe la version de `curl` disponible au moment du build, sans version fixée.
- **Risque réel pour le projet** : **faible**. Le paquet sert uniquement au healthcheck. Épingler `curl=<version>` sur Alpine casse le build dès que la version disparaît du dépôt, ce qui arrive à chaque correctif de sécurité. C'est contradictoire avec le choix délibéré `apk upgrade` (correctifs appliqués au build).
- **Correction recommandée** : ne pas épingler la version du paquet. Traiter le vrai sujet, la reproductibilité, en épinglant **l'image de base par digest** (constat DOCK-01) ; ou supprimer `curl` et utiliser `wget` de busybox, déjà présent dans les images Alpine (constat DOCK-08), ce qui fait disparaître l'avertissement.
- **Classement** : pertinent sur le principe ; correction littérale déconseillée. Pas d'exclusion globale : si l'équipe garde `apk add curl`, une exclusion **ciblée** (`# hadolint ignore=DL3018` sur la ligne, avec la justification en commentaire) est préférable à une exclusion dans la configuration.

### DL3008 — `Pin versions in apt get install` (2 occurrences, ai-service)

| Ligne | Instruction | Étape |
|---|---|---|
| L6 | `apt-get install -y --no-install-recommends build-essential` | build |
| L25 | `apt-get install -y --no-install-recommends curl` (après `apt-get upgrade -y`) | runtime |

- **Signification** : paquets Debian installés sans version fixée.
- **Risque réel** : **faible**. L6 se trouve dans l'étape de build, absente de l'image finale. L25 n'installe que `curl`, pour le healthcheck. Comme pour DL3018, épingler les versions Debian contredirait `apt-get upgrade` et casserait les builds à chaque mise à jour de sécurité.
- **Correction recommandée** : base épinglée par digest (DOCK-01). Pour L25, remplacer `curl` par un healthcheck en Python (l'interpréteur est déjà présent) supprimerait le paquet et l'avertissement (DOCK-08).
- **Classement** : non applicable tel quel ; même traitement que DL3018.

### DL3045 — `COPY to a relative destination without WORKDIR set` (1 occurrence, ai-service)

| Ligne | Instruction | Étape |
|---|---|---|
| L15 | `COPY requirements.txt .` | build (aucun `WORKDIR` avant) |

- **Signification** : dans l'étape `build`, le fichier est copié dans le répertoire courant implicite (`/`), ce qui dépend de l'image de base.
- **Risque réel** : **aucun en sécurité**, faible en maintenabilité. L'étape `build` n'est pas livrée ; seul `/usr/local` est copié dans l'image finale.
- **Correction recommandée** : ajouter `WORKDIR /build` avant la ligne 15. Changement trivial et sans effet de bord : bon candidat de quick win (QW-03 dans [05-quick-wins.md](05-quick-wins.md)).
- **Classement** : pertinent, nouveau constat **DOCK-13 (P3)**.

## 4. Ce que Hadolint ne voit pas

Hadolint ne signale pas les points suivants, relevés par le contre-audit et par Trivy :

| Sujet | Constat | Source |
|---|---|---|
| Aucune instruction `USER` dans l'ai-service (démarrage en root, puis `setpriv`) | DOCK-03 | Lecture du code ; Trivy DS-0002 |
| Images de base non épinglées par digest (Hadolint ne contrôle que l'absence de tag et `latest`) | DOCK-01 | Lecture du code |
| `COPY . .` trop large dans l'ai-service | DOCK-04 | Lecture du code |
| Dépendances Python sans verrou ni hash | DOCK-05 | Lecture du code |
| Absence de `HEALTHCHECK` (défini dans Compose) | DOCK-09 | Trivy DS-0026 |

DL3002 (« Last USER should not be root ») ne se déclenche que si une instruction `USER root` existe ; l'absence totale de `USER` dans l'ai-service n'est donc pas détectée.

## 5. Recommandations

1. **Intégrer Hadolint à la CI** (constat CI-06), avec la même image épinglée, en échec sur `error` et en rapport sur `warning`, sur les 8 Dockerfiles. Attention : la détection automatique de fichiers ignore souvent `front/DockerFile` (casse non standard), qu'il faut donc lister explicitement.
2. **Ne pas créer de `.hadolint.yaml` qui ignore DL3008 et DL3018 globalement** : préférer des `# hadolint ignore=` en ligne, justifiés, ou supprimer `curl` (DOCK-08).
3. Corriger DL3045 (une ligne).
