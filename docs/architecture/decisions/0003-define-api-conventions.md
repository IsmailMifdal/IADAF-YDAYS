# ADR-0003 — Conventions communes de l'API backend

- **Statut** : proposé
- **Date** : 2026-11-26
- **Décideurs** : Ismail (porteur, responsable technique), Benoît
- **Linear** : ISM-142 (epic PIL-21)
- **Entrée** : `../specs/api-route-inventory.md` (ISM-140), cité « inventaire » ci-dessous

Une décision : les règles communes que suit chaque route REST du backend (services Spring et
`ai-service`), pour que la documentation OpenAPI (ISM-141, ISM-143, ISM-144, ISM-146) et l'API
mobile (ISM-147) partent des mêmes conventions.

## Contexte

L'inventaire recense 36 routes backend sur `dev_v1` à `c0c70d8`. Constats qui motivent cet ADR :

1. **Données personnelles dans l'URL** : e-mail, langue, pays (`user-service`, 3 lignes),
   identifiant de compte (`DELETE /api/ai/users/{user_id}/data`), démarche suivie (`packSlug`,
   `type` : 4 lignes). La passerelle journalise chaque URI au niveau INFO (`LoggingFilter`).
2. **Pas de règle écrite** sur les chemins, les codes, la pagination ni le versionnage ;
   l'API mobile arrive (ISM-147).
3. **Deux formats d'erreur** : `ProblemDetail` décidé par l'ADR-0001 (règle 1, étape 2,
   ISM-110) pour Spring ; `ai-service` renvoie `{"detail": "…"}` (`core/security.py`).
4. **Aucune documentation OpenAPI** côté Spring ; `ai-service` expose `/docs`, `/redoc` et
   `/openapi.json` sans jeton sur le port 8086.
