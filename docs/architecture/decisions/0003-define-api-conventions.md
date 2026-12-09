# ADR-0003 — Conventions communes de l'API backend

- **Statut** : accepté (validé par Ismail le 2026-12-06, pull request #204)
- **Date** : 2026-11-26, mise à jour le 2026-12-04 (alignement sur l'ADR-0002)
- **Décideurs** : Ismail (porteur, responsable technique), Corentin, Benoît
- **Linear** : ISM-142 (epic PIL-21)
- **Entrée** : `../specs/api-route-inventory.md` (ISM-140), cité « inventaire » ci-dessous
- **Modifie** : l'ADR-0002, ligne « Routes du jeton anonyme » (retire `/api/ai/translate`) et
  séquence d'effacement (les services répondent 2xx, pas seulement 204 : R2)
- **Langue** : français, règle d'équipe du 2026-11-18 (consignée par la PR #196)

Une décision : les règles communes que suit chaque route REST (Representational State Transfer)
du backend (services Spring et `ai-service`), pour que la documentation OpenAPI (ISM-141,
ISM-143, ISM-144, ISM-146) et le contrat de l'API mobile (ISM-39) partent des mêmes conventions.

## Contexte

L'inventaire recense 36 routes backend sur `dev_v1` à `c0c70d8`. Constats qui motivent cet ADR :

1. **Données personnelles dans l'URL** : e-mail, langue, pays (`user-service`, 3 lignes),
   identifiant de compte (`DELETE /api/ai/users/{user_id}/data`), démarche suivie (`packSlug`,
   `type` : 4 lignes). La passerelle journalise chaque URI au niveau INFO (`LoggingFilter`).
2. **Pas de règle écrite** sur les chemins, les codes, la pagination ni le versionnage ;
   l'API mobile arrive (ADR-0002, ISM-39).
3. **Deux formats d'erreur** : `ProblemDetail` décidé par l'ADR-0001 (règle 1, étape 2,
   ISM-110) pour Spring ; `ai-service` renvoie `{"detail": "…"}` (`core/security.py`).
4. **Aucune documentation OpenAPI** côté Spring ; `ai-service` expose `/docs`, `/redoc` et
   `/openapi.json` sans jeton sur le port 8086.
5. **Routes sans appelant applicatif** : `POST /api/ai/translate`, `GET /actuator/health`
   (port 8086) ; `POST /api/ai/chat` double `chat/stream` (seul `PackWorkspace` l'appelle).

## Règles

### R1 — Ressources et chemins

- Chemin vu par la passerelle : `/api/<préfixe>/<ressource>[/{id}[/<sous-ressource>]]`, où
  `<préfixe>` est le préfixe de route du service dans la passerelle (`ai`, `demarches`,
  `documents`, `analytics` ; `auth` pour `user-service`, ADR-0002). Le préfixe peut servir de
  collection (`/api/demarches/{id}`). Exception : `/.well-known/` (RFC 8615), par exemple
  `GET /api/auth/.well-known/jwks.json`.
- Segments en minuscules, kebab-case, collections au pluriel (`/document-checks`).
- Les routes existantes gardent leurs noms (`demarches`, `etapes`, `statut`) : pas de
  renommage sans changement fonctionnel.
- Ressources de l'utilisateur courant : `/me`, l'identité vient du `sub` du jeton, jamais du
  chemin (modèle : `DELETE /api/demarches/me`, `DELETE /api/documents/me`).
- Variables de chemin, paramètres de requête et champs JSON des nouvelles routes en camelCase
  (`{documentId}`).
- Une action qui n'est pas une ressource reste un verbe sous la ressource, en `POST`
  (`POST /api/ai/documents/{document_id}/analyze`).

### R2 — Méthodes et codes

| Méthode | Usage | Succès |
|---|---|---|
| GET | lire, sans effet de bord | 200 |
| POST | créer, ou lancer une action | 201 + `Location` (création), 200 (action) |
| PUT | remplacer ou créer à un identifiant connu, idempotent | 200 avec le corps |
| PATCH | modifier un champ précis | 200 avec le corps |
| DELETE | supprimer, idempotent | 204 ; 200 si le corps porte un compte rendu (effacement `/me`, que l'orchestrateur de `user-service` accepte comme tout 2xx) |

Erreurs : 400 entrée invalide, 401 jeton absent ou invalide, 403 droit refusé (scope manquant,
preuve refusée), 404 absent **ou pas au propriétaire** (ne révèle pas l'existence ; modèle :
`GET /api/documents/{id}/content`), 409 conflit d'état, 413 fichier trop gros, 415 type refusé,
429 débit dépassé (avec `Retry-After`, limites de l'ADR-0002), 502/503 dépendance en panne
(LLM, modèle de langage ; `document-service`).

R2 vaut pour les nouvelles routes ; l'existant garde ses codes (204 de
`POST /api/analytics/document-checks`). `ai-service` garde 422 pour une entrée invalide
(validation FastAPI, vérifiée par `tests/e2e/chat.sh`), avec le corps de R3.

### R3 — Erreurs

- Corps `ProblemDetail` (RFC 9457) partout : décidé par l'ADR-0001 (règle 1, étape 2), pas
  rediscuté ici.
- `ai-service` s'aligne : un gestionnaire d'exceptions FastAPI renvoie
  `application/problem+json` (`type`, `title`, `status`, `detail`, `instance`) ; tâche à
  créer sous PIL-21.
- Ni `detail` ni `instance` ne contiennent de donnée personnelle ou de trace de pile :
  `instance` vaut le gabarit de route, ou est absent (Spring y met l'URI brute par défaut).

### R4 — Aucune donnée personnelle dans l'URL (NFR-1, exigence non fonctionnelle)

- **Nouvelles routes** : aucune valeur liée à une personne (identifiant, e-mail, langue, pays,
  démarche suivie) dans le chemin ou la requête ; elle passe par le jeton (`/me`) ou le corps.
- **Journaux** : jamais l'URI brute.
  - Chaque service journalise le gabarit de route qu'il connaît
    (`/demarches/packs/{packSlug}`) : Spring `HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE`,
    FastAPI `request.scope["route"].path`.
  - La passerelle journalise méthode, identifiant de route, statut et durée (`LoggingFilter`).
  - Caddy retire `request>uri` et `request>headers>Referer` de ses journaux
    (`log { format filter … }`).
- **Existant** :
  - `packSlug` et `type` restent dans l'URL (4 lignes de l'inventaire : 3 dans le chemin,
    1 en paramètre de requête), couverts par la règle des journaux ;
  - `DELETE /api/ai/users/{user_id}/data` devient `DELETE /api/ai/users/me/data` (déclarée
    avant `{user_id}` tant que les deux coexistent) ; ses appelants suivent : le front,
    `deploy/replay-erasures.sh`, `tests/e2e`, puis l'orchestrateur d'effacement de
    `user-service` (ADR-0002, étapes 3 et 5) ;
  - les 8 routes actuelles de `user-service` disparaissent à l'étape 3 de l'ADR-0002 (ISM-107),
    qui refait le service ; ses nouvelles routes suivent ces règles, sauf les chemins déjà
    fixés par l'ADR-0002 (`/api/auth/login`, `refresh`, `anonymous`, `account`, `.well-known`).

### R5 — Pagination et filtres

- Seulement pour les **nouvelles** routes de liste ; l'existant reste tel quel (YAGNI,
  « on n'en aura pas besoin »).
- Requête : `page` (à partir de 0), `size` (défaut 20, maximum 100), `sort=champ,asc|desc`.
- Réponse : `{"content": [...], "page": {"number", "size", "totalElements", "totalPages"}}`
  (format `PagedModel` de Spring Data) ; `ai-service` renvoie la même enveloppe.
- Filtres : paramètres de requête nommés (`?statut=EN_COURS`), soumis à R4.

### R6 — Versionnage

- Aucun préfixe de version aujourd'hui.
- Un changement qui casse un client publié (l'application mobile) crée
  `/api/<préfixe>/v2/<ressource>` pour cette route seulement (`/api/demarches/v2/{id}` quand le
  préfixe sert de collection) : aucune route de passerelle à ajouter, sauf pour une route du
  jeton anonyme (liste de l'ADR-0002) ; l'ancienne reste marquée `deprecated` jusqu'à ce que
  plus aucun client publié ne l'appelle.
- Le numéro de version des images suit `DEPLOYMENT.md` § 8 : la sortie d'une route `v2` est
  une version MINEUR (aucun client ne casse) ; le retrait de l'ancienne, une version MAJEUR.

### R7 — Authentification par classe de route

| Classe | Règle | Exemple de l'inventaire |
|---|---|---|
| publique | santé hors passerelle ; routes publiques de `user-service` (ADR-0002), limitées en débit selon l'ADR-0002 (ligne « Limitation de débit » et question 11), sauf la notification Stripe (vérifiée par sa signature) | `GET /ai/health`, connexion |
| jeton | jeton valide, sans scope : HS256 interne jusqu'à l'étape 6 de l'ADR-0002 ; RS256 de `user-service` à partir de l'étape 3 (étape 4 pour `ai-service`) | `POST /api/analytics/document-checks` |
| propriétaire | jeton avec `sub` ; `sub` filtre les données ; 404 sinon | `GET /api/demarches` |
| scope | scope requis (`account:erase`, `analytics:read`) | `DELETE /api/documents/me` |
| anonyme | jeton anonyme RS256 sans compte (`scope=anonymous`), accepté seulement sur les routes `/api/ai/*` listées par l'ADR-0002, à partir de l'étape 4 | `POST /api/ai/chat/stream` |

Toute nouvelle route déclare sa classe dans son OpenAPI (R8). L'entrée et les jetons du mobile
sont décidés par l'ADR-0002 : passerelle sur `api.<domaine>`, jeton RS256 de `user-service`.

### R8 — Contrats et documentation OpenAPI

- **Code-first** pour l'existant : springdoc-openapi (Spring), OpenAPI natif (FastAPI).
- **Contract-first** pour toute nouvelle route publiée sur `api.<domaine>` (mobile, et relais
  du site à partir de l'étape 5 de l'ADR-0002) : le fichier OpenAPI, dont l'emplacement est
  fixé par ISM-39, est relu dans sa PR avant le code.
- **Exposition** : `/v3/api-docs`, Swagger UI, `/docs`, `/redoc`, `/openapi.json` désactivés
  par défaut, activés seulement en `local`.
- **Chaque opération documente** :
  1. `operationId` unique, `summary` en une phrase, `tags` = ressource ;
  2. sa classe d'authentification (R7) dans `security` et dans `description` ;
  3. chaque paramètre : type, obligatoire ou non, description, exemple ;
  4. les schémas de requête et de réponse, avec un exemple **fictif** (aucune vraie donnée) ;
  5. chaque réponse d'erreur possible (R2) avec le schéma `ProblemDetail` commun ;
  6. les destinataires tiers dans `description` (LLM, reconnaissance de texte Mistral) ;
  7. `deprecated: true` sur une route vouée à disparaître.

## Cibles « à décider (ISM-142) » de l'inventaire

| Route | Cible | Raison |
|---|---|---|
| `POST /api/ai/translate` | supprimer, et la retirer des routes du jeton anonyme de l'ADR-0002 | aucun appelant, envoie du texte au LLM (matrice ci-dessous) |
| `GET /actuator/health` (port 8086) | supprimer | double `/ai/health` |
| `POST /api/ai/chat` | fusionner dans `chat/stream`, `deprecated` d'ici là | dépend de la migration de `PackWorkspace` (tâche front) |
| `DELETE /api/ai/users/{user_id}/data` | `DELETE /api/ai/users/me/data` | R1, R4 |

## Options et matrices

Analyse multicritère (MCDA) : notes 0–5, poids sur 100, totaux sur 500 ; poids proposés par
Benoît le 2026-11-26, validés par Ismail le 2026-12-06. Seuils de sensibilité calculés en réduisant les
autres poids en proportion.

**Versionnage** — stabilité du mobile 30, coût 25, simplicité 25, impact passerelle et Caddy 20.

| Option | Mobile | Coût | Simple | Ops | Total |
|---|---:|---:|---:|---:|---:|
| A — jamais de version | 1 | 5 | 5 | 5 | 380 |
| B — `/api/v1` partout | 5 | 2 | 3 | 3 | 335 |
| **C — préfixe à la rupture** | 4 | 5 | 4 | 5 | **445** |

B passe devant C si la stabilité du mobile pèse plus de 66.

**NFR-1 sur l'existant** — protection 35, coût front et ops 25, lisibilité REST 20,
une seule correction 20.

| Option | Protection | Coût | REST | DRY (une seule correction) | Total |
|---|---:|---:|---:|---:|---:|
| **A — gabarit journalisé** | 3 | 4 | 5 | 5 | **405** |
| B — corps ou en-tête | 5 | 2 | 2 | 2 | 305 |
| C — identifiant opaque | 5 | 1 | 3 | 2 | 300 |

B passe devant A si la protection pèse plus de 56. Coût de A : la passerelle ne connaît que les
préfixes (`/api/demarches/**`), chaque service journalise donc son gabarit (matrice suivante).

**Où journaliser sans URI** (R4) — protection 35, coût 25, observabilité 20, une seule source
des routes 20.

| Option | Protection | Coût | Observabilité | DRY | Total |
|---|---:|---:|---:|---:|---:|
| **A — gabarit dans chaque service, identifiant de route à la passerelle, `uri` et `Referer` filtrés par Caddy** | 4 | 3 | 5 | 5 | **415** |
| B — la passerelle masque une liste de motifs | 3 | 4 | 4 | 1 | 305 |
| C — aucun journal d'accès à la passerelle ni dans Caddy | 5 | 4 | 1 | 5 | 395 |

C passe devant A si la protection pèse plus de 45.

**Code de l'effacement `/me`** (R2) — coût du code 30, règle uniforme 25, compte rendu utile
25, retouche d'un ADR accepté 20.

| Option | Coût | Règle | Compte rendu | Retouche | Total |
|---|---:|---:|---:|---:|---:|
| **A — 200 et le nombre effacé, tout 2xx accepté** | 5 | 3 | 4 | 3 | **385** |
| B — 204 partout | 2 | 5 | 2 | 5 | 335 |

B passe devant A si la règle uniforme pèse plus de 40.

**Place de `v2`** (R6) — coût passerelle 30, clarté pour le mobile 25, cohérence avec R1 25,
lisibilité dans les journaux 20.

| Option | Passerelle | Mobile | R1 | Journaux | Total |
|---|---:|---:|---:|---:|---:|
| A — `/api/v2/<préfixe>/…` | 2 | 5 | 3 | 5 | 360 |
| **B — `/api/<préfixe>/v2/<ressource>`** | 5 | 4 | 5 | 5 | **475** |
| C — version dans un en-tête | 5 | 2 | 4 | 1 | 320 |

A passe devant B si la clarté pour le mobile pèse plus de 65.

**Pagination** (nouvelles routes de liste) — support Spring 30, défilement mobile 25,
simplicité 25, cohérence FastAPI 20.

| Option | Spring | Mobile | Simple | FastAPI | Total |
|---|---:|---:|---:|---:|---:|
| **A — `page`/`size`** | 5 | 3 | 4 | 4 | **405** |
| B — curseur | 2 | 5 | 2 | 3 | 295 |

B passe devant A si le défilement mobile pèse plus de 51.

**`POST /api/ai/translate`** (sans appelant) — surface d'attaque et YAGNI 40, coût d'un retour
30, données envoyées au LLM 30.

| Option | YAGNI | Retour | LLM | Total |
|---|---:|---:|---:|---:|
| **A — supprimer** | 5 | 4 | 5 | **470** |
| B — garder | 1 | 5 | 2 | 250 |

B passe devant A si le coût d'un retour pèse plus de 78.

## RGPD (règlement général sur la protection des données)

- R4 retire les données personnelles des URI journalisées. Les journaux applicatifs en
  gardent (`DemarcheService` journalise `userId` et `packSlug` au niveau INFO) : tâche à créer.
- R8 interdit les vraies données dans les exemples et nomme les destinataires tiers.
- Supprimer `translate` retire un flux vers le LLM.
- Routes d'effacement : tout changement de chemin met à jour ses appelants (R4), dont
  `deploy/replay-erasures.sh` (rejeu après restauration) jusqu'à l'étape 3 de l'ADR-0002.
- Registre des traitements et analyse d'impact (AIPD, `docs/rgpd/`) revus à la
  livraison de chaque tâche R3 et R4 ; `sous-traitants.md` vérifié quand `translate` disparaît.

## Conséquences

- Positif : une seule grille de relecture pour chaque route et chaque OpenAPI ; aucune
  donnée personnelle dans les URI journalisées.
- Négatif : un gestionnaire d'erreurs `ai-service`, un journal par gabarit dans chaque
  service (passerelle et Caddy sans URI), une route d'effacement à renommer, une tâche front
  (`PackWorkspace`, appel d'effacement).
- Tâches à créer sous PIL-21 :
  - erreurs `ai-service` (R3) ;
  - journaux sans URI (R4 : services, passerelle, Caddy) et journaux applicatifs sans donnée
    personnelle ;
  - `users/me/data` (R4) ;
  - exposition OpenAPI conditionnelle : `ai-service` (`openapi_url`, `docs_url`, `redoc_url`
    à `None` hors `local`), springdoc compatible avec Spring Boot 4 ;
  - suppression de `translate` et `/actuator/health` ;
  - tâche front `PackWorkspace` → `chat/stream`.

## Refusé volontairement

`/api/v1` immédiat, pagination par curseur, liens de navigation dans les réponses (HATEOAS),
un fichier OpenAPI partagé entre services, une vérification du contrat en intégration continue
(aucun client publié aujourd'hui), `/api/v2/<préfixe>` et version dans un en-tête, masquage de
motifs à la passerelle, suppression des journaux d'accès, 204 sur l'effacement `/me`.
