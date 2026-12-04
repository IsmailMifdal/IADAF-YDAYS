# ADR-0002 — user-service porte les comptes et l'authentification

- **Statut** : accepté (validé par Ismail le 2026-11-29)
- **Date** : 2026-11-18
- **Décideurs** : Ismail (product owner, tech lead), Corentin, Benoît
- **Linear** : ISM-107 (sous ISM-111), GitHub #142
- **Modifie** : l'ADR-0001, critère D2 (lignes de code à supprimer), règle 3
  (port `PaymentProvider`), étape 1 (`user-service` gardé), étape 2 (`iadaf-security` vérifie
  aussi le RS256 via JWKS) et conséquences (part du code supprimée)
- **Règles métier** : `../specs/authentication-use-cases.md` (écrites une seule fois, là)
- **Diagrammes** : `../diagrams/authentication/`,
  `../diagrams/architecture/03a-component-demarches-service.md` et
  `../diagrams/architecture/03c-component-gateway-discovery.md`
  (créés ou mis à jour dans la même pull request)

`user-service` porte les comptes et l'authentification ; le front web et l'application mobile
deviennent deux clients de la même API.

## Contexte

L'ADR-0001 prévoyait de supprimer `user-service`. Le 2026-11-18, Ismail a décidé que
toute l'authentification passe par le backend (front web et application mobile, ISM-40, ISM-41).
Le code (`dev_v1` à `c0c70d8`, deux audits en lecture seule) ne suit pas encore :

- **Le front porte l'identité** : Auth.js (identifiants et Google), cookie de 7 jours, jeton
  interne HS256 de 60 secondes, signé par le front avec un secret que la gateway et les cinq
  services partagent pour le vérifier. Qui a ce secret peut signer pour n'importe quel compte.
- **Les comptes vivent dans les schémas du front** : `users.app_users` (UUID, bcrypt 12),
  `users.password_reset_tokens`, `erasures.journal`, `ratelimit.counters`.
- **`user-service` n'a rien d'utile** : `profiles.users` (ids `Long`, sans Flyway, adresses dans
  les logs). Ce code est abandonné.
- **Les services en aval gardent l'UUID en texte** : garder les UUID garde leurs données ; les
  hash bcrypt existants sont lisibles par Spring.
- **Le front fait aussi** les e-mails de réinitialisation, l'effacement RGPD et la limitation de
  débit.

## Critères