5. **Routes sans appelant applicatif** : `POST /api/ai/translate`, `GET /actuator/health`
   (port 8086) ; `POST /api/ai/chat` double `chat/stream` (seul `PackWorkspace` l'appelle).

## Règles

### R1 — Ressources et chemins

- Chemin vu par la passerelle : `/api/<service>/<ressource>[/{id}[/<sous-ressource>]]`.
- Segments en minuscules, kebab-case, collections au pluriel (`/document-checks`).
- Les routes existantes gardent leurs noms (`demarches`, `etapes`, `statut`) : pas de
  renommage sans changement fonctionnel.
- Ressources de l'utilisateur courant : `/me`, l'identité vient du `sub` du jeton, jamais du
  chemin (modèle : `DELETE /api/demarches/me`, `DELETE /api/documents/me`).
- Paramètres de requête et champs JSON des nouvelles routes en camelCase.
- Une action qui n'est pas une ressource reste un verbe sous la ressource, en `POST`
  (`POST /api/ai/documents/{document_id}/analyze`).

### R2 — Méthodes et codes

| Méthode | Usage | Succès |
|---|---|---|
| GET | lire, sans effet de bord | 200 |
| POST | créer, ou lancer une action | 201 + `Location` (création), 200 (action) |
| PUT | remplacer ou créer à un identifiant connu, idempotent | 200 avec le corps |
| PATCH | modifier un champ précis | 200 avec le corps |
| DELETE | supprimer, idempotent | 204 ; 200 si le corps porte un compte rendu (effacement `/me`) |

Erreurs : 400 entrée invalide, 401 jeton absent ou invalide, 403 scope manquant, 404 absent
**ou pas au propriétaire** (ne révèle pas l'existence ; modèle : `GET /api/documents/{id}/content`),
409 conflit d'état, 413 fichier trop gros, 415 type refusé, 502/503 dépendance en panne
(LLM, `document-service`).

### R3 — Erreurs

- Corps `ProblemDetail` (RFC 9457) partout : décidé par l'ADR-0001 (règle 1, étape 2), pas
  rediscuté ici.
- `ai-service` s'aligne : un gestionnaire d'exceptions FastAPI renvoie
  `application/problem+json` (`type`, `title`, `status`, `detail`, `instance`) ; tâche à
  créer sous PIL-21.
- `detail` ne contient ni donnée personnelle ni trace de pile.

### R4 — Aucune donnée personnelle dans l'URL (NFR-1)

- **Nouvelles routes** : aucune valeur liée à une personne (identifiant, e-mail, langue, pays,
  démarche suivie) dans le chemin ou la requête ; elle passe par le jeton (`/me`) ou le corps.
- **Journaux** : la passerelle journalise le gabarit de route (`/api/demarches/packs/{packSlug}`),
  jamais l'URI brute ; même règle pour Caddy et les services.
- **Existant** :
  - `packSlug` et `type` restent dans le chemin (4 lignes de l'inventaire), couverts par la
    règle des journaux ;
  - `DELETE /api/ai/users/{user_id}/data` devient `DELETE /api/ai/users/me/data`, puis
    `deploy/replay-erasures.sh` et l'appel du front suivent ;
  - les routes `user-service` disparaissent avec l'étape 3 de l'ADR-0002 (ISM-107).

### R5 — Pagination et filtres

- Seulement pour les **nouvelles** routes de liste ; l'existant reste tel quel (YAGNI).
- Requête : `page` (à partir de 0), `size` (défaut 20, maximum 100), `sort=champ,asc|desc`.
- Réponse : `{"content": [...], "page": {"number", "size", "totalElements", "totalPages"}}`
  (format `PagedModel` de Spring Data) ; `ai-service` renvoie la même enveloppe.
- Filtres : paramètres de requête nommés (`?statut=EN_COURS`), soumis à R4.

### R6 — Versionnage

- Aucun préfixe de version aujourd'hui.
- Un changement qui casse un client publié (l'application mobile) crée `/api/v2/<…>` pour
  cette route seulement ; l'ancienne reste marquée `deprecated` jusqu'à ce que plus aucun client
  publié ne l'appelle.
- Le numéro de version des images suit `DEPLOYMENT.md` § 8 : la sortie d'une route `v2`
  correspond à une version MAJEUR.

### R7 — Authentification par classe de route

| Classe | Règle | Exemple de l'inventaire |
|---|---|---|
| publique | santé seulement, hors passerelle | `GET /ai/health` |
| jeton | jeton interne valide, sans scope | `POST /api/analytics/document-checks` |
| propriétaire | jeton avec `sub` ; `sub` filtre les données ; 404 sinon | `GET /api/demarches` |
| scope | scope requis (`account:erase`, `analytics:read`) | `DELETE /api/documents/me` |

Toute nouvelle route déclare sa classe dans son OpenAPI (R8). L'entrée et le jeton du mobile
relèvent d'ISM-147.

### R8 — Contrats et documentation OpenAPI

- **Code-first** pour l'existant : springdoc-openapi (Spring), OpenAPI natif (FastAPI).
- **Contract-first** pour les nouvelles routes mobiles : le fichier OpenAPI est relu dans
  sa PR avant le code.
- **Exposition** : `/v3/api-docs`, Swagger UI, `/docs`, `/redoc`, `/openapi.json` désactivés
  par défaut, activés seulement en `local`.
- **Chaque opération documente** :
  1. `operationId` unique, `summary` en une phrase, `tags` = ressource ;
  2. sa classe d'authentification (R7) dans `security` et dans `description` ;
  3. chaque paramètre : type, obligatoire ou non, description, exemple ;
  4. les schémas de requête et de réponse, avec un exemple **fictif** (aucune vraie donnée) ;
  5. chaque réponse d'erreur possible (R2) avec le schéma `ProblemDetail` commun ;
  6. les destinataires tiers dans `description` (LLM, OCR Mistral) ;
  7. `deprecated: true` sur une route vouée à disparaître.

## Cibles « à décider (ISM-142) » de l'inventaire

| Route | Cible | Raison |
|---|---|---|
| `POST /api/ai/translate` | supprimer | aucun appelant, envoie du texte au LLM (MCDA 470 contre 250) |
| `GET /actuator/health` (port 8086) | supprimer | double `/ai/health` |
| `POST /api/ai/chat` | fusionner dans `chat/stream`, `deprecated` d'ici là | dépend de la migration de `PackWorkspace` (tâche front) |
| `DELETE /api/ai/users/{user_id}/data` | `DELETE /api/ai/users/me/data` | R1, R4 |

## Options et matrices

Notes 0–5, poids sur 100, totaux sur 500 ; choix validés par Benoît le 2026-11-26.

**Versionnage** — stabilité du mobile 30, coût 25, simplicité 25, impact passerelle et Caddy 20.

| Option | Mobile | Coût | Simple | Ops | Total |
|---|---:|---:|---:|---:|---:|
| A — jamais de version | 1 | 5 | 5 | 5 | 380 |
| B — `/api/v1` partout | 5 | 2 | 3 | 3 | 335 |
| **C — préfixe à la rupture** | 4 | 5 | 4 | 5 | **445** |

B ne passe devant C que si la stabilité du mobile pèse au moins 75.

**NFR-1 sur l'existant** — protection 35, coût front et ops 25, lisibilité REST 20,
une seule correction 20.

| Option | Protection | Coût | REST | DRY | Total |
|---|---:|---:|---:|---:|---:|
| **A — gabarit journalisé** | 3 | 5 | 5 | 5 | **430** |
| B — corps ou en-tête | 5 | 2 | 2 | 2 | 305 |
| C — identifiant opaque | 5 | 1 | 3 | 2 | 300 |

B passe devant A si la protection pèse au moins 70.

**Pagination** — support Spring 30, défilement mobile 25, simplicité 25, cohérence FastAPI 20 :
**A — `page`/`size` 405**, B — curseur 295.

## RGPD

- R4 retire les données personnelles des journaux d'accès.
- R8 interdit les vraies données dans les exemples et nomme les destinataires tiers.
- Supprimer `translate` retire un flux vers le LLM.
- Routes d'effacement : tout changement de chemin met à jour `deploy/replay-erasures.sh`
  (rejeu après restauration).

## Conséquences

- Positif : une seule grille de relecture pour chaque route et chaque OpenAPI ; aucune
  donnée personnelle dans les journaux.
- Négatif : un gestionnaire d'erreurs `ai-service`, un filtre de journal à la passerelle, une
  route d'effacement à renommer, une tâche front (`PackWorkspace`, appel d'effacement).
- Tâches à créer sous PIL-21 : erreurs `ai-service` (R3), gabarit dans les journaux (R4),
  `users/me/data` (R4), suppression de `translate` et `/actuator/health`, tâche front
  `PackWorkspace` → `chat/stream`.

## Refusé volontairement

`/api/v1` immédiat, pagination par curseur, HATEOAS, un fichier OpenAPI partagé entre
services, une vérification CI du contrat (aucun client publié aujourd'hui).
