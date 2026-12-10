# Plan d'amélioration v6 : qualité, rapidité et standards industriels

Date : 2026-12-09. Fait suite à [PLAN_AMELIORATION_V5B.md](PLAN_AMELIORATION_V5B.md) (leviers d'entraînement et de quantification, mesures de débit) et à [ANALYSE_BUGS_IA_2026-12-09.md](ANALYSE_BUGS_IA_2026-12-09.md) (9 correctifs appliqués).

Ce document dit :
- ce qu'on a ;
- ce qui reste à gagner ;
- comment l'industrie exploite un LLM en production, et où IADAF se situe par rapport à cela.

## 1. Où on en est

| Domaine | État actuel | Mesure |
|---|---|---|
| Modèle | Ministral 3 14B v5B, LoRA SFT en 4 stages, **entraîné sur une base au RoPE cassé** (q/k non permutés) | quality 94,4 %, multilang 97,8 %, docs 91,4 % (température 0) |
| Quantification | NVFP4 AWQ-clip, calibration RAG, KV cache FP8 | top-5 fidèle au BF16 à 94,5 % (Q5 : 99,7 %) |
| Serving | TRT-LLM 1.4.0rc4, FLASHINFER, CUDA graphs, réutilisation de cache de préfixe, 1 GPU portable 16 Go | 55 tok/s par utilisateur ; TTFT p50 0,20 s ; 16 utilisateurs sans erreur |
| RAG | MiniLM-L12 multilingue (2021, 384 dimensions) dans Chroma, top 40 dense puis bonus lexical, top 8, 4,5k caractères | non mesuré séparément |
| Garde-fous | routeur déterministe (refus, finance, checklist), FAQ produit, garde de sortie (écho de consigne, boucle) | 14/14 dans la bonne langue au test de bout en bout |
| Évaluation | sets gold lexicaux (quality, multilang, docs), test de bout en bout local, 139 tests unitaires | pas de juge LLM, pas de set tenu à l'écart, pas de gate CI sur la qualité |
| Observabilité | logs loguru seulement | ni traces, ni métriques LLM, ni retour utilisateur |

**Constat.** Les plus gros gains de qualité ne viennent plus du serving : ils viennent du **réentraînement sur la base corrigée** (v5C) et du **RAG**, qui n'a pas été modernisé depuis le début. Pour la vitesse, le seul levier ×1,5–2 qui reste est le **décodage spéculatif**.

## 2. Qualité

### 2.1 Réentraînement v5C (le plus gros levier)

v5C est prêt (`ml/configs/model_v5c.yaml`, `run_train_v5c.ps1`) : base corrigée, un seul run, perte sur la réponse seule, sans question gold.

| # | Levier | Pourquoi | Effort |
|---|---|---|---|
| Q1 | **Lancer v5C sur la base `-text-hf`** | v5B a appris sur un modèle dont l'attention était brouillée (NLL 4,94 contre 1,68) ; une partie de ses erreurs de faits et de langue vient de là. | 1 à 2 j GPU |
| Q2 | **`max_seq` 1024 → 4096** sur un GPU de 24 Go ou plus (cloud A100, L40S ou H100 à la journée). | En production, le prompt RAG fait environ 1,5 à 2k tokens. À 1024, le modèle n'apprend jamais à répondre **depuis** le contexte : c'est la cause la plus probable des faits inventés malgré une bonne source. | ~10–30 € de GPU cloud |
| Q3 | **Données construites depuis les échecs réels** : chaque mauvaise réponse du test de bout en bout et des tests web devient une paire (question → bonne réponse ancrée dans la source). | C'est la pratique standard : un ensemble qui grandit avec les régressions de production. | continu |
| Q4 | **Passe de préférences (DPO ou ORPO)** courte après le SFT : paires bonne/mauvaise langue, ancré/inventé, refus juste/refus abusif. | Le SFT n'impose pas la langue ni l'humilité. NVFP4 dégrade d'abord le suivi d'instructions : IFEval passe de 77 à 64 sur le NVFP4 publié de ce modèle. | 1 j |
| Q5 | **Faits rares en 5 à 10 paraphrases × 4 langues**, générés depuis la base de connaissances, jamais depuis le gold. | Un fait vu une fois ne survit pas à la 4 bits. | 0,5 j |

### 2.2 RAG : modernisation (gain rapide, sans GPU)

La recherche est la moitié de la qualité : si la bonne source n'arrive pas dans le contexte, le meilleur modèle invente.

| # | Levier | Standard / source | Effort |
|---|---|---|---|
| R1 | **Remplacer MiniLM-L12 par `multilingual-e5-base` ou `bge-m3`**. | Les grands modèles multilingues dominent MTEB-French ; bge-m3 est la référence multilingue sur MIRACL et lit 8192 tokens. MiniLM-L12 date de 2021. | 0,5 j + réindexation |
| R2 | **Vraie recherche hybride** : BM25 sur tout le corpus + dense, fusion RRF. Aujourd'hui, le lexical ne fait que **re-trier les 40 résultats denses** : un document que le dense rate n'est jamais repêché. | Consensus 2026 : BM25 + dense + Reciprocal Rank Fusion ; le dense seul rate les identifiants (CERFA, numéros d'article, sigles). | 0,5 j |
| R3 | **Reranker cross-encoder** (`bge-reranker-v2-m3`, multilingue) sur les 30 à 50 candidats, puis top 5–8. | Pattern « récupération large → re-score » ; quelques ms par requête sur CPU pour 50 candidats. | 0,5 j |
| R4 | **Chunks contextualisés** : préfixer chaque passage par son titre de fiche et sa démarche (« Titre de séjour > Renouvellement > Pièces »). | « Contextual retrieval » (Anthropic) : environ −49 % d'échecs de récupération au top 20 avec embeddings + BM25 contextualisés. Chiffre rapporté de seconde main. | 0,5 j |
| R5 | **Base de connaissances datée et sourcée** : date de vérification par entrée, URL précise (pas `service-public.fr/`), revue tous les 90 jours. | Les sets et les bases « vieillissent » ; c'est la pratique recommandée pour les données de référence. | continu |

### 2.2 bis Résultats R1 à R3 (2026-12-10) : appliqué

Banc : `ml/eval/bench_retrieval.py`, lancé dans l'image ai-service.
- 186 questions : 108 gold et 16 éléments multilingues × 4 langues.
- Corpus sans les patchs dérivés du gold.
- Score : part des mots-clés attendus présents dans le contexte réellement envoyé au modèle (4,5k caractères).

| Recherche | Score | gold FR | AR | EN | Coût par requête (4 threads) |
|---|---|---|---|---|---|
| MiniLM-L12 + bonus lexicaux (avant) | 0,427 | 0,44 | 0,42 | 0,42 | ~10 ms |
| BM25 seul | 0,472 | 0,50 | 0,37 | 0,53 | 0,1 ms |
| e5-small hybride (BM25 + dense, RRF) | 0,528 | 0,53 | 0,56 | 0,52 | 16 ms |
| e5-base hybride | 0,519 | 0,52 | 0,52 | 0,49 | ~25 ms |
| **bge-m3 hybride (retenu)** | **0,558** | 0,55 | 0,55 | 0,59 | **71 ms** |
| e5-small hybride + reranker `mmarco-mMiniLMv2` | 0,560 | 0,60 | 0,48 | 0,54 | 1,75 s |
| e5-small hybride + reranker `bge-reranker-v2-m3` | 0,590 | 0,64 | 0,53 | 0,58 | **16 s** |

**Décisions.**
- **bge-m3 + BM25 fusionnés par RRF** (`rag_service.py`, `bm25.py`) : +31 % par rapport à avant, dont +31 % en arabe et +40 % en anglais.
- **Pas de reranker sur CPU.** Le meilleur gagne encore +0,03, mais coûte 1,7 à 16 s par question. Il redevient intéressant sur un GPU dédié (quelques dizaines de ms) : `_RERANKER_MODEL` l'active.
- **Trouvaille.** PyTorch prend tous les cœurs par défaut, et sur ce CPU de 16 threads, encoder **une** question prenait environ 450 ms au lieu de 9 ms (e5-small) ou 70 ms (bge-m3). Le service en production payait donc ces ~440 ms sur chaque question. Correctif : `RAG_TORCH_THREADS` = 4.

**Bugs corrigés au passage.**
- Changer de modèle d'embeddings cassait l'index : la collection Chroma garde sa dimension (384 → 1024). Elle est désormais recréée à chaque reconstruction.
- `/ai/health/ready` répondait « UP » alors que l'indexation avait échoué. Il exige maintenant que les passages et l'index BM25 soient chargés.

**Coûts.**
- Premier démarrage, ou démarrage après un changement de la base ou du modèle : indexation bge-m3 sur CPU en 9 min 13 s (`start_period` passé à 900 s). Ensuite, l'index est relu depuis le volume.
- Modèle en cache : environ 2,3 Go.

**Test de bout en bout (`e2e_20261210_121126`, mêmes 14 questions).**
- 14/14 réussies, 14/14 dans la bonne langue, 0 erreur jusqu'à 16 utilisateurs.
- TTFT p50 : 0,32 s (avant : 0,20 s ; bge-m3 ajoute ~70 ms d'encodage, et les passages retenus sont plus longs).
- Durée p50 : 2,6 s.

### 2.2 ter Budget de contexte et longueur des réponses (2026-12-10) : appliqué

**Budget de contexte** (`bench_retrieval.py --budgets`, bge-m3 hybride, même métrique) :

| Contexte envoyé | Brut | Sans lignes `source:` / `tags:` |
|---|---|---|
| 4 500 caractères (avant) | 0,558 | 0,572 |
| 6 000 | 0,604 | 0,624 |
| **8 000 (retenu)** | 0,645 | **0,656** |
| 10 000 | 0,662 | 0,682 |

- Retenu : 8 000 caractères sans les lignes de métadonnées, soit **+18 %** de mots-clés attendus dans le contexte. `_TOP_K` passe de 8 à 14 pour que ce soit le budget qui limite, pas le nombre de passages.
- Au-delà de 8 000, le gain s'aplatit et chaque tranche de 1 000 caractères ajoute environ 270 tokens de prefill.
- Coût mesuré : TTFT p50 de 0,32 à 0,44 s.
- Les sources renvoyées sont désormais celles réellement montrées au modèle (avant : tous les passages retrouvés).

**Longueur des réponses** (`probe_prompt_variants.py`, 3 tirages par question, réponses générées en direct) :

| Consigne | FR | ES | AR | Verdict |
|---|---|---|---|---|
| Aucune | 1 169 | 1 964 | 1 651 | — |
| « 80 à 200 mots » dans le message système (**retenue**) | 1 094 | 1 961 | 1 724 | Effet faible, rien de dégradé |
| La même, en fin de message utilisateur | 872 | 2 104 | 1 398 | Instable |
| « 250 mots, une ligne par élément » | 1 109 | 2 087 | 621 | AR se mélange au français |
| « 5 points maximum » | 266 | 969 | 220 | **Rejetée** : omet des pièces exigées, et ES a répondu en français |

Les valeurs sont les longueurs médianes en caractères.

- Avec ce modèle affiné, la longueur vient surtout des données d'entraînement : une consigne ne la change qu'à la marge, sauf à couper de l'information.
- Le vrai levier est v5C (réponses cibles plus courtes, sans répéter les mêmes pièces pour chaque cas) ou un DPO qui préfère la réponse concise.
- La consigne retenue garde aussi « ne recopie pas l'état du dossier ni le contexte ».

**Test de bout en bout (`e2e_20261210_122509`).**
- 14/14 réussies, 14/14 dans la bonne langue, 0 erreur jusqu'à 16 utilisateurs.
- La réponse la plus longue passe de 2 170 à 1 065 caractères (de 10,5 s à 4,9 s). La médiane reste à 2,6 s.
- Une réponse arabe a recopié des pseudo-consignes en boucle. Le détecteur de boucle l'a coupée à 431 caractères. Ce n'est pas reproduit en 30 tirages directs : c'est un cas rare, connu, à traiter par v5C/DPO.

**Conformité AI Act art. 50 et retours utilisateurs.**
- Mention permanente sous la saisie des trois chats (accueil, assistant, pack), en 4 langues : l'utilisateur échange avec une IA qui peut se tromper, et doit vérifier sur service-public.gouv.fr.
- Badge « Réponse générée par IA » sous chaque réponse. Il remplace le badge « OpenAI », qui était faux depuis le passage au modèle local.
- 👍/👎 sous chaque réponse enregistrée (assistant et pack). Un second clic retire la note.
  - Route `POST /ai/feedback` : `message_id` et `rating` 1, -1 ou 0. Seul le propriétaire de la conversation peut noter, comme pour la reprendre.
  - Colonnes `feedback` et `feedback_at` sur `ai.messages` (migration 0002) : même rétention de 30 jours et même effacement que la conversation.
  - `message_id` est renvoyé par `/chat` et par l'événement `done` du stream.
- Utilisation : les réponses 👎 deviennent la file de revue humaine et, une fois corrigées, des paires DPO (« préférée / rejetée »).

### 2.2 quater Pré-vérification des pièces : OCR local et type reconnu (2026-12-10) : appliqué

**Avant :** les scans et les photos n'étaient pas lus, car l'OCR passait par une API externe (Mistral), désactivée pour ne pas envoyer les pièces à un tiers. Seule la qualité de l'image était vérifiée. Le contrôle de type répondait « cohérent » tant qu'il ne voyait rien de contradictoire.

**Maintenant :**
- **OCR Tesseract 5.5 dans le conteneur ai-service** (fra + eng) ; l'image ne quitte pas le service. C'est le fournisseur par défaut (`OCR_PROVIDER=tesseract`) ; `mistral` reste possible avec un DPA, `off` désactive l'OCR.
  - PDF scannés : 3 pages au plus, rendues à 300 dpi.
  - Photos : agrandies à 2 400 px, lues en mode « texte épars » (psm 11). Sur la photo réelle d'un titre de séjour, on passe de 16 mots lus à 575, et la MRZ devient lisible.
- **Reconnaissance positive du type :**
  - Chaque libellé de pack attend un ou plusieurs types (carte d'identité, passeport, titre de séjour, visa, domicile, ressources, RIB, assurance maladie, acte de naissance, fiscal, travail).
  - Le texte lu doit en porter les marques ; la MRZ compte comme preuve forte.
  - S'il ressemble clairement à autre chose (au moins 2 marques), l'avertissement le nomme (« ressemble plutôt à un justificatif de domicile »).
  - Sans aucune marque, le résultat est « inconnu », jamais « ok ».

**Sur les 13 vrais documents** (compte de test, pack « Titre de séjour ») :

| Pièce | Avant | Après |
|---|---|---|
| Carte d'identité (photo) | non lue | type reconnu (c'est un passeport, accepté pour ce libellé) |
| Titre de séjour (photo) | non lue | type reconnu ; MRZ lue et valide ; **expiré le 13/07/2026** |
| Justificatif de domicile (PDF scanné) | non lu | type reconnu ; **daté du 15/06/2026, plus de 3 mois** |
| Visa, Justificatif de ressources | « cohérence apparente » | type reconnu |

- Coût : environ 0,4 s par PDF scanné et 1,4 à 3,7 s par photo, sur CPU.

**Dates de validité (suite, même jour).**
- **Lecteur MRZ tolérant aux erreurs d'OCR :**
  - il répare un caractère en trop ou manquant ;
  - il corrige les confusions O/0, I/1, S/5… dans les champs qui ne contiennent que des chiffres ;
  - il ne garde que la lecture dont les chiffres de contrôle sont valides : une MRZ falsifiée reste signalée.
  - Il lit aussi les vignettes visa (MRV-A, MRV-B), qui n'ont pas de chiffre de contrôle final.
- **Résultat sur la photo de la pièce d'identité :** la MRZ (45 caractères lus au lieu de 44) est maintenant lue et cohérente ; « valable jusqu'au 09/11/2027 ».
- **Visa :** la pièce déposée est l'attestation ANEF de validation du VLS-TS. Elle ne contient pas la date de fin du visa. Le contrôle le dit maintenant et renvoie à la vignette visa du passeport, au lieu de « date non lue ».

### 2.2 quinquies Résultats conservés, tri des pièces, alertes dans le chat (2026-12-10) : appliqué

- **Résultats conservés :**
  - Le dernier résultat de pré-vérification de chaque pièce est stocké dans `ai.document_checks` (migration 0003) : statuts et messages fixes, jamais le texte lu.
  - Le front les relit à l'ouverture du pack (`GET /api/documents/checks`).
  - Purge après 180 jours, comme les pièces ; effacement avec le compte.
- **Analyse dès le dépôt :** chaque pièce est vérifiée aussitôt déposée, sans attendre « Vérifier mon dossier ».
- **Tri des fichiers déposés en vrac :**
  - L'analyse reçoit les cases encore vides du pack et propose la plus précise qui correspond au type reconnu (`suggest_slot`), seulement sur preuve claire (MRZ ou au moins 2 marques).
  - Le bouton « Ranger dans « … » » redépose le fichier dans la case et retire l'original.
- **Chat :** il reçoit le statut de chaque pièce (`piece_statuses`). « Qu'est-ce qui me manque ? » liste les pièces manquantes, puis les pièces « À refaire » (en erreur) et « À vérifier » (en alerte), en 4 langues.
- **Vérifié dans le navigateur avec les vrais documents :**
  - les résultats sont toujours là après rechargement ;
  - le chat cite « À refaire : Justificatif de domicile » ;
  - un avis d'échéance déposé en vrac est proposé pour « Justificatif de domicile » et rangé en un clic ; l'analyse automatique relève alors qu'il est trop ancien.

### 2.2 sexies Alertes et rappels (2026-12-10) : appliqué

L'offre affichait « Alertes (dates, RDV) » sans que rien ne soit implémenté.

**Règles** (`ai-service/app/alerts.py`, d'après service-public F2209 : renouvellement en ligne au plus tôt 4 mois et au plus tard 2 mois avant la fin de validité) :

| Pièce | Alerte | Gravité | E-mail |
|---|---|---|---|
| Titre de séjour / visa | 150 jours avant : la fenêtre ouvre le … | info | non |
| | fenêtre ouverte (4 mois avant) | alerte | oui |
| | 14 jours avant la date limite (2 mois avant) | alerte | oui |
| | date limite dépassée | erreur | oui |
| | expiré | erreur | oui, avec le lien France Services |
| Passeport / carte d'identité | 90 jours avant, puis expiré | alerte / erreur | oui |
| Justificatif de domicile | 14 jours avant ses 3 mois, puis trop ancien | info / alerte | non (application seulement) |

**Fonctionnement :**
- **Service IA :**
  - les dates sont lues lors de l'analyse et stockées (`expires_on`, `dated_on`, migration 0004) ;
  - `GET /ai/alerts` renvoie les alertes de l'utilisateur ;
  - `POST /ai/alerts/claim` (scope `alerts:send`, sans compte) remet chaque rappel une seule fois par pièce, type et étape (`ai.alerts_sent`), même avec plusieurs instances.
- **Front :**
  - possède les comptes et l'envoi d'e-mails ;
  - la tournée quotidienne part de `src/instrumentation.ts`, 60 s après le démarrage puis toutes les 24 h ; `REMINDERS_ENABLED=false` la désactive ;
  - les rappels par e-mail sont actifs par défaut, avec une désinscription dans Paramètres → Préférences (colonne `users.app_users.reminder_emails`) et un lien de désinscription dans chaque e-mail ;
  - les alertes s'affichent sur le tableau de bord et en haut de la page du pack, en 4 langues.
- **Suppression d'une pièce :** son pré-contrôle et ses alertes disparaissent avec elle (`DELETE /ai/documents/{id}/check`).

**Vérifié en local** (Mailpit, compte de test, vrais documents) :
- 1 e-mail « action urgente » envoyé pour le titre de séjour expiré le 13/07/2026, avec les liens ANEF et France Services ;
- la tournée suivante n'envoie rien (pas de doublon) ;
- une fois l'utilisateur désinscrit, la tournée trouve un rappel dû mais n'envoie aucun e-mail ;
- les alertes s'affichent sur le tableau de bord et sur la page du pack.

**Limites :**
- ~~L'e-mail est en français~~ → corrigé : la langue est enregistrée sur le compte (`users.app_users.language`), appliquée sur tous ses appareils et utilisée pour les e-mails (vérifié en espagnol). Un visiteur non connecté garde le cookie de l'appareil, et cette langue est reprise à l'inscription.
- Un rappel tombé pendant une désinscription est considéré comme remis.
- Langue (2026-12-10) :
  - le site s'ouvre en français ; au premier passage (ni cookie ni langue sur le compte), une fenêtre rédigée dans les 4 langues propose le choix, retenu sur l'appareil et sur le compte ;
  - les noms des pièces sont traduits partout : alertes, e-mails, pièces ajoutées, avec la variante « (2) » ;
  - tous les messages de pré-contrôle ont une traduction (format, type de pièce, SIRET, pièce attendue, attestation de validation du visa).
- Les rendez-vous (« RDV ») ne sont pas encore modélisés.

### 2.3 Mesure honnête (pré-requis pour savoir si ça s'améliore)

| # | Levier | Standard | Effort |
|---|---|---|---|
| M1 | **Set de test tenu à l'écart** (jamais vu à l'entraînement ni pendant les réglages), stratifié par intention, langue, difficulté et type d'échec. | Pratique standard des « golden datasets ». | 0,5 j |
| M2 | **Métriques RAG** : *faithfulness* (part des affirmations soutenues par le contexte) et *context recall* (part des sources utiles récupérées). | Ragas 0.4 (`ragas.metrics.collections`), aussi dans NeMo Evaluator. | 1 j |
| M3 | **Juge LLM d'une autre famille** que le modèle servi, calibré sur une centaine de réponses notées à la main ; raisonnement du juge conservé ; prompt du juge versionné dans git. | Un juge favorise sa propre famille (+10 % de victoires observé pour GPT-4). | 1 j |
| M4 | **Gate CI bloquante** : `pytest` plus un mini-set (environ 50 questions) sur chaque PR de l'ai-service ; une baisse de plus de N points fait **échouer** la build. | « Des évaluations en CI sans politique bloquante produisent des rapports, pas des gates. » | 1 j |

## 3. Rapidité

| # | Levier | Effet attendu | Effort |
|---|---|---|---|
| S1 | **Décodage spéculatif EAGLE-3 entraîné nous-mêmes.** Aucune tête EAGLE-3 publiée pour Ministral 3 : Mistral en publie pour Large 3 et Medium 3.5, pas pour la famille 3B/8B/14B. ModelOpt (module speculative) et SpecForge savent en entraîner une ; TRT-LLM la sert via `Eagle3DecodingConfig`. | ×1,5 à ×2,5 sur le décodage à faible concurrence. La vérification garantit des sorties identiques au modèle de base, donc aucune perte de qualité. Gain qui fond au-delà d'environ 16 utilisateurs. | 1 j GPU (après v5C, car la tête dépend des poids) |
| S2 | **Brouillon Ministral 3 3B** (même tokenizer) si S1 est trop coûteux. | ×1,3 à ×1,8 estimé, mais environ 2 Go de VRAM pris sur le cache KV. | 0,5 j |
| S3 | **Ordre du prompt pour le cache de préfixe** : partie fixe (langue, règles) d'abord, partie variable (glossaire, contexte, état) ensuite. C'est déjà le cas depuis les correctifs ; garder ce préfixe identique au token près, et y mettre aussi le glossaire complet plutôt que les seules lignes détectées. | TTFT déjà à 0,20 s ; gain surtout en charge. | 0,25 j |
| S4 | **Réponses courtes par défaut** : `max_tokens` 600 (fait). Ajouter au prompt une consigne de longueur (« 120 à 200 mots sauf liste ») et la mesurer : à 55 tok/s, chaque 100 tokens en moins coûte 1,8 s de moins. | Durée p50 de 2,1 s à environ 1,5 s. | 0,25 j |
| S5 | **v5A 8B** pour les heures de forte charge, ou comme brouillon. | ×1,6 tok/s, ×2 capacité KV ; qualité à mesurer. | 0,5 j |
| S6 | **Mise à l'échelle** : SLO explicites (TTFT p95 < 1 s, TPOT p95 < 40 ms) et mesure du *goodput* (part des requêtes qui tiennent les deux SLO), plutôt que le seul débit agrégé. À plusieurs GPU : routage selon le nombre de tokens de prefill **nouveaux** et la taille du batch, pas selon le seul taux de hit du cache. | Pratique et recherche 2026 sur le serving. | quand il y aura plus d'un GPU |

Déjà testé et écarté sur ce PC (voir V5B §5) :
- **prefill par morceaux** : manque de mémoire (OOM) ;
- **décodage spéculatif Suffix Automaton** : plantage avec FLASHINFER.

## 4. Standards industriels pour exploiter l'IA : où on en est

| Domaine | Standard | IADAF aujourd'hui | À faire |
|---|---|---|---|
| **Évaluation** | 3 couches : offline (set versionné), gate CI bloquante, échantillonnage de la production avec juge. | offline lexical seulement | M1–M4, puis échantillonnage hebdomadaire de 1 à 5 % des conversations (anonymisées) |
| **Observabilité** | Traces OpenTelemetry avec les conventions **GenAI** (`gen_ai.*` : modèle, tokens, latence ; encore expérimentales en 2026, mais Langfuse, Datadog et d'autres les ingèrent). **Langfuse auto-hébergé** comme backend (open source, garde les données en UE). | logs | Instrumenter `llm_service` et `rag_service` (une span par requête LLM et par recherche), **sans capturer les contenus par défaut** (RGPD) ; exporter les métriques Prometheus de TRT-LLM. |
| **Retour utilisateur** | Pouce haut/bas + motif sur chaque réponse ; les « bas » alimentent le set de régression et les paires DPO. | aucun | Bouton dans le chat + table `ai.feedback` (id de conversation, note, motif, sans le texte) |
| **Sécurité** | **OWASP Top 10 LLM 2025** : LLM01 injection de prompt, LLM02 fuite de données sensibles, LLM07 fuite du prompt système, LLM09 désinformation… Garde-fous **hors du modèle** : le prompt système seul ne protège pas. | Bonne base :<br>• consignes dans le système et texte de l'utilisateur à part ;<br>• routeur de refus ;<br>• garde de sortie ;<br>• aucune pièce envoyée au LLM. | Ajouter :<br>• un test d'injection (« ignore les règles… ») dans la gate CI ;<br>• un filtre de sortie PII (IBAN, numéro d'étranger, NIR) ;<br>• une revue LLM07, car le modèle a déjà recopié l'état du dossier. |
| **Conformité UE** | **AI Act, article 50, en vigueur depuis le 2 août 2026** : informer clairement l'utilisateur qu'il parle à une IA, sauf si c'est évident. RGPD : minimisation et durées de conservation. | L'IA est mentionnée dans le message d'accueil et les CGV ; conservation documentée (180 j pour les pièces, 30 j pour les conversations). | Mention permanente « Assistant IA — peut se tromper, vérifiez sur service-public.fr » **dans chaque fenêtre de chat** (pas seulement à l'accueil). Fiche modèle : données, limites, évaluations. |
| **Gestion des versions** | Modèle, prompt, base de connaissances et seuils versionnés **ensemble** ; déploiement progressif (canary) ; retour arrière en un geste. | empreinte de la base de connaissances (fait) ; prompts dans le code | Exposer `model`, `prompt_version` et `kb_fingerprint` dans `/ai/health` et dans chaque trace ; garder la version N-1 du modèle prête à servir. |
| **Coût / capacité** | SLO TTFT/TPOT, goodput, file d'attente avec limite (refuser proprement plutôt que tout ralentir). | 16 utilisateurs sans erreur, aucun SLO formel | S6 ; limite de concurrence par utilisateur côté gateway |

## 5. Ordre proposé

| Étape | Contenu | Durée | Gain attendu |
|---|---|---|---|
| 1 | **M1 + M2 + M4** (set tenu à l'écart, faithfulness/recall, gate CI) | 2 j | savoir ce qu'on gagne vraiment |
| 2 | **R1 + R2 + R3** (embedder, BM25 + RRF, reranker) | 1,5 j | moins d'inventions sur les faits rares ; à mesurer avec M2 |
| 3 | **Q1 + Q2** (v5C à 4096 sur GPU cloud) puis réexport NVFP4 AWQ et **S1** (tête EAGLE-3 sur v5C) | 3 j dont 2 GPU | le plus gros saut de qualité ; décodage ×1,5–2 |
| 4 | **Observabilité + retour utilisateur + mention IA permanente** | 2 j | exploitation « standard industrie », conformité article 50 |
| 5 | **Q4** (DPO sur les échecs collectés à l'étape 4) | 1 j | langue et refus vers 100 % |

## Sources

- Décodage spéculatif :
  - [TRT-LLM `Eagle3DecodingConfig` (1.4.0rc4)](https://nvidia.github.io/TensorRT-LLM/1.4.0rc4/llm-api/reference/Eagle3DecodingConfig.html) ;
  - [NVIDIA, modèles Mistral 3 accélérés](https://developer.nvidia.com/blog/nvidia-accelerated-mistral-3-open-models-deliver-efficiency-accuracy-at-any-scale/) ;
  - [Mistral Medium 3.5 EAGLE](https://huggingface.co/mistralai/Mistral-Medium-3.5-128B-EAGLE) ;
  - [SpecForge](https://arxiv.org/pdf/2603.18567) ;
  - [SPEED-Bench](https://arxiv.org/pdf/2604.09557) ;
  - [NeMo AutoModel, entraînement EAGLE-3](https://docs.nvidia.com/nemo/automodel/latest/nemo-automodel/nemo_automodel/recipes/speculative_decoding/train_eagle3.md).
- RAG :
  - [Hybrid search et re-ranking en production](https://towardsdatascience.com/hybrid-search-and-re-ranking-in-production-rag) ;
  - [RAG in production in 2026](https://dev.to/nexmind_ai/rag-in-production-in-2026-beyond-naive-chunk-and-embed-3803) ;
  - [MTEB-French](https://arxiv.org/html/2405.20468v2) ;
  - [Making Text Embedders Few-Shot Learners (bge)](https://arxiv.org/pdf/2409.15700).
- Évaluation :
  - [MLflow, évaluation continue](https://mlflow.org/articles/continuous-llm-evaluation/) ;
  - [Langfuse, tests de régression LLM](https://langfuse.com/resources/engineering/llm-regression-testing) ;
  - [NVIDIA, métriques RAG](https://docs.nvidia.com/nemo-platform/latest/documentation/evaluate-models/metrics/rag-metrics) ;
  - [Guide des métriques RAG 2026](https://dev.to/dublecc/rag-evaluation-metrics-guide-2026-faithfulness-context-precision-and-how-to-score-a-pipeline-46gi).
- Observabilité :
  - [Conventions OpenTelemetry GenAI](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-spans/) ;
  - [Langfuse et OpenTelemetry](https://langfuse.com/docs/opentelemetry/overview) ;
  - [État des conventions GenAI en 2026](https://dev.to/azena-ai/opentelemetrys-genai-semantic-conventions-are-not-stable-yet-heres-what-actually-shipped-in-2026-3mke).
- Sécurité :
  - [OWASP Top 10 LLM 2025 (HackerOne)](https://www.hackerone.com/blog/owasp-top-10-llms-2025-how-genai-risks-are-evolving) ;
  - [Trend Micro, OWASP Top 10](https://www.trendmicro.com/en_us/what-is/ai/owasp-top-10.html) ;
  - [Barracuda, mises à jour 2025](https://blog.barracuda.com/2024/11/20/owasp-top-10-risks-large-language-models-2025-updates).
- Conformité :
  - [Commission européenne, 2 août 2026](https://commission.europa.eu/news-and-media/news/safer-and-more-transparent-ai-2026-08-02_en) ;
  - [Cooley, obligations de transparence de l'AI Act](https://www.cooley.com/news/insight/2026/2026-08-03-eu-ai-act-transparency-obligations-take-effect-2-august-2026).
- Serving :
  - [Survey sur la gestion du cache KV](https://arxiv.org/pdf/2607.02574) ;
  - [Routage tenant compte du cache KV](https://arxiv.org/html/2603.15202v2).