Les lignes du tableau ci-dessous, avec leur poids. Contrainte imposée à l'option retenue :
garder les protections existantes (pas d'énumération, débit limité, jetons hashés, effacement
« services d'abord, compte en dernier »).

## Options

| Option | Principe |
|---|---|
| A | `user-service` émet un jeton d'accès RS256 (JWKS) et un jeton de rafraîchissement révocable |
| A' | Comme A, avec le secret HS256 partagé actuel |
| B | Keycloak, dans son propre conteneur |
| C | Spring Authorization Server (OAuth 2.1 complet) dans `user-service` |

| Critère (poids) | A | A' | B | C |
|---|---|---|---|---|
| Seul user-service peut signer pour un compte (25) | 5 : clé privée dans `user-service` seul ; les autres vérifient avec la clé publique | 2 : la gateway et les cinq services ont le secret, donc chacun peut signer | 5 : clé privée dans Keycloak seul | 5 : clé privée dans `user-service` seul |
| Web, mobile, révocation, Google (25) | 4 : révocation par le jeton de rafraîchissement ; connexion Google à écrire | 4 : comme A | 5 : connexion du mobile, révocation et connexion Google (fédération) fournies | 5 : flux OAuth 2.1 fournis ; connexion Google par Spring Security |
| Effort pour l'équipe d'école (20) | 3 : routes et rotation des jetons à écrire, avec Spring Security déjà dans le dépôt | 4 : comme A, sans clés ni JWKS | 2 : un produit à configurer, à sauvegarder et à mettre à jour ; déjà retiré une fois (`SECURITY.md`) | 1 : OAuth 2.1 complet à apprendre (clients, flux, page de connexion) |
| Compatible avec `SECURITY.md` et la CSP (Content Security Policy) du front (15) | 5 : une API JSON ; le front garde ses pages | 5 : comme A | 2 : pages de connexion sur une autre origine ; `form-action` et redirections à ouvrir | 3 : pages de connexion servies par `user-service` sur `api.<domaine>`, qui s'ouvre aux navigateurs ; `form-action` à ouvrir |
| Ressources du serveur de 8 Go (15) | 5 : rien de plus | 5 : rien de plus | 1 : une JVM de plus (son schéma dans PostgreSQL) ; le reste des 8 Go est laissé au système (`DEPLOYMENT.md`) | 4 : une dépendance de plus dans `user-service` |
| **Total /500** | **435** | **380** | **335** | **375** |

Sensibilité : A reste premier dès que le critère de signature pèse au moins 10 ; B et C ne
passent devant que si « Web, mobile, révocation, Google » pèse plus de 50.

## Décision

Option A (435/500), proposée par Benoît le 2026-11-18, acceptée par Ismail le 2026-11-29.

| Sujet | Décision |
|---|---|
| Jeton d'accès | RS256, `iss=iadaf-user-service`, `aud=iadaf-backend` ; clés sur `GET /api/auth/.well-known/jwks.json` |
| Jeton de rafraîchissement | opaque, en base, renouvelé à chaque usage (règles : spec § Jetons et sessions) |
| Révocation | effective à l'expiration du jeton d'accès ; aujourd'hui le front coupe en 5 secondes : recul assumé ; raccourcir le jeton (et le second passage d'effacement) reste possible sans changer le contrat |
| Clients | le front web relaie `/api/auth/*` et garde les jetons en cookies `httpOnly` ; le mobile, dans le stockage sécurisé |
| Routes publiques | inscription, connexion, rafraîchissement, déconnexion de cet appareil, réinitialisation, Google, jeton anonyme, prospection, notification Stripe |
| Routes du compte (jeton d'accès) | profil, mot de passe, déconnexion partout, effacement, achats et droits, paiement |
| Jeton anonyme | émis par `POST /api/auth/anonymous` ; le front le garde en cache côté serveur et le renouvelle avant expiration, un seul appel à la fois ; le mobile demande le sien |
| Routes du jeton anonyme | la gateway n'accepte `scope=anonymous` que sur `/api/ai/chat`, `/api/ai/chat/stream`, `/api/ai/translate`, `/api/ai/analyze-document`, `/api/ai/health` |
| Clients hors navigateur | mobile et Stripe appellent `api.<domaine>`, un bloc Caddy sans CORS (Cross-Origin Resource Sharing) ni `/actuator` ; le site passe toujours par le front |
| Notification Stripe | publique, sans limite de débit ; la gateway relaie le corps brut sans le modifier (règles : spec UC12) |
| Limitation de débit | chaque service limite ses routes, garde ses compteurs dans sa base et les purge : `user-service` (authentification, mot de passe, prospection), `ai-service` (LLM : 200 par heure et par compte, sinon 30 par heure et par IP, plus un plafond global de 1 000 par jour pour les appels sans compte ; analyse de pièces : 60 par heure et par compte), `document-service` (dépôt de pièces : 60 par heure et par compte), `analytics-service` (contestations : 30 par heure et par compte) |
| IP du client | `X-Forwarded-For`, fixé par Caddy, relayé par le front ; la gateway ne le relaie que s'il vient de Caddy ou du front |
| Clé HMAC | une par service qui limite le débit, fournie par la configuration (remplace `AUTH_SECRET`) |
| Paiement | `user-service` crée la session Stripe ; Stripe est un adaptateur derrière l'interface `PaymentProvider` |
| Effacement | orchestré par `user-service` ; jeton RS256 de 60 secondes `scope=account:erase` vers les services |
| Second passage d'effacement | tâche enregistrée en base, réessayée, qui alerte l'exploitant (délai : spec UC7) |
| Rejeu après restauration | une commande de `user-service` ; `deploy/replay-erasures.sh` ne signe plus de jeton |
| E-mails | SMTP (`SMTP_URL`) |
| Purges | une tâche planifiée par jour dans chaque service qui garde des compteurs ; dans `user-service`, aussi les autres données (durées : spec § Conservation) |
| Schéma | `accounts`, sous Flyway, propriété du rôle `iadaf_accounts` (remplace `iadaf_profiles`) ; `profiles.users` supprimée |
| Tables déplacées | comptes, liens de réinitialisation, journal, débit, droits aux packs, prospection, ventes ; UUID et hash conservés ; e-mail unique sans tenir compte de la casse ; `google_sub` unique ; contenu copié : § Plan de migration, « Copie des données » |

Pourquoi `PaymentProvider` : tester les règles de vente sans Stripe (déclencheur « frontière
remplacée dans les tests », ADR-0001). Une notification devient un événement neutre avant la
règle ; un achat intégré au mobile, s'il est décidé, en serait une seconde implémentation.

## Choix secondaires

Un tableau par choix, notes de 0 à 5 avec leur raison ; proposés par Benoît, acceptés par Ismail
le 2026-11-29.

### Où limiter le débit

Constat (`dev_v1` à `c0c70d8`) : seul le front limite le débit, avec des compteurs en base
(schéma `ratelimit`) qui survivent aux redémarrages ; ni les services, ni la gateway, ni Caddy
ne le font ; pas de Redis dans la stack.

| Critère (poids) | Chaque service | Gateway, compteurs en mémoire | Gateway, avec Redis |
|---|---|---|---|
| Sécurité (30) | 5 : lit l'IP, l'adresse e-mail et le compte ; compteurs en base | 2 : ne lit pas l'adresse e-mail (corps JSON) ; compteurs remis à zéro au redémarrage | 3 : ne lit pas l'adresse e-mail (corps JSON) |
| Simplicité (25) | 3 : quatre services, deux langages | 3 : deux dépendances, calcul différent d'aujourd'hui (seau à jetons) | 1 : un conteneur de plus, une dépendance, seau à jetons |
| Une limite se change à un seul endroit (20) | 5 : dans son service | 2 : règle dans la gateway, route dans le service | 2 : règle dans la gateway, route dans le service |
| Étapes du plan qui changent (25) | 3 : trois étapes (3, 3 bis, 4) | 4 : une étape (3) | 4 : une étape (3) |
| **Total /500** | **400** | **275** | **255** |

Retenu : chaque service. Il connaît ses routes et ses clés (IP, adresse e-mail, compte) ; ses
compteurs sont dans sa base et survivent à un redémarrage, comme aujourd'hui. Sensibilité :
déplacer le poids d'un critère vers un autre ne change pas le premier ; une option gateway ne
passe devant que si « Étapes du plan qui changent » pèse plus de 66 sur 100, les autres poids
réduits en proportion.

Écartés avant le tableau :

- **Le front garde ses limites** : le mobile appelle `api.<domaine>` sans passer par le front ;
  ses appels ne seraient pas limités (contrainte du § Critères).
- **Gateway avec compteurs en base** : comme la gateway avec Redis, sans le conteneur, mais avec
  un limiteur à écrire et un accès de la gateway à la base. Elle ne lit toujours pas l'adresse
  e-mail et ne dépasse « chaque service » que sur les étapes du plan.

### Comment copier les données du front

Constat (`dev_v1` à `c0c70d8`) : chaque rôle de service est limité à son schéma
(`docker/postgres/provision.sql`, rejoué à chaque démarrage) ; le compte d'administration sert
déjà aux sauvegardes et à `deploy/replay-erasures.sh` ; le front crée ses tables à la première
requête, sauf `users.app_users`, créée à l'installation (`docker/postgres/init/03-auth.sql`).

| Critère (poids) | Script dans `deploy/`, lancé à la main | Migration Flyway de `user-service` | Dans `provision.sql` | Commande de `user-service` |
|---|---|---|---|---|
| Aucun droit ajouté aux rôles des services (30) | 5 : compte d'administration | 2 : `iadaf_accounts` doit lire les schémas du front | 5 : compte d'administration | 2 : `iadaf_accounts` doit lire les schémas du front |
| L'exploitant choisit le moment, front arrêté (25) | 5 : il lance le script | 2 : au premier démarrage de la nouvelle version, front peut-être encore actif | 1 : à chaque démarrage, avant la création des tables de `accounts` | 4 : il lance la commande |
| Un compte effacé ne revient pas (20) | 4 : une seconde exécution ramènerait les comptes effacés depuis la première | 5 : Flyway ne la joue qu'une fois | 1 : recopié à chaque démarrage jusqu'à l'étape 6 | 3 : à protéger dans le code |
| Simplicité (25) | 4 : un fichier SQL et une procédure | 2 : doit marcher sans les tables du front (installation neuve) ; non modifiable après fusion | 2 : un échec de la copie bloque le démarrage de toute la stack | 1 : code et tests à écrire, puis à retirer |
| **Total /500** | **455** | **260** | **245** | **245** |

Retenu : le script. Il ne donne aucun droit de plus aux services et l'exploitant choisit le
moment. Sensibilité : déplacer le poids d'un critère vers un autre ne change pas le premier ; la
migration Flyway ne passe devant que si « Un compte effacé ne revient pas » pèse plus de 72 sur
100, les autres poids réduits en proportion.

Deux risques restent jusqu'à l'étape 6, qui retire les tables du front : la seconde exécution
notée au tableau, et un compte effacé dans `user-service` qui reste dans le front. Parade :

| Critère (poids) | Table de passage, données du front gardées jusqu'à l'étape 6 | Sauvegarde, puis copie et vidage des tables du front dans une seule transaction | Table de passage et délai maximal avant l'étape 6 | Consigne dans la procédure seulement |
|---|---|---|---|---|
| Un compte effacé ne revient pas (30) | 5 : la seconde exécution échoue | 5 : plus rien à recopier | 5 : la seconde exécution échoue | 1 : dépend de l'exploitant |
| Un compte effacé ne reste pas dans le front (25) | 1 : il reste, sans date limite | 5 : tables vidées | 3 : il reste, pour une durée bornée | 1 : il reste, sans date limite |
| Retour arrière possible (20) | 4 : données du front intactes ; ramène les comptes effacés depuis | 2 : avant la réouverture seulement, par la sauvegarde ; ensuite, correction en avant | 4 : données du front intactes ; ramène les comptes effacés depuis | 4 : données du front intactes ; ramène les comptes effacés depuis |
| Simplicité (25) | 4 : une table d'une ligne | 4 : une instruction de plus, sans table de passage | 3 : un délai à suivre | 5 : rien à écrire |
| **Total /500** | **355** | **415** | **380** | **260** |

Retenu : la sauvegarde, puis la copie et le vidage. Sensibilité : il reste en tête tant que
« Un compte effacé ne reste pas dans le front » pèse au moins 12, « Retour arrière possible »
au plus 31 et « Simplicité » au plus 70 sur 100, les autres poids réduits en proportion.
Écarté aussi : sauter les comptes effacés depuis la première copie, car le journal peut oublier
l'identifiant après 30 jours (spec § Conservation).

Écartés avant le tableau :

- **`pg_dump` puis `pg_restore`** : les tables changent de forme (schéma `accounts`) ; il
  faudrait quand même un script SQL de reprise.
- **Le front envoie ses comptes à `user-service` par une API** : le front est arrêté pendant la
  copie, et les hash de mots de passe passeraient par HTTP.
- **Conteneur à usage unique dans le compose** : une façon de lancer le script, pas une autre
  option.

### Quelle forme pour le jeton de rafraîchissement

Constat (`dev_v1` à `c0c70d8`) : aucun jeton de rafraîchissement n'existe. Le front ouvre une
session Auth.js de 7 jours, sans table de sessions (`front/src/auth.config.ts`). Se déconnecter
efface le cookie de l'appareil ; une copie du jeton reste valable. Le serveur ne révoque que
toutes les sessions d'un compte à la fois, par une date (`sessions_revoked_at`,
`front/src/app/lib/users.ts`).

