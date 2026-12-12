# Rétro-ingénierie du front v2 (tel que construit)

Ce document décrit le front v2 tel qu'il existe au commit `c0c70d8` (`dev_v1`), sans amélioration : pages, états, parcours, composants, jetons, défauts mesurés et données personnelles affichées (tâche ISM-167). La v1 et ses écarts avec la v2 sont décrits dans [`00-as-built-v1.md`](00-as-built-v1.md) (ISM-168).

## Périmètre et méthode

- **Source** : commit `c0c70d8`, pile locale Docker, 19 fichiers `page.tsx`.
- **Comptes** : deux comptes de démonstration (`demo-plein@iadaf.test`, `demo-vide@iadaf.test`). Aucune donnée réelle.
- **Captures** : Playwright (Chromium), largeurs 390, 768, 1280 et 1440 px, langues FR et AR.
- **Mesures** : script de mesure dans la page (débordement, cibles, contraste, tailles de texte), axe-core, 10 tabulations par vue, passe `prefers-reduced-motion`. 57 vues mesurées (19 routes × 390 / 768 / 1440, en français).
- **Dessins** : fichier Figma [IADAF — v2 as built](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH).

| Page Figma | Contenu |
|---|---|
| [00 Sitemap](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=19-2) | plan du site par zone |
| [01 Flows](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=92-2) | parcours par profil |
| [10 Pages](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=5-11) | 19 sections, 106 planches |
| [99 Count](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=92-137) | décompte pages / planches |
| 90 Archive | essais remplacés (imports de calques arabes infidèles, première version des parcours) |

## Plan du site

- **Public** : `/`, `/nosPacks`, `/procedures`, `/desinscription`, `/mentions-legales`, `/confidentialite`, `/cgv`.
- **Authentification** (sans barre latérale) : `/login`, `/register`, `/mot-de-passe-oublie`, `/reinitialiser-mot-de-passe`.
- **Espace connecté** : `/dashboard`, `/documents`, `/myFolders`, `/chatIa`, `/packs/[slug]`, `/payment/[slug]`, `/settings`, `/profil`.
- **Hors décompte** : `public/offline.html` (page hors ligne statique, sans `page.tsx`).
- **Absents** : `loading.tsx`, `error.tsx`, `not-found.tsx` ; aucune route de back-office.

## Parcours par profil

| Profil | État en v2 | Parcours dessiné |
|---|---|---|
| Visiteur | présent | accueil → packs → démarches → inscription ; mot de passe oublié ; widget de chat avec demande d'e-mail, puis désinscription de cet e-mail |
| Usager non francophone | présent | choix de la langue (FR, EN, ES, AR), arabe de droite à gauche, puis les mêmes écrans |
| Acheteur | présent | pack → paiement → espace du pack ; annulation du paiement |
| Compte connecté | présent | tableau de bord, documents, dossiers, assistant, paramètres |
| Accompagnant | **absent** | aucun écran ni rôle : à traiter en ISM-170 |
| Back-office et administrateur | **absent** | aucun écran ni rôle : à traiter en ISM-170 |

## Pages et états

Chaque section contient au moins : français 1280, arabe 1280 (capture réelle), français 390.

