# Rétro-ingénierie du front v1 (tel que construit)

Ce document décrit le premier prototype du front tel qu'il existe au commit `d95adba` (« prototype front finished », 2026-03-25), sans amélioration, puis ses écarts avec la v2 décrite dans [`00-as-built-v2.md`](00-as-built-v2.md) (tâche ISM-168).

## Périmètre et méthode

- **Source** : commit `d95adba`, 10 fichiers `page.tsx`, 15 fichiers `.tsx` (2 073 lignes). Next.js 16.0.10, React 19.2.1, Tailwind 4 (palette par défaut), lucide-react.
- **Nature** : prototype statique. Aucun appel réseau (`lib/fetcher.ts` n'est importé nulle part), pas d'authentification, pas de traduction, données écrites dans le code.
- **Comptes** : aucun. L'identité écrite en dur dans la barre latérale est masquée dans toutes les captures (« Alex Demo », `demo@iadaf.test`).
- **Captures** : Playwright (Chromium), largeurs 1280 et 390 px, français seul, thème clair, plus le thème sombre sur les 3 pages qui en ont un.
- **Mesures** : même script que pour la v2 (débordement, cibles, contraste, tailles de texte), axe-core à 1280 et 390, 10 tabulations par vue, passe `prefers-reduced-motion`. 30 vues mesurées (10 routes × 390 / 768 / 1440).
- **Dessins** : fichier Figma [IADAF — v1 as built](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK).

| Page Figma | Contenu |
|---|---|
| [00 Sitemap](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=0-1) | plan du site, routes atteignables ou non depuis le menu |
| [01 Flows](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=2-2) | parcours par profil |
| [10 Pages](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=2-3) | 10 sections, 51 planches |
| [99 Count](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=2-4) | décompte pages / planches |

## Plan du site

- **Avec barre latérale, dans le menu (7)** : `/` (Accueil), `/nosPacks`, `/chatIa`, `/procedures`, `/myFolders`, `/documents`, `/dashboard`.
- **Avec barre latérale, hors menu (2)** : `/profil`, `/settings`. Aucun lien n'y mène.
- **Sans barre latérale (1)** : `/login`. Aucun lien n'y mène.
- **Pas de zones** : aucune page n'est protégée, toutes s'ouvrent sans session.
- **Absents** : `loading.tsx`, `error.tsx`, `not-found.tsx`, `metadata`, pages juridiques, inscription, paiement.

## Parcours par profil

| Profil | État en v1 | Parcours dessiné |
|---|---|---|
| Visiteur | présent | accueil → « Commencer maintenant » (`/chatIa`) ou « Explorer les démarches » (`/procedures`), les deux seuls liens de l'accueil (ses 5 autres boutons sont inertes) ; menu → packs, dossiers, documents, tableau de bord |
| Usager non francophone | **absent** | l'accueil annonce « 25 langues », l'interface est en français seul ; la pastille « Français » du chat est inerte |
| Acheteur | **absent** | `/nosPacks` affiche les prix ; les boutons « Choisir ce pack » sont inertes |
| Compte connecté | **simulé** | `/login` sans formulaire ; identité en dur dans la barre latérale ; « Déconnexion » sans effet |
| Accompagnant | **absent** | aucun écran ni rôle |
| Back-office et administrateur | **absent** | aucun écran ni rôle |

## Pages et états

Chaque section contient au moins : français 1280 et français 390. À 390 px, la barre latérale est ouverte à l'arrivée et couvre la page : cet état a sa planche (« arrivée, menu ouvert »), les autres états sont capturés menu fermé.

| N° | Route | États dessinés | Planches |
|---|---|---|---|
| 01 | `/` | défaut, menu fermé | [4](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-2) |
| 02 | `/login` | défaut, thème sombre | [4](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-3) |
| 03 | `/dashboard` | défaut (toujours « Aucun dossier actif »), menu fermé | [4](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-4) |
| 04 | `/chatIa` | défaut, question suggérée placée dans le champ | [5](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-5) |
| 05 | `/procedures` | défaut, filtre d'administration, recherche sans résultat | [7](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-6) |
| 06 | `/myFolders` | défaut (4 dossiers en dur), filtre « Incomplet » | [5](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-7) |
| 07 | `/documents` | vide, dépôt survolé, fichiers déposés, fichier refusé | [9](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-8) |
| 08 | `/nosPacks` | défaut | [3](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-9) |
| 09 | `/profil` | défaut, thème sombre | [5](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-10) |
| 10 | `/settings` | défaut, thème sombre | [5](https://www.figma.com/design/ZbizNKt6QVgjffjbAcjwYK?node-id=23-11) |

**Décompte** : 10 `page.tsx` = 10 sections = 51 planches.

## Composants

Fichier [IADAF — Components](https://www.figma.com/design/M3wn8y4MLjF8qBTFv10v97), page « v1 as built (d95adba) », 21 cadres préfixés `v1 /`.

- **Partagés (2, en 3 cadres)** : `Sidebar` (7 liens, identité, « Paramètres » et « Déconnexion » inertes), `PageHeader` (titre, sous-titre, contenu à droite ; dessiné avec et sans contenu à droite).
- **Locaux à une page (11 noms, 12 définitions, 12 cadres)** : `QuickActionCard`, `EmptyState` (`/dashboard`) ; `StatsCard`, `FolderCard` (`/myFolders`) ; `StatsCard`, `UploadZone`, `DocumentCard` (`/documents`) ; `ProcedureCard` (`/procedures`) ; `PackCard` (`/nosPacks`) ; `ProfileCard` (`/`) ; `AuthCard` (`/login`) ; `SettingCard` (`/settings`).
- **Blocs sans composant (6 cadres)** : filtres de `/myFolders`, recherche et filtres de `/procedures`, bulle de l'assistant, suggestions, champ de saisie du chat, carte de `/profil`.
- **Doublon** : `StatsCard` est défini deux fois (`/myFolders`, `/documents`).
- **Aucune primitive** : pas de bouton, de champ, de badge ni d'alerte partagés ; chaque page écrit ses classes Tailwind.

## Jetons

Fichier [IADAF — Foundations](https://www.figma.com/design/peRlgu6zFOejjx3xmGaLkU), page « v1 as built (d95adba) ». La v1 n'a aucun jeton : `globals.css` ne contient que `@import "tailwindcss";`. Les valeurs ci-dessous sont relevées dans les classes utilitaires.

- **Couleurs** : 63 couleurs de la palette par défaut, en 12 familles. Les plus utilisées : gris (10 teintes, 129 usages), bleu (8, 86), rouge (6, 31), orange (7, 26), vert (6, 22). Trois gris neutres cohabitent (`gray`, `zinc`, `slate`).
- **Rayons** : 6 valeurs ; `xl` (38 usages) et `lg` (36) dominent.
- **Ombres** : 4 valeurs ; `md` (14) et `sm` (12) dominent.
- **Typographie** : aucune police chargée (pile système) ; 10 tailles de 12 à 60 px ; 3 graisses (medium, semibold, bold).
- **Décors et mouvement** : un seul décor (dégradé bleu de l'accueil) ; 38 transitions (36 `transition`, 2 `transition-all`), aucune animation.

## Audit de l'interface

- **Mode** (but principal de l'écran) : « utiliser » pour les pages de l'espace, « convaincre » pour l'accueil.
- **Niveau d'invention** (part de nouveauté attendue) : sans objet, premier prototype.
- **Décisions en conflit avec la doctrine** (les règles de conception de l'étude) : aucune décision design enregistrée pour la v1.

### Notes

| Dimension | Note /5 | Preuve |
|---|---|---|
| Hiérarchie | 2 | 2 `h1` par page avec barre latérale, 3 sur l'accueil ; actions principales inertes |
| Typographie | 3 | 10 tailles, 16 px majoritaire (162 nœuds à 1440, contre 122 à 14 px) ; aucun texte sous 12 px ; aucune police chargée |
| Mise en page et rythme | 1 | à 390, la barre latérale ouverte couvre la page à l'arrivée ; menu fermé, des éléments sont coupés sur 8 pages sur 10 |
| Couleur et contraste | 1 | 8 paires sous 4,5:1 en thème clair, minimum 1,57:1 ; 63 couleurs sans règle |
| États | 1 | pas de chargement, d'erreur ni de 404 ; les seuls états réels sont les filtres, la recherche et le dépôt de fichiers |
| Mouvement | 3 | aucune animation ; `transition: all` sur 9 routes, inchangé avec `prefers-reduced-motion` |
| Accessibilité | 2 | anneau de focus du navigateur sur les 10 tabulations ; aucune cible sous 24 px ; pas de titre de document, 2 attributs `aria-` dans tout le code |
| Résistance du contenu | 1 | français seul, données en dur, bouton qui sort de sa carte, fichiers perdus au rechargement |
| Marques de gabarit générique | 2 | palette par défaut, émojis en icônes, trois langages visuels (accueil, `/login`, espace) |
| **Total** | **16/45** | indicateur de tendance, pas un objectif |

### Constats

Traitement : **corrigé en v2** ; **retiré en v2** = la fonction n'existe plus ; **v2 n° x** = le défaut persiste, suivi par le constat x de [`00-as-built-v2.md`](00-as-built-v2.md#constats) ; **à vérifier en v2** = non mesuré dans l'audit v2. Aucune tâche nouvelle n'est ouverte : les deux points « à vérifier » (constats 4 et 15) sont à mesurer avant d'en créer une.

| # | Gravité | Dimension | Preuve | Constat | Traitement |
|---|---|---|---|---|---|
| 1 | Must | Mise en page | 390 : barre latérale ouverte à l'arrivée, sur 9 pages | le contenu est caché tant que l'usager ne ferme pas le menu | corrigé en v2 (tiroir fermé) |
| 2 | Must | Contraste | blanc sur `yellow-400`, 1,57:1 (« Meilleur choix ») ; `gray-400` sur `gray-50` 2,48:1, sur blanc 2,6:1 | pastille et textes d'aide illisibles | jaune : corrigé en v2 ; gris : v2 n° 1 et 2 |
| 3 | Must | Contraste | blanc sur `#2b7fff` 3,7:1 ; `#bedbff` sur `#155dfc` 3,68:1 | avatar et e-mail de la barre latérale | v2 n° 5 et 3 |
| 4 | Must | Contraste | blanc sur `red-500` 3,8:1 ; `green-600` sur blanc 3,24:1 ; `gray-500` sur `gray-100` 4,39:1 | boutons « Choisir ce pack », statuts, filtres | rouge : corrigé en v2 ; vert : v2 n° 4 ; gris : à vérifier en v2 |
| 5 | Must | États | entre autres : boutons de `/login`, « Choisir ce pack », « Démarrer cette démarche », « Nouveau dossier », « Envoyer », « Paramètres », « Déconnexion », cartes de `/settings` : sans effet | aucun parcours ne peut aboutir | corrigé en v2 |
| 6 | Must | Contenu | accueil : « 15,000+ », « 98% », « 25 langues », « 50+ », sans source | chiffres non vérifiés, séparateur de milliers anglais, promesse de langues non tenue | corrigé en v2 (chiffres retirés, 4 langues) |
| 7 | Must | RGPD | nom et e-mail d'une personne écrits en dur dans `Sidebar.tsx` | donnée personnelle dans le code source, affichée à tous | corrigé en v2 (compte de la session) |
| 8 | Should | Navigation | `/login`, `/profil`, `/settings` : aucun lien entrant | pages atteignables par l'URL seulement | corrigé en v2 |
| 9 | Should | Accessibilité | aucun `metadata` : pas de titre de document (axe-core, 10 routes) | onglet et lecteur d'écran sans titre | corrigé en v2 |
| 10 | Should | Hiérarchie | `h1` dans `Sidebar` et dans chaque page | plusieurs `h1` par vue | corrigé en v2 |
| 11 | Should | Couleur | classes `dark:` sur `/login`, `/profil`, `/settings` seulement ; contrastes de 3,08 à 3,76:1 | thème sombre partiel et en échec | retiré en v2 |
| 12 | Should | Mise en page | 390, menu fermé : 3 à 10 éléments coupés sur 8 pages | contenus tronqués | v2 n° 8 et 21 |
| 13 | Should | Mise en page | `/nosPacks` : le bouton sort de la carte « Assurance maladie » (hauteur fixe `h-[560px]`) ; « Pack complet » agrandi de 3 % | carte non résistante au contenu | corrigé en v2 (hauteur libre) |
| 14 | Should | Accessibilité | cibles de 36 à 40 px de haut (liens, filtres, boutons), fermeture 28 × 28 px ; aucun lien d'évitement | cibles sous les 44 px recommandés | v2 n° 10 et 11 |
| 15 | Should | Accessibilité | 390 : zone de messages de `/chatIa` non focalisable (axe-core) | défilement impossible au clavier | à vérifier en v2 (même conteneur défilant, `front/src/app/(app)/chatIa/page.tsx:102` au commit `c0c70d8`) |
| 16 | Should | Typographie | champ de recherche de `/procedures` à 14 px | zoom automatique sur iOS | v2 n° 12 |
| 17 | Should | Jetons | 63 couleurs, 3 gris neutres, 6 rayons, 4 ombres, aucun jeton | pas de système | jetons créés en v2 ; écarts restants : v2 n° 23 |
| 18 | Should | Marques génériques | émojis en icônes (11 : `/login` 3, `/chatIa` 1, `/profil` 1, `/settings` 6) à côté de lucide-react | deux jeux d'icônes | v2 n° 18 |
| 19 | Should | États | `/documents` : fichiers gardés en mémoire, statuts fictifs | dépôt perdu au rechargement | corrigé en v2 |
| 20 | Nice | Composants | `StatsCard` défini deux fois | doublon | corrigé en v2 (primitive `StatCard`) |
| 21 | Nice | Mouvement | `transition-all` dans le gabarit et la barre latérale | transitions non ciblées | corrigé en v2 à ces deux endroits ; reste ailleurs : v2 n° 20 |
| 22 | Nice | Contenu | « Déposez vos fichier » (`/documents`), « Titre de sejour » (`/nosPacks`) | fautes d'accord et d'accent | corrigé en v2 |
| 23 | Nice | Code | « Déconnexion » de `/profil` : `console.log` | action factice | corrigé en v2 |

### Contrôles

- **Faits** : débordement, cibles, contraste (script et axe-core), tailles de texte, structure des titres, focus clavier, mouvement réduit, thème sombre des 3 pages concernées, lecture des 51 planches.
- **Non faits** :
  - Firefox et WebKit ;
  - états de survol (sauf le dépôt de fichiers) ;
  - lecteur d'écran ;
  - thème sombre des 7 autres pages (elles n'ont aucune classe `dark:`).

## Écarts v1 → v2

### Pages

- **Conservées (10)** : les 10 routes de la v1 existent en v2. `/profil` n'est plus qu'une redirection vers `/settings`.
- **Ajoutées (9)** : `/register`, `/mot-de-passe-oublie`, `/reinitialiser-mot-de-passe`, `/desinscription`, `/mentions-legales`, `/confidentialite`, `/cgv`, `/packs/[slug]`, `/payment/[slug]`.
- **Planches** : 51 → 106.

| Page | v1 | v2 |
|---|---|---|
| `/` | vitrine en français, chiffres non sourcés | 4 langues, widget de chat, version connectée |
| `/login` | 2 cartes inertes, pas de formulaire | formulaire réel, erreurs, notices |
| `/dashboard` | toujours vide | vide, rempli, suivi indisponible |
| `/chatIa` | suggestions seulement, envoi inerte | assistant réel, chargement, erreur |
| `/procedures` | 6 cartes, recherche et filtres | même principe, traduit |
| `/myFolders` | 4 dossiers en dur | dossiers du compte, vide, erreur |
| `/documents` | dépôt en mémoire | documents du compte ; le dépôt passe dans `/packs/[slug]` |
| `/nosPacks` | prix affichés, boutons inertes | achat réel, état « pack acheté » |
| `/profil` | carte de profil, e-mail fictif | redirection vers `/settings` |
| `/settings` | 4 cartes inertes | profil, préférences, sécurité, achats, suppression du compte |

### Parcours

| Parcours | v1 | v2 |
|---|---|---|
| Visiteur | navigation libre, sans suite | accueil → packs → inscription ; widget de chat |
| Usager non francophone | absent | 4 langues, arabe de droite à gauche (partiel : v2 n° 7 et 16) |
| Acheteur | absent | pack → paiement → espace du pack |
| Compte connecté | simulé, pages ouvertes à tous | session réelle, pages protégées, mot de passe oublié |
| Accompagnant, back-office | absents | absents (ISM-170) |

### Composants

| v1 | v2 |
|---|---|
| `Sidebar` | conservé : tiroir mobile, version repliée, version visiteur, compte de la session |
| `PageHeader` | conservé (`components/ui/PageHeader.tsx`) |
| `AuthCard` (local) | devenu partagé (`(auth)/AuthCard.tsx`) : connexion, inscription, mot de passe |
| `StatsCard` (× 2), `EmptyState` (local) | remplacés par les primitives `StatCard` et `EmptyState` |
| `FolderCard`, `ProcedureCard`, `PackCard`, `ProfileCard` | conservés, toujours locaux à leur page |
| `QuickActionCard`, `DocumentCard`, `SettingCard`, `UploadZone` | disparus sous ce nom |
| aucune primitive | 8 primitives (`Button`, `Badge`, `Alert`, `Card`, `StatCard`, `EmptyState`, `Field`, `Skeleton`) |
| — | ajoutés : `Footer`, sélecteur de langue, `Toast`, widget de chat, en-tête mobile |

### Fondations

| Sujet | v1 | v2 |
|---|---|---|
| Jetons | aucun, palette Tailwind par défaut | `tokens.ts` et `globals.css`, 46 variables relevées |
| Police | pile système | Inter |
| Langues | français | FR, EN, ES, AR |
| Thème sombre | partiel (3 pages) | aucun |
| Données | en dur | services réels |
| Note d'audit | 16/45 | 23/45 |

## RGPD : données personnelles à l'écran

| Écran | Données affichées |
|---|---|
| Barre latérale (9 pages) | nom, e-mail et initiales écrits en dur dans le code (constat 7) |
| `/profil` | e-mail fictif (`user@email.com`), statut du compte |
| `/myFolders` | 4 dossiers fictifs (titre, statut) |
| `/documents` | nom et taille des fichiers déposés, gardés en mémoire du navigateur, jamais envoyés |
| `/chatIa` | question saisie, jamais envoyée |

- **Aucun traitement** : la v1 ne collecte, n'envoie et ne conserve aucune donnée.
- **Captures et planches** : identité de la barre latérale masquée (« Alex Demo », `demo@iadaf.test`, « AD ») ; fichiers de démonstration pour le dépôt ; aucun export hors de l'équipe Figma.
- **Point à traiter** : l'identité en dur reste lisible dans l'historique Git (commit `d95adba`). À signaler à Ismail : accord de la personne ou réécriture de l'historique.

## Limites

- La v1 ne charge aucune police : les planches montrent la police système de la machine de capture (Noto Sans). Le rendu varie d'un poste à l'autre.
- Les 51 planches sont importées avec cette police embarquée ; les 21 cadres de composants ont été importés sans elle : le retour à la ligne peut y différer légèrement du prototype. Les planches font foi.
- Tous les états viennent d'interactions réelles ; aucun n'est reconstitué depuis le code.
- Le thème sombre est capturé avec `prefers-color-scheme: dark` ; il ne couvre que 3 pages.
- Les composants sont des captures ; leur redessin en composants Figma relève du design system (ISM-56).