| Critère (poids) | Opaque, en base, renouvelé à chaque usage | Opaque, en base, jamais renouvelé | JWT signé, sans table | JWT signé, identifiant en base, renouvelé |
|---|---|---|---|---|
| Fermer côté serveur la session d'un seul appareil (35) | 5 : on révoque sa famille | 5 : on supprime sa ligne | 1 : seulement toutes les sessions du compte, par une date | 5 : on révoque sa famille |
| Repérer un jeton volé (35) | 5 : un jeton déjà utilisé qui revient révoque la famille | 0 : rien ne distingue le voleur | 0 : rien ne distingue le voleur | 5 : comme l'opaque renouvelé |
| Simplicité (30) | 3 : une table ; un délai de grâce à prévoir pour deux rafraîchissements en même temps (onglets), question ouverte | 5 : une table, rien d'autre | 4 : aucune table ; une signature et ses contrôles | 2 : comme l'opaque renouvelé, plus une signature et ses contrôles |
| **Total /500** | **440** | **325** | **155** | **410** |

Retenu : opaque, renouvelé à chaque usage. Avec le JWT renouvelé, ce sont les deux seuls à
fermer la session d'un seul appareil et à repérer un vol ; l'opaque est le plus simple des deux.
Sensibilité : l'opaque jamais renouvelé ne passe devant que si « Simplicité » pèse plus de 55 sur
100, les autres poids réduits en proportion ; aucun JWT ne passe premier.