| N° | Route | Session | États dessinés | Planches |
|---|---|---|---|---|
| 01 | `/` | visiteur | défaut, connecté, widget de chat : ouvert, demande d'e-mail, e-mail invalide, limite atteinte | [8](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-2) |
| 02 | `/login` | visiteur | défaut, notice « mot de passe modifié », erreur d'identifiants | [5](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=5-13) |
| 03 | `/register` | visiteur | défaut, erreur | [4](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-3) |
| 04 | `/mot-de-passe-oublie` | visiteur | défaut, envoyé, erreur | [5](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-4) |
| 05 | `/reinitialiser-mot-de-passe` | visiteur | sans jeton, avec jeton, terminé, lien expiré | [6](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-5) |
| 06 | `/nosPacks` | visiteur | visiteur, acheteur (pack acheté) | [4](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-6) |
| 07 | `/procedures` | visiteur | défaut, aucun résultat | [4](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-7) |
| 08 | `/desinscription` | visiteur | sans jeton, avec jeton, succès, erreur | [6](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-8) |
| 09 | `/mentions-legales` | visiteur | défaut | [3](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-9) |
| 10 | `/confidentialite` | visiteur | défaut | [3](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-10) |
| 11 | `/cgv` | visiteur | défaut | [3](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-11) |
| 12 | `/dashboard` | connecté | vide, rempli, suivi indisponible | [5](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-12) |
| 13 | `/documents` | connecté | vide, rempli, service en erreur | [5](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-13) |
| 14 | `/myFolders` | connecté | vide, rempli, erreur | [5](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-14) |
| 15 | `/chatIa` | connecté | défaut, chargement, erreur | [5](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-15) |
| 16 | `/packs/[slug]` | connecté | nominal, chargement, IA sans clé, repli statique, introuvable ; dépôt : glisser-déposer survolé, envoi en cours, fichier refusé (type, taille), erreur de chargement des pièces ; pré-vérification : conforme, avec alertes, fermée | [15](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-16) |
| 17 | `/payment/[slug]` | connecté | défaut, redirection vers le paiement, erreur, paiement non configuré, introuvable | [7](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-17) |
| 18 | `/settings` | connecté | chargement, profil, erreur, préférences, sécurité, achats (rempli, vide), suppression du compte | [10](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-18) |
| 19 | `/profil` | connecté | redirection vers `/settings?section=profil` | [3](https://www.figma.com/design/XVeFzEbsIc0Z45qMWVAxvH?node-id=18-19) |

**Décompte** : 19 `page.tsx` = 19 sections = 106 planches.

## Composants

Fichier [IADAF — Components](https://www.figma.com/design/M3wn8y4MLjF8qBTFv10v97), cadres préfixés `v2 /`.

- **Primitives redessinées (8)** : Button (variantes × tailles, chargement, désactivé), Badge, Alert, Card et PanelCard, StatCard, EmptyState, Field et champ de saisie, Skeleton.
- **Composants de mise en page (9), en 13 captures réelles** : Sidebar (connecté, repliée, arabe, visiteur), tiroir mobile, PageHeader (FR, AR), Footer, carte d'authentification, widget de chat, sélecteur de langue ouvert, Toast de succès, en-tête mobile.
- **Sans composant partagé** : onglets de section, tableau, case à cocher (contrôle natif). La v2 n'a aucune fenêtre modale.
- **Doublons** : `settings/ui.tsx` redéfinit `SectionCard`, `Field`, `inputClass`, `Alert`, `SubmitButton` ; `getInitials` existe deux fois ; `(auth)/AuthCard.tsx` redéfinit champ et bouton (`authInputClass`, `authButtonClass`) à côté de `INPUT_BASE` et `Button`.
- **Autres composants partagés (non redessinés)** : `ButtonLink`, `SectionTitle`, `PageContainer`, `SkeletonCards`, `LegalLayout`, `BrandMark` / `BrandLogo`.

## Jetons

Fichier [IADAF — Foundations](https://www.figma.com/design/peRlgu6zFOejjx3xmGaLkU), collection de variables « v2 as built » (46 variables), relevées dans `tokens.ts` et `globals.css`.

- **Couleurs** : rampe de marque bleue, neutres, quatre teintes d'état.
- **Rayons** : jetons 12 px, 16 px, pilule ; le code utilise aussi 8 px (21 fois), 24 px (9 fois) et 40 px (1 fois).
- **Ombres** : jetons `soft`, `lift`, `glow` ; le code utilise aussi `shadow-sm` (20 fois), `shadow-md` (3) et `shadow-2xl` (2).
- **Typographie** : Inter ; IBM Plex Sans Arabic déclarée mais non appliquée (constat 7).
- **Décors et mouvement** : dégradés, halos flous, animations d'entrée.
- **Écarts** :
  - pas de variables sémantiques : les alias sont des classes TypeScript (`RADIUS`, `TONE_STYLES`) ;
  - pas d'échelle d'espacement ni de taille de texte nommée ;
  - [`DESIGN.md`](../../DESIGN.md) fixe des règles que le code ne respecte plus (constat 23).

## Audit de l'interface

- **Mode** (but principal de l'écran) : « utiliser » pour l'espace connecté, « convaincre » pour l'accueil.
- **Niveau d'invention** (part de nouveauté attendue) : « prolonger l'existant ».
- **Décisions en conflit avec la doctrine** (les règles de conception de l'étude) : aucune décision design enregistrée pour la v2 ; `DESIGN.md` fixe des règles, non validées et que le code ne suit plus (constat 23).

### Notes

| Dimension | Note /5 | Preuve |
|---|---|---|
| Hiérarchie | 3 | un `h1` et une action principale par vue ; accueil chargé de bandes concurrentes |
| Typographie | 2 | 11 tailles mesurées (11 à 60 px), plus 10 et 13,5 px dans le code ; 14 px sur 2 076 nœuds contre 339 à 16 px ; 12 px sur 433 nœuds |
| Mise en page et rythme | 3 | aucun défilement horizontal de page aux 3 largeurs ; onglets et tableau coupés à 390 |
| Couleur et contraste | 2 | 6 paires sous 4,5:1, minimum 2,51:1 |
| États | 2 | pas de `loading.tsx`, `error.tsx`, `not-found.tsx` ; retour de paiement ignoré |
| Mouvement | 4 | `prefers-reduced-motion` respecté ; `transition: all` sur 2 routes |
| Accessibilité | 3 | anneau de focus sur les 10 premières tabulations ; 0 cible en échec du critère 2.5.8 sur les 9 routes vérifiées (390 et 1440) ; pas de lien d'évitement |
| Résistance du contenu | 2 | arabe partiel, textes juridiques incomplets, troncatures à 390 |
| Marques de gabarit générique | 2 | accueil : pastilles, sur-titres en capitales, cartes à icône identiques, bandes en dégradé |
| **Total** | **23/45** | indicateur de tendance, pas un objectif |

### Constats

Traitement : **DS** = design system (ISM-56), **Déf.** = définition (ISM-170), **Front** = tâche à ouvrir pour l'équipe front, **RGPD** = registre et textes légaux (`docs/rgpd`).

| # | Gravité | Dimension | Preuve | Constat | Traitement |
|---|---|---|---|---|---|
| 1 | Must | Contraste | `#99a1af` sur `#fafbfc`, 2,51:1 à 18 px (`/`) | noms des administrations illisibles | DS |
| 2 | Must | Contraste | `#99a1af` sur blanc, 2,6:1 à 12 px | textes d'aide et métadonnées (`/nosPacks`, `/dashboard`, `/documents`, packs, paramètres) | DS |
| 3 | Must | Contraste | `#bedbff` sur `#155dfc`, 3,68:1 à 12 px | e-mail dans la barre latérale, toutes les pages de l'espace une fois connecté | DS |
| 4 | Must | Contraste | `emerald-600` (≈ `#009966`) sur `#f3fef9` 3,57:1, sur blanc 3,69:1, à 12 px (axe-core) | texte de succès et « En ligne » | DS |
| 5 | Must | Contraste | blanc sur `#2b7fff`, 3,7:1 (axe-core) | initiales de l'avatar | DS |
| 6 | Must | États | `?checkout=success` et `cancelled` sans effet | l'acheteur ne sait pas si le paiement a abouti | Front |
| 7 | Must | Contenu | tout le texte arabe est rendu en Arial (`globals.css:42`) | IBM Plex Sans Arabic n'est pas appliquée (Chromium, Arial installée) | Front |
| 8 | Should | Mise en page | 390 : onglets 682 px dans 356 px, sans indice | sections de `/settings` cachées | DS |
| 9 | Should | Accessibilité | 390 : tableau 413 px dans 308 px, zone non focalisable (axe) | tableau de `/confidentialite` inaccessible au clavier | Front |
| 10 | Should | Accessibilité | liens de 15 à 20 px de haut, sélecteur de langue 32 à 36 px, filtres 34 px | cibles sous les 44 px recommandés ; 13 à 16 cibles sous 24 px par vue vérifiée, toutes couvertes par l'exception d'espacement | DS |
| 11 | Should | Accessibilité | aucun lien d'évitement | navigation clavier longue (barre latérale d'abord) | DS |
| 12 | Should | Typographie | « MENU » et pastilles à 11 px ; 10 px (`chatIa/page.tsx:139`, `PackWorkspace.tsx:804`) ; 13,5 px hors échelle (`AccueilChat.tsx:329`) ; un champ à 14 px à 390 | texte trop petit, zoom automatique sur iOS | DS |
| 13 | Should | États | aucune page d'erreur ni 404 dédiée | écran par défaut du cadre applicatif | Front |
| 14 | Should | États | `/chatIa` : erreur générique, mention « OpenAI » | message technique, sans suite proposée | Front |
| 15 | Should | Contenu | pages juridiques : bandeau de brouillon citant un chemin de fichier, « [à compléter] », français seul, format de date différent dans les CGV | textes non publiables | Front, RGPD |
| 16 | Should | Contenu | pack en arabe : noms de documents en français | traduction partielle | Front |
| 17 | Should | Contenu | widget de chat : « tu » dans le champ, « vous » dans l'accueil | ton incohérent | Déf. |
| 18 | Should | Marques génériques | accueil ; émojis en icônes : 💡 sur `/login`, messages du widget, accueil du chat de pack, ✓ / ✕ de la pré-vérification | aspect de gabarit | Déf., DS |
| 23 | Should | Jetons | rayons 8 et 24 px, `shadow-sm/md/2xl` hors jetons ; 5 primitives redéfinies dans `settings/ui.tsx` | `DESIGN.md` et le code divergent | DS |
| 19 | Nice | Contenu | « 0.00 Mo » | format de nombre non localisé | Front |
| 20 | Nice | Mouvement | `transition: all` sur `/myFolders` et toutes les pages `/packs/[slug]` | transitions non ciblées | DS |
| 21 | Nice | Mise en page | page de pack à 390 | libellés tronqués | DS |
| 22 | Nice | Navigation | `/profil` redirige vers `/settings` (redirection voulue) | route en double | Front |

Cases à cocher (paiement 16 × 16 px, consentement du widget 14 × 14 px) : taille fixée par le code, mais le libellé cliquable fait partie de la cible, qui dépasse 24 px : pas un défaut bloquant (WCAG 2.5.8).

### Contrôles

- **Faits** : débordement, chevauchement, cibles, contraste (script et axe-core), tailles de texte, structure des titres et repères, focus clavier, mouvement réduit, lecture des 57 captures.
- **Non faits** :
  - thème sombre (la v2 n'en a pas) ;
  - Firefox et WebKit ;
  - mesures en AR, EN, ES, à toutes les largeurs (captures AR à 1280 seulement) ;
  - états de survol ;
  - lecteur d'écran ;
  - contraste sur les dégradés (10 à 61 nœuds par route signalés « à vérifier » par axe-core).

## RGPD : données personnelles à l'écran

| Écran | Données affichées |
|---|---|
| Barre latérale, tiroir mobile (toutes les pages connectées) | nom, e-mail, initiales |
| `/` (connecté) | prénom |
| Widget de chat (visiteur) | e-mail saisi avec consentement (conservé 3 ans au plus), questions et réponses |
| `/dashboard` | prénom, nombre d'achats et montant total dépensé, packs débloqués, avancement des dossiers |
| `/documents` | type, nom de fichier d'origine, taille |
| `/myFolders` | titre, statut, avancement, nombre de dossiers en retard |
| `/packs/[slug]` | noms et tailles des fichiers, verdicts de pré-vérification (bande MRZ, date d'expiration de la pièce d'identité, IBAN), questions et réponses |
| `/chatIa` | questions de l'usager et réponses de l'assistant |
| `/payment/[slug]` | pack acheté, consentement |
| `/settings` | nom (un seul champ), e-mail, langue, mode de connexion, achats (montants et dates), date d'inscription, suppression du compte |
| `/reinitialiser-mot-de-passe`, `/desinscription` | jeton dans l'URL |

- **Captures et planches** : comptes de démonstration uniquement (« Alex Demo »), aucun export hors de l'équipe Figma.
- **Points à traiter dans la suite de l'étude** :
  - l'e-mail est affiché en permanence dans la barre latérale (minimisation) ;
  - le widget collecte l'e-mail d'un visiteur sans compte : base légale, durée et désinscription à porter au registre ;
  - la pré-vérification lit des pièces d'identité et des IBAN : verdicts affichés à l'écran ;
  - les jetons dans l'URL restent dans l'historique du navigateur ;
  - les documents administratifs et les conversations peuvent contenir des données sensibles (titre de séjour, santé) ;
  - la politique de confidentialité est incomplète et en français seulement.

## Limites

- Les planches arabes sont des captures réelles (images), pas des calques éditables : l'import de calques déformait le rendu de droite à gauche.
- Les états « erreur » et « chargement » sont obtenus en simulant la réponse du réseau, pas par une panne réelle.
- Les réponses de l'assistant sont simulées : la pile locale n'a pas de clé de modèle.
- Seules 2 planches portent le badge « État reconstitué depuis le code » (erreur de chargement des pièces, paiement non configuré) : états rendus côté serveur, impossibles à déclencher sans modifier la pile. Les 12 autres états ajoutés viennent d'interactions réelles ou de réponses réseau simulées.
- Redirections non dessinées : pack non acheté → `/payment/<slug>` ; pack déjà acheté → `/packs/<slug>` ; `/login` connecté → `/dashboard` ; page connectée sans session → `/login?callbackUrl`.
- Les 9 composants de mise en page sont des captures ; leur redessin en composants Figma relève du design system (ISM-56).