Repère : la RFC 9700 (bonnes pratiques de sécurité d'OAuth 2.0, § 2.2.2) exige, pour un client
qui ne peut pas garder de secret (ici le mobile, et le front, qui ne s'authentifie pas auprès de
`user-service`), un jeton de rafraîchissement renouvelé à chaque usage ou lié à l'appareil par
une clé. `user-service` n'est pas un serveur OAuth : la règle est suivie par analogie.

Effet du renouvellement après la restauration d'une sauvegarde : un jeton renouvelé depuis est
inconnu (l'appareil se reconnecte) ; un jeton déjà utilisé redevient valable (question ouverte).

Écartés avant le tableau :

- **Pas de jeton de rafraîchissement, jeton d'accès de 7 jours** : un jeton volé vaut 7 jours ;
  pour révoquer, chaque service devrait interroger `user-service` à chaque appel.
- **Pas de jeton de rafraîchissement, jeton d'accès opaque vérifié par la gateway auprès de
  `user-service` à chaque appel** : revient sur l'option A (jeton vérifié avec le JWKS, sans
  appel).
- **Jeton lié à l'appareil par une clé (DPoP)** : l'autre voie de la RFC 9700 ; une clé par
  appareil et une preuve signée à chaque demande, trop lourd pour ce projet.

### Où le site web garde les jetons

Constat (`dev_v1` à `c0c70d8`) : le navigateur n'appelle jamais la gateway. Il appelle le front,
qui relaie côté serveur par une adresse interne (`front/src/app/lib/aiService.ts`) ; Caddy
n'expose que le front (`deploy/Caddyfile`). La session est un cookie Auth.js de 7 jours
(`front/src/auth.config.ts`). La gateway a une configuration CORS, restée sur `localhost`
(`CorsConfig.java`). Sa protection contre les requêtes forgées depuis un autre site (CSRF,
Cross-Site Request Forgery) est désactivée (`SecurityConfig.java`), ce qui est normal pour une
API sans cookie.

| Critère (poids) | Cookies `httpOnly` posés par le front, qui relaie | Jetons gardés par le JavaScript du navigateur, qui appelle la gateway | Cookies `httpOnly` posés par `user-service`, le navigateur appelle la gateway | Session gardée en base par le front, cookie de session |
|---|---|---|---|---|
| Un script injecté dans la page n'emporte pas les jetons (35) | 5 : le JavaScript ne lit pas un cookie `httpOnly` | 1 : le script lit ce que le JavaScript garde | 5 : comme le front qui relaie | 5 : les jetons ne quittent pas le serveur |
| La gateway reste fermée aux navigateurs : ni CORS ni cookies (35) | 5 : le site passe par le front ; `api.<domaine>` reste sans CORS ni cookie | 1 : `api.<domaine>` doit accepter le site (CORS) | 1 : `api.<domaine>` doit accepter le site (CORS) et ses cookies | 5 : comme le front qui relaie |
| Simplicité (30) | 4 : le relais existe ; reste à poser et lire deux cookies, et à les renouveler (deux requêtes en même temps : délai de grâce, question ouverte) | 1 : pas de relais, mais CORS et CSP (`connect-src 'self'`, `front/src/proxy.ts`) à ouvrir ; les pages rendues par le serveur ne connaissent plus l'utilisateur ; renouvellement dans le navigateur | 1 : CORS avec cookies et CSP à ouvrir ; les pages rendues par le serveur ne voient pas un cookie posé par `api.<domaine>` | 2 : le front garde une base, que l'étape 6 supprime |
| **Total /500** | **470** | **100** | **240** | **410** |

Retenu : cookies `httpOnly` posés par le front, qui relaie. Le JavaScript ne lit pas les jetons,
la gateway reste fermée aux navigateurs et le relais existe déjà. Sensibilité : aucune option ne
le dépasse sur un critère ; aucun poids ne fait passer une autre option devant (la session en
base l'égale seulement si « Simplicité » pèse 0).

Limite : dans toutes les options, un script injecté agit au nom de l'utilisateur tant que la page
est ouverte ; `httpOnly` l'empêche seulement d'emporter les jetons. La première défense reste la
CSP du front (`front/src/proxy.ts`).

À l'étape 5 (Back, avec Web), restent à fixer : les attributs des cookies (`Secure`, `SameSite`,
chemin ; sans `Domain`, pour qu'ils n'aillent pas à `api.<domaine>`) et la protection CSRF des
routes du front.
Elle ne repose pas sur `SameSite` seul : `api.<domaine>` est une autre origine, mais le même site.

Écarté avant le tableau :

- **Garder Auth.js, qui garderait les jetons dans son cookie** : deux sessions à synchroniser,
  celle d'Auth.js et le jeton de rafraîchissement.

### Par où le mobile et Stripe atteignent la gateway

Constat (`dev_v1` à `c0c70d8`) : Caddy est le seul point publié (ports 80 et 443,
`docker-compose.prod.yml`). Il n'a qu'un bloc de site, `{$DOMAIN}`, qui mène au front
(`deploy/Caddyfile`). Stripe appelle le front (`/api/stripe/webhook`). Sur ce domaine, les chemins
`/api/*` sont ceux du front (`front/src/app/api/`). La gateway répond sans jeton sur
`/actuator/health` (`SecurityConfig.java`) : d'où le bloc sans `/actuator` de la Décision.
Caddy ne démarre qu'une fois le front en bonne santé (`depends_on`, `docker-compose.prod.yml`) :
ce lien est retiré à l'étape 3.

| Critère (poids) | Sous-domaine `api.<domaine>` : un second bloc Caddy mène à la gateway | Chemin du même domaine (par exemple `/backend/*`) dans le bloc du site | Le mobile et Stripe appellent le front, qui relaie |
|---|---|---|---|
| Le mobile et Stripe marchent sans le front (35) | 5 : ils appellent la gateway | 5 : ils appellent la gateway | 0 : chaque appel traverse le front ; s'il tombe, le mobile et Stripe tombent avec lui |
| Le site et la gateway restent séparés (35) | 5 : autre origine, sans CORS : ses réponses ne s'ouvrent pas dans celle du site, et les cookies du site, sans `Domain`, n'y vont pas ; la CSP des pages (`connect-src 'self'`, `form-action`, `front/src/proxy.ts`) bloque leurs appels `fetch` et leurs formulaires vers la gateway | 1 : même origine : ce que renvoie la gateway s'ouvre dans l'origine du site, sans la CSP du front (celle de Caddy n'a pas de `script-src`) ; les cookies du site (les jetons, à l'étape 5) partent vers la gateway, sauf si leur attribut `Path` l'exclut | 5 : la gateway n'est pas publiée |
| Simplicité (30) | 4 : un enregistrement DNS (Domain Name System) et un bloc Caddy, certificat automatique ; taille de requête (pièces de 10 Mo), en-têtes et journal à recopier | 4 : une directive `handle_path` dans le bloc du site ; ni DNS ni certificat de plus ; préfixe à part, car `/api/*` est pris par le front | 2 : rien à déployer, mais le front relaie chaque route du mobile |
| **Total /500** | **470** | **330** | **235** |

Retenu : le sous-domaine `api.<domaine>`. Le mobile et Stripe ne dépendent pas du front, et les
pages du site ne peuvent pas appeler la gateway par `fetch` ni par formulaire. Sensibilité :
aucune option ne le dépasse sur un critère ; aucun poids ne fait passer une autre option devant
(le chemin du même domaine l'égale seulement si le deuxième critère pèse 0 ; le relais par le
front l'égale seulement si ce critère pèse 100).

Recette : la barrière par mot de passe (`deploy/caddy.d/staging.caddy.example`) ne couvre que le
bloc du site (question ouverte).

Écartés avant le tableau :

- **Publier le port de la gateway, sans Caddy** : port non standard (443 est à Caddy),
  certificats à gérer dans la gateway, et `X-Forwarded-For` n'est plus fixé par Caddy.
- **Un port à part sur le même domaine, dans Caddy** : port non standard à ouvrir ; un cookie ne
  tient pas compte du port : les jetons du site partiraient vers la gateway.
- **Le mobile sur `api.<domaine>`, Stripe reste sur le front** : évite la bascule Stripe, mais
  garde le front sur le chemin des paiements, alors que `user-service` porte les ventes
  (étape 3 bis).

### Comment lancer le second passage d'effacement

Constat (`dev_v1` à `c0c70d8`) : le front efface sans second passage (`deleteAccount`,
`front/src/app/lib/users.ts`) ; un jeton interne signé juste avant reste valable 60 secondes.
Avec un jeton d'accès de 15 minutes, le second passage devient nécessaire (spec UC7).
`document-service` a déjà une tâche planifiée (`@Scheduled`, `DocumentService.java`). Le dépôt
n'a ni file de messages ni bibliothèque de tâches.

| Critère (poids) | Tâche en base, lue par une tâche planifiée (`@Scheduled`) de `user-service` | Minuteur en mémoire dans `user-service` | Bibliothèque de tâches qui garde ses tâches en base (Quartz, par exemple) | File de messages à délai (RabbitMQ, par exemple) |
|---|---|---|---|---|
| Aucun second passage n'est perdu (40) | 5 : écrite dans la transaction qui supprime le compte ; survit à un redémarrage | 1 : perdu si `user-service` redémarre avant le second passage | 4 : survit à un redémarrage ; écriture dans la même transaction à vérifier | 3 : survit à un redémarrage ; le message part hors de la transaction : perdu si `user-service` tombe entre les deux |
| Simplicité (35) | 4 : une table et une méthode ; `@Scheduled` est déjà dans le dépôt | 5 : aucune table | 2 : une dépendance nouvelle et ses tables | 0 : un service de plus à déployer, à sauvegarder et à surveiller |
| Un échec se voit et se rejoue (25) | 5 : essais comptés dans la tâche | 1 : les essais sont perdus au redémarrage | 5 : essais gardés en base | 4 : nouvel essai à republier avec son délai ; essais comptés dans le message |
| **Total /500** | **465** | **240** | **355** | **220** |

Retenu : la tâche en base. Elle ne peut pas exister sans la suppression du compte, ni l'inverse,
et n'ajoute aucun outil. Sensibilité : le minuteur en mémoire ne passe devant que si
« Simplicité » pèse plus de 80 sur 100, les autres poids réduits en proportion ; aucune autre
option ne dépasse la tâche en base sur un critère.

L'alerte à l'exploitant est à écrire dans toutes les options (canal : question ouverte).

Deux instances de `user-service` qui prennent la même tâche : les données ne craignent rien, les
effacements se rejouent sans erreur. La tâche est prise verrouillée (`FOR UPDATE SKIP LOCKED`) et
sa prochaine date repoussée dans la même transaction : une autre instance ne la reprend pas
pendant les appels.

Écartés avant le tableau :

- **Chaque service refuse les comptes effacés** : trois services à changer au lieu d'un, et une
  liste des comptes effacés à leur transmettre.
- **Une tâche `cron` du serveur appelle `user-service`** : une route et un secret de plus, hors
  du code et de ses tests.

## Plan de migration — une pull request par étape

| Étape | Contenu | Responsable |
|---|---|---|
| 1 | Cet ADR, la spec et les diagrammes | Back |
| 2 | Module `iadaf-security` (services Java) : vérifie le RS256 via JWKS, et le HS256 jusqu'à l'étape 6 (ISM-110) | Back |
| 3 | `user-service` refait ; routes publiques ; `document-service` et `analytics-service` limitent leurs routes ; la gateway accepte aussi le RS256, publiée sur `api.<domaine>` ; le `depends_on` de Caddy sur le front est retiré (`docker-compose.prod.yml`) | Back |
| 3 bis | Packs, prospection et ventes dans `user-service` ; ancienne table `public.lead_emails` supprimée, non copiée (sans preuve de consentement) ; bascule Stripe ; livrée avec l'étape 5 | Back, avec Web |
| 4 | `ai-service` vérifie aussi le RS256 et limite les appels au LLM et les analyses de pièces | Back / IA |
| 5 | Front : Auth.js et ses limites de débit retirés, relais `/api/auth/*`, session lue depuis le cookie ; le front ne lit ni n'écrit plus aucune table de `users`, `billing`, `erasures` ou `ratelimit` (données passées à `user-service`, étape 3 bis ; débit : ligne « Limitation de débit »), condition du vidage ; front arrêté, copie des données, bascule | Back, avec Web |
| 6 | E2E réécrits ; `front/scripts/dev-token.mjs` signé en RS256 avec la clé locale ; DDL des comptes du front, schémas `users`, `billing`, `ratelimit`, `erasures`, `INTERNAL_JWT_SECRET` retirés | Back, avec Web |

- **Deux jetons jusqu'à l'étape 6** : la gateway (à partir de l'étape 3) et les services
  (`ai-service` à partir de l'étape 4) acceptent HS256 et RS256. `iss` est lu sans confiance,
  puis confié à un vérificateur à un seul algorithme (`iadaf-frontend` → HS256,
  `iadaf-user-service` → RS256) ; tout autre émetteur est refusé : pas de confusion d'algorithme.
- **Débit avant RS256** : la gateway n'accepte le RS256 qu'à partir de l'étape 3, quand
  `document-service` et `analytics-service` limitent leurs routes ; `ai-service` refuse le RS256
  jusqu'à l'étape 4, et le mobile n'appelle `/api/ai/*` qu'à partir de là.
- **Gateway** : en WebFlux, sa propre configuration ; elle lit le JWKS au premier jeton RS256 et
  démarre même si `user-service` est arrêté.
- **Copie des données** (étapes 3 bis et 5, front arrêté) : un script unique hors Flyway
  (`deploy/`) ; aucun droit ajouté aux rôles des services ; une installation neuve n'en a pas
  besoin.
  - Lancement : par l'exploitant, avec le compte d'administration de la base, juste après
    `deploy/backup.sh`, une fois les migrations de l'étape 3 bis jouées.
  - Contenu : une seule transaction copie les comptes, les droits aux packs, les ventes, la
    prospection (`users.lead_emails`) et le journal des effacements (`INSERT … SELECT`), puis
    vide les tables du front.
  - Échec : rien n'est écrit ; une adresse déjà prise par un compte du mobile fait échouer la
    copie (question ouverte).
  - Non copiés : liens de réinitialisation, compteurs, ancienne table `public.lead_emails`
    (étape 3 bis).
  - Retour arrière, avant le redémarrage du front (réouverture) seulement, `user-service` arrêté
    et Stripe non basculé jusque-là : recharger les tables du front depuis la sauvegarde
    (`pg_restore --data-only`, un `--schema` par schéma ; sauvegarde déchiffrée en flux comme
    dans `deploy/replay-erasures.sh`), puis supprimer de `accounts` les lignes dont l'identifiant
    figure dans ces tables. Après la réouverture, on corrige en avant.
- **Bascule Stripe**, après la copie (avant, un compte pas encore copié passerait pour effacé) :
  1. créer le point de réception sur `api.<domaine>` (son propre secret) ;
  2. désactiver l'ancien ;
  3. renvoyer au nouveau les `checkout.session.completed` émis depuis quelques minutes avant
     l'arrêt du front : `stripe events resend <id> --webhook-endpoint=<nouveau point>` (30 jours
     au plus).

  Un chevauchement est sans danger (vente indexée sur la session Stripe, doublons absorbés) ; un
  trou ne l'est pas (désactiver un point annule ses relances).
- La production fonctionne à chaque étape.

## Conséquences

- Chaque utilisateur se reconnecte une fois, à l'étape 5 ; le mobile est coupé de la copie
  jusqu'au redémarrage du front.
- `user-service` devient un chemin critique de la connexion et de l'assistant sans compte (jeton
  anonyme).
- La gateway est joignable depuis Internet : un DNS et un certificat de plus.
- À l'étape 3 changent : `SECURITY.md` (gateway publique, rôle `iadaf_accounts`),
  `deploy/Caddyfile`, `docker-compose.prod.yml`, `deploy/caddy.d/`, `DEPLOYMENT.md` (schéma, DNS)
  et tout fichier qui nomme `profiles`, `iadaf_profiles` ou `PROFILES_DB_PASSWORD` (`git grep` :
  compose, `docker/postgres/`, `.env.example`, `deploy/generate-secrets.sh`, `DOCKER.md`,
  `README.md`, `tests/e2e/security.sh`) ; aux étapes 3 et 4, `deploy/backup.sh` (compteurs exclus
  des sauvegardes) ; aux étapes 3 et 5, `docs/architecture/README.md` (diagramme de contexte) ;
  à l'étape 3 bis, `SECURITY.md`, `DEPLOYMENT.md` (note sur `public.lead_emails`, adresse de la
  notification Stripe) et `deploy/smoke-test.sh` ; à l'étape 5, `DEPLOYMENT.md` (copie, retour
  arrière, rejeu des effacements) ; à l'étape 6, `SECURITY.md` (jeton interne HS256, dev-token).
- La clé privée RS256 est un nouveau secret de production (coffre, PIL-10), renouvelée via le
  JWKS.
- La liste des ports de l'ADR-0001 (règle 3) gagne `PaymentProvider` (`user-service`), dans la
  même pull request.
- Les utilitaires E2E et `tests/browser/csp-check.mjs` sont réécrits à l'étape 6.
- Trois faiblesses sont corrigées : temps de réponse qui révèle les comptes, unicité de l'e-mail
  sensible à la casse côté Java, connexion Google qui prenait un compte à mot de passe.

## Protection des données dès la conception

- Données traitées, minimisation et durées : spec, champs « Données » de chaque cas et
  § Conservation.
- Registre : T1 aux étapes 3 (nouveau stockage) et 5 (comptes copiés) ; T5 et T8 à chaque étape
  qui ajoute des compteurs (3, 3 bis, 4) ; T7 à l'étape 3 ; T3 à l'étape 4 ; T2, T4 à
  l'étape 3 bis ; `docs/rgpd/sous-traitants.md` à l'étape 3.
- Chaque étape livrée revoit `docs/rgpd/aipd-preparation.md`.

## Questions ouvertes

À trancher avec Ismail avant l'étape 3 :

- mots de passe existants de plus de 72 octets : refus et réinitialisation, ou troncature
  compatible ?
- délai de grâce pour deux rafraîchissements simultanés ?
- qui conduit l'échange avec Google : le client ou `user-service` ?
- qui possède le catalogue des packs ?
- après une restauration, des familles révoquées et des jetons déjà utilisés redeviennent
  valables : révoquer toutes les sessions (tout le monde se reconnecte) ou rejouer les
  révocations et les usages ?
- droit au pack et type de pièce, vérifiés aujourd'hui par le front avant un dépôt :
  `document-service` refuse le RS256 jusqu'à l'étape 3 bis, ou les vérifie auprès de
  `user-service` ?
- comptes créés par le mobile entre les étapes 3 et 5 : qui les efface, et que faire d'une
  adresse déjà prise dans le front à la copie (la copie échoue tant que le cas n'est pas
  réglé) ?
- recette : la barrière par mot de passe de Caddy et le jeton d'accès utilisent le même en-tête
  `Authorization` ; comment réserver `api.recette.<domaine>` à l'équipe et aux testeurs, en
  laissant passer Stripe (mode test) ?
- second passage d'effacement en échec (UC7, 7a) ou remboursement à faire (UC12, 5c, 6b, 6c) :
  par quel canal alerter l'exploitant (journal d'erreurs, e-mail) ?
- nouvelle demande après un effacement réussi (réponse perdue, nouvel essai) : le compte
  n'existe plus ; refus « session invalide » (401, comme le front aujourd'hui) ou succès (204,
  identifiant trouvé au journal des effacements) ?
- limite de débit du jeton anonyme : l'appel du front pour son jeton partagé ne porte pas
  d'IP de visiteur, donc un seul compteur pour tout le front ; limite propre au front, ou
  aucune (comment `user-service` reconnaît-il le front) ?

## Refusé volontairement

- **Appeler la gateway depuis le navigateur** et **garder Auth.js** : voir § Où le site web
  garde les jetons.
- **Réutiliser `profiles.users`** : ses ids `Long` ne correspondent à rien.
