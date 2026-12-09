# Plan d'amélioration v5B : qualité vers 100 % et débit tok/s

Date : 2026-12-08. Point de départ : Ministral 3 14B v5B stage3b, NVFP4 (ModelOpt 0.37), servi par TRT-LLM 1.4.0rc4 sur une RTX 5080 Laptop 16 Go.

## 1. Où on en est

| Éval | TRT v5B NVFP4 | GGUF Q5 v5B | Écart |
|---|---|---|---|
| docs | 100 % | 94,3 % | NVFP4 meilleur |
| quality | 90,7 % (98/108) | 98,2 % (106/108) | −8 cas |
| multilang | 95,7 % (88/92) | 98,9 % (91/92) | −3 cas |

Débit (prompts courts) : 53 tok/s à C=1 ; 51 à C=16 ; 32 à C=128 ; 4,7k tok/s agrégés à C=256, sans erreur.
Débit (profil docs, prompt d'environ 6k tokens) : 50,6 / 48,5 / 47,3 / 41,6 / 33,7 tok/s par utilisateur à C = 1 / 2 / 4 / 8 / 16.

### Lecture des 10 échecs quality sous TRT

Ces échecs ne sont pas du bruit. On les range en trois familles.

1. **Réponses apprises par cœur que la 4 bits efface** (q076 VLS-TS « Talents », q099 durée de conservation 180 j/RGPD).
   - Ces deux questions avaient été injectées depuis le gold dans les données de stage 3.
   - Le modèle les avait mémorisées ; la quantification NVFP4 détruit ce genre de souvenir fragile.
   - Le GGUF Q5 les réussit parce que la 5 bits est plus fidèle.
   - Ces deux points ne sont pas de la qualité réelle : c'est de la fuite du gold.
2. **Faits fragiles ou hallucinations** (q014 médecin traitant « ANTS (Ameli) », q033 délai CAF, q075 RIB IADAF, q078 préavis CAF 2 mois, q088 avis d'imposition, q096 accord algérien, q104 préremplissage).
   - Ce sont des faits rares dans le corpus.
   - Le modèle Q5 les retrouve de justesse ; le NVFP4 bascule du mauvais côté.
   - q075 échoue même en Q5.
3. **Suivi de langue** (multilang : `vitale_pas_domicile_en` répond en français, `scan_flou_es` répond en anglais, `sejour_renouvellement_ar` contenu faible).
   - Plus `ame_en`, qui est un faux négatif du détecteur de refus, donc un bug d'éval et non du modèle.

### Pourquoi « 100 % » est trompeur aujourd'hui

- **Le set quality n'est pas tenu à l'écart.**
  - Des questions gold ont été injectées dans les stages 2, 3 et 3b (corrigé depuis par `gold_guard`, mais l'adapter actuel en a profité).
  - Un 100 % sur ce set mesurerait la mémoire, pas la généralisation.
- **Le score est lexical** (mots-clés attendus).
  - Il sanctionne des réponses justes mais formulées autrement : q096 est « partiel », q028 AR a des mots-clés manquants.
  - Il laisse aussi passer des réponses fausses qui contiennent le bon mot.
- **La quality est évaluée sans RAG**, alors qu'en production chaque réponse passe par le RAG.
  - Les faits rares (famille 2) sont justement ceux que le RAG doit fournir.

**Conclusion** : avant de viser 100 %, il faut rendre la mesure honnête. Sinon on optimise le chiffre au lieu du modèle.

## 2. Qualité : leviers classés par rapport gain/coût

### A. Mesure (à faire en premier, coût faible)

| # | Levier | Gain attendu | Coût |
|---|---|---|---|
| A1 | Couper le set gold en dev (ajustements) et test caché (jamais vu à l'entraînement ni pendant les réglages). Régénérer les données sans gold (`gold_guard` actif). | Chiffre fiable | 0,5 j |
| A2 | Éval quality **avec RAG** (même chemin que l'ai-service). | Mesure de la prod réelle ; la famille 2 devrait remonter | 0,5 j |
| A3 | Juge LLM (ou correspondance sémantique) en plus des mots-clés ; corriger le détecteur de refus (`ame_en`). | Supprime les faux échecs (q096, q028, ame_en) | 1 j |

### B. Entraînement (retrain v5C, environ 1 à 2 jours de GPU)

| # | Levier | Pourquoi | Gain attendu |
|---|---|---|---|
| B1 | **Masquer la perte sur le prompt** : perte uniquement sur la réponse de l'assistant. Avec TRL, passer `assistant_only_loss=True` (le chat template Mistral doit recevoir des balises `{% generation %}`) ou utiliser un dataset prompt/completion. | `train_qlora.py` entraîne sur tout le texte (`dataset_text_field: text`) : le modèle apprend à recopier le système et le contexte RAG au lieu de répondre. | Classique : +1 à +3 pts, moins d'hallucinations |
| B2 | **`max_seq` 1024 → 4096 ou 6144** avec des exemples RAG réalistes (contexte complet). | En prod, le prompt fait environ 5,9k tokens. Entraîné à 1024, le modèle n'a jamais vu ses vrais prompts, qui étaient tronqués ou raccourcis. | Gros levier pour l'ancrage dans le contexte (« répondre d'après les sources ») |
| B3 | **Un seul run SFT consolidé** au lieu de la chaîne stage2 → 3 → 3b. | Les stages successifs surapprennent les patchs ciblés et font dériver le reste (oubli catastrophique). | Stabilité, moins de régressions croisées |
| B4 | Rang LoRA 16 → 32 ou 64 (alpha = 2r) sur toutes les couches linéaires. | Plus de capacité pour les faits FR/administratifs. Coût VRAM modéré en QLoRA. | +0,5 à +2 pts |
| B5 | **Augmenter les faits rares** : 5 à 10 paraphrases par fait de la famille 2, en FR, EN, ES et AR, générées depuis la base de connaissances et non depuis le gold. | Un fait vu une seule fois ne survit pas à la 4 bits. Un fait vu sous plusieurs formes, si. | Corrige la famille 2 de façon généralisable |
| B6 | **DPO/ORPO sur la langue** : paires (bonne langue, mauvaise langue) et (refus correct, hallucination). | Le SFT seul n'impose pas la langue de réponse ; une passe de préférences courte le fait bien. | Multilang vers environ 100 % |
| B7 | **Ajustement du prompt système** (sans entraînement) : règle « réponds dans la langue de la question » placée en dernier, juste avant la question. | L'ai-service détecte déjà la langue ; l'instruction doit être la plus proche possible de la question. | +1 à +2 cas multilang, coût quasi nul |

### C. Quantification (garder NVFP4 pour la vitesse, réduire la perte)

| # | Levier | Détail | Gain / coût |
|---|---|---|---|
| C0 | **Vérifier les noyaux NVFP4 sur sm_120** : comparer les logits NVFP4 et BF16 sur quelques prompts. | L'issue TRT-LLM #14154 (ouverte) signale des sorties fausses de `nvfp4_gemm` sur une RTX 5060 Ti (sm_120). Un noyau partiellement faux expliquerait une partie de l'écart. | 1 h, à faire avant le reste |
| C1 | **Calibration sur le domaine** | Conversations RAG réelles passées par le chat template, longueur 2048 à 4096. NVIDIA juge 128 à 512 échantillons suffisants : c'est la **forme** des échantillons qui compte, pas le nombre. | Gain modeste ; 1 h d'export |
| C2 | **`NVFP4_AWQ_CLIP_CFG`** ou `NVFP4_AWQ_LITE_CFG` | Disponibles dans le ModelOpt installé ; servis comme du NVFP4 standard. Aucun chiffre publié sur NVFP4 : il faut le mesurer. | Inconnu (probablement 1 à 4 pts) ; débit identique |
| C3 | **`mtq.auto_quantize`** (précision mixte) | Garde en FP8 ou en BF16 les couches les plus sensibles (attention notamment) et met le reste en NVFP4. RedHat exclut `self_attn` de son NVFP4 Ministral 3 14B. **Non vérifié** : le chargement par TRT-LLM d'un checkpoint mixte sur sm_120. | Proche de la qualité FP8, environ 10 à 20 % de débit en moins |
| C4 | **QAD** (distillation consciente de la quantification depuis le BF16) | Levier le plus fiable publié : Nemotron 9B AIME 71,1 BF16 / 69,8 PTQ / 71,5 QAD. Les exemples ModelOpt demandent environ 2 GPU de 80 Go. | Retrouve le BF16 ; nécessite un GPU cloud (H100/B200) |
| C5 | Repli FP8 ou W4A16 | Un 14B en FP8 pèse environ 14 Go : il ne tient pas avec son cache KV. TRT-LLM 1.4 sur sm_120 ne supporte que NVFP4, FP8 et KV FP8 (pas W4A16 AWQ ni W4A8). | Non viable sur ce PC |

À noter : la version NVFP4 publiée par RedHat du même modèle garde 97,5 % du BF16 en moyenne, mais **IFEval passe de 77,3 à 63,6**. Le suivi d'instructions (langue de réponse, refus, format) est donc la faiblesse connue de ce modèle en 4 bits. Cela confirme l'intérêt de B6 (DPO) et de C3/C4.

## 3. Débit (tok/s) : leviers classés

Mesures du serveur actuel :
- cache KV en **BF16** (`kv_cache_dtype=auto`, point de contrôle sans quantif KV) ;
- **2,98 Gio** de cache KV ;
- environ 160 Kio par token, soit environ **19k tokens** en tout, donc **3 requêtes docs pleines (6k) en parallèle** seulement ;
- c'est pour ça que le débit docs chute dès C=8 ;
- la réutilisation du cache (`cache_reuse=True`) est **déjà active** ; le prefill par morceaux (`chunked_prefill`) est **désactivé**.

| # | Levier | Effet attendu | Coût |
|---|---|---|---|
| D1 | **Cache KV en FP8** : `kv_cache_config.dtype: fp8` (supporté avec NVFP4 sur sm_120 d'après la matrice TRT-LLM 1.4), ou réexport avec des échelles KV calibrées. Mesure publiée sur une RTX 5090 avec Qwen3-8B : la capacité KV passe de 79k à 265k tokens. | Capacité ×2 (environ 38k tokens). Profil docs : environ 2× plus d'utilisateurs avant la chute ; attention plus rapide en décodage long. Perte de qualité négligeable en général (à vérifier en éval). | 1 h (réexport) |
| D2 | **Réutilisation du préfixe partagé** : mettre le prompt système et les règles RAG **au début et identiques** à chaque requête, les sources variables à la fin. | Déjà actif côté TRT, mais l'ai-service doit garder le préfixe stable au token près. Prefill divisé par 2 ou 3 sur la partie commune, TTFT réduit. | 0,5 j (ai-service) |
| D3 | **Prefill par morceaux** (`enable_chunked_prefill: true`, `max_num_tokens` 8192). | Évite qu'un prefill de 6k bloque le décodage des autres : latence par utilisateur plus régulière en multi-utilisateurs. | Config seule |
| D4 | **Décodage spéculatif.** Commencer par le Suffix Automaton (`SADecodingConfig`, qui remplace le n-gram déprécié) : aucun modèle supplémentaire. Ensuite, essayer un brouillon Ministral 3 3B (même tokenizer Tekken) avec `draft_len_schedule` pour couper la spéculation quand le batch grossit. Il n'existe pas de tête EAGLE-3 publiée pour Ministral 3. | ×1,3 à ×2 à faible concurrence (C=1 à 4), estimation non publiée pour Mistral et à mesurer. Le gain devient nul au-delà d'environ 16 utilisateurs. Le SA convient bien au RAG, où la réponse recopie le contexte. | SA : config ; brouillon 3B : environ 2 Go de VRAM pris sur le cache KV |
| D5 | **Réduire le prompt** : 4,5k caractères de contexte RAG → top-k plus serré, dédoublonnage, règles plus courtes. | Moins de prefill, plus d'utilisateurs dans le cache KV. | 0,5 j |
| D6 | **Charger le modèle depuis le système de fichiers ext4 de WSL** au lieu de `/mnt/c`. | Démarrage plusieurs fois plus rapide (pas de gain de débit). | 10 min |
| D7 | **Option v5A 8B** en NVFP4 pour les usages à fort trafic. | Environ ×1,6 tok/s et ×2 de capacité KV, au prix de la qualité. | Export de 1 h |

Gain cumulé réaliste sur ce PC :
- D1 + D3 + D4 (SA) + D2 ;
- un utilisateur seul : environ 53 → **80 à 110 tok/s** ;
- profil docs à C=16 : environ 34 → **45 à 55 tok/s par utilisateur** ;
- capacité docs simultanée **×2**.

## 4. Ordre proposé

1. **A1 à A3 et B7** (mesure honnête et prompt) : 2 j. On saura ce qu'il reste vraiment à corriger.
2. **D1, D3, D4 (SA) et D6** : config serveur et KV FP8, 0,5 j. Gain de débit immédiat ; réévaluer ensuite la qualité.
3. **C0, puis C1 et C2** : vérification des logits, calibration sur le domaine, AWQ-clip. Compter 0,5 j. Objectif : ramener quality vers le niveau du Q5 (environ 97 à 98 %).
4. **Retrain v5C : B1, B2, B3, B5, puis B6.** Environ 2 j de données et 1 à 2 j de GPU. C'est là qu'on vise 100 % sur un set **tenu à l'écart**.
5. Si l'écart NVFP4/BF16 reste supérieur à 1 pt : **C3** (auto_quantize), puis **C4** (QAD sur GPU cloud).

## 5. Mesures du 2026-12-09 (RTX 5080 Laptop, TRT-LLM 1.4.0rc4, NVFP4 v5B)

### Débit

Le banc docs envoie désormais un **document différent par utilisateur** (`bench_throughput.py --unique`). L'ancien banc envoyait le même prompt de 6,4k tokens à tout le monde : le cache de préfixe rendait le prefill gratuit. Les anciens chiffres docs (34 tok/s par utilisateur à C=16) étaient donc **trop optimistes**.

Profil docs, prompts uniques de 6,4k tokens, 128 tokens générés (agrégé en tok/s / par utilisateur en tok/s / latence médiane) :

| C | KV BF16 (avant) | **KV FP8 (retenu)** | KV FP8 + chunked 8k, KV 0,80 |
|---|---|---|---|
| 1 | 40 / 40 / 3,2 s | 41 / 41 / 3,1 s | 32 / 32 / 4,0 s |
| 4 | 61 / 23 / 6,3 s | **90 / 23 / 5,7 s** | 57 / 15 / 8,5 s |
| 16 | 61 / 7 / 18,8 s | **86 / 9 / 14,2 s** | 67 / 6 / 22,3 s |
| 32 | 60 / 4 / 33,8 s | **88 / 5 / 26,0 s** | 64 / 3 / 37,1 s |

Profil court (chat), par utilisateur en tok/s : 52 à 54 jusqu'à C=4 ; 42 à 50 à C=16 ; 43 à C=64 ; 33 à C=128. Aucune erreur jusqu'à 128 dans toutes les configurations.

Constats :
- **Le profil docs est limité par le prefill et le cache KV** : environ 2 à 3 Gio de KV seulement, sur un GPU de 16 Go qui sert aussi l'affichage de Windows. Il plafonne à environ 60 tok/s agrégés en KV BF16 et à **environ 88 tok/s en KV FP8 (+45 %)**.
- Au-delà de 4 documents simultanés, les requêtes font la queue. Sur ce PC, la capacité réaliste est d'environ 4 utilisateurs docs actifs à la fois (latence de 6 à 8 s pour 128 tokens).
- **Prefill par morceaux** :
  - avec `max_num_tokens` 16384 : manque de mémoire dès 4 documents ;
  - en 8192 : il passe à 4, puis manque de mémoire (370 Mio) après un pic de 128 utilisateurs ;
  - stable seulement avec KV 0,80 et `expandable_segments`, mais alors plus lent que le KV FP8 seul.
  - Écarté sur ce GPU.
- **Décodage spéculatif SA** :
  - refusé sur FLASHINFER tant que l'overlap scheduler est actif ;
  - sans overlap, plante (`'Tensor' object has no attribute 'get'`, bug TRT-LLM 1.4.0rc4).
  - Écarté.
- `max_num_tokens` 8192 avec `max_batch` 64 sans prefill par morceaux : 4 tok/s (débordement en mémoire partagée). Écarté.
- La part de mémoire du cache KV à 0,90 provoque des manques de mémoire selon ce que Windows occupe en VRAM. **0,85 par défaut.**

Configuration retenue (défauts de `_wsl_serve_iadaf_nvfp4.sh`) : KV FP8, part de mémoire KV 0,85, `max_num_tokens` 16384, `max_batch` 256 (`TRTLLM_MAX_BATCH`), pas de prefill par morceaux ni de décodage spéculatif, `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`.

Leviers restants pour le profil docs :
- **réduire le prompt** (D5) : le coût est proportionnel à la longueur, et 6k tokens par document, c'est beaucoup ;
- **stabiliser le préfixe commun** (D2) ;
- en production, un **GPU avec plus de VRAM** : la capacité KV est le vrai plafond.

### Qualité : effet du KV FP8 et bruit de mesure

Les évals tournaient avec `temperature=0.1` sans graine. D'un passage à l'autre, environ 10 questions gold sur 108 changent de statut sur le même moteur. `IADAF_EVAL_TEMPERATURE=0` (ajouté dans `openai_compat.py`) rend les comparaisons A/B possibles. Même à 0, le batching laisse un bruit de ±2 à 3 cas.

| Éval (température 0) | KV BF16 | KV FP8 |
|---|---|---|
| quality sans RAG | 86,1 % (93/108) | 89,8 % (97/108) |
| **quality avec RAG** (comme en prod) | **96,3 % (104/108)** | 93,5 % (101/108) |
| multilang (avec RAG) | 96,7 % (89/92) | 95,7 % (88/92) |
| docs | 91,4 % (32/35) | 97,1 % (34/35) |
| **Total** | 318 | 320 |

- Le KV FP8 est **neutre en qualité**, à l'intérieur du bruit.
- **Avec le RAG, la quality est autour de 94 à 96 %**, et non 86 à 90 %. Les questions qui restent fausses avec RAG (q016, q066 dans les deux cas, plus 2 à 5 cas instables) sont la vraie cible des leviers A, B et C.

### Vérification des noyaux NVFP4 (C0)

`eval/check_nvfp4_logits.py` : les tokens générés par le moteur sont recalculés par le modèle BF16 fusionné, sur 24 prompts (12 FR, 12 EN/ES/AR) et 64 tokens chacun.

| Moteur | Accord top-1 | Accord quand BF16 p > 0,5 | Token dans le top-5 BF16 |
|---|---|---|---|
| TRT NVFP4 | 73,0 % | 83,6 % | 94,3 % |
| GGUF Q4_K_M (llama.cpp) | 88,1 % | 95,0 % | 99,1 % |
| GGUF Q5_K_M (llama.cpp) | 92,8 % | 97,5 % | 99,7 % |

Corrélation des logprobs : NVFP4 0,60, Q4 0,76, Q5 0,93.

**Verdict.**
- Le noyau n'est pas cassé façon #14154 : les réponses sont cohérentes et la corrélation n'est pas proche de 0,1.
- En revanche, **le NVFP4 actuel s'écarte nettement plus du BF16 que le GGUF Q4** :
  - 6 % des tokens choisis ne sont même pas dans le top-5 du BF16 (moins de 1 % en Q4) ;
  - le premier token diverge sur 14 prompts sur 24.
- C'est cohérent avec l'écart de quality sans RAG (NVFP4 86 à 91 % contre Q5 98 %). **La perte vient de la quantification, pas du fine-tuning.**
- Cause probable : NVFP4 W4A4 sur **toutes** les couches, attention comprise, calibré sur 128 questions courtes. RedHat exclut l'attention pour ce modèle.
  - Laisser l'attention en BF16 coûte environ 3 Go de VRAM : impossible sur 16 Go avec du cache KV.
  - L'attention en FP8, ou AWQ-clip, sont les variantes à tester.

**Prochaine étape qualité, la plus rentable.** Réexport C1 + C2 + C3 :
1. calibration sur des prompts RAG réels ;
2. variantes `NVFP4_AWQ_CLIP_CFG`, puis attention en FP8 / reste en NVFP4 via `auto_quantize` ;
3. pour chaque variante : relancer `check_nvfp4_logits.py` (cible : accord top-5 ≥ 99 % comme le Q4), puis quality avec RAG à température 0.

Environ 1 h 30 par variante (export avec déchargement CPU, puis vérification).

### Réexport NVFP4 AWQ-clip + calibration RAG (2026-12-09)

Ce qui a changé par rapport au premier export :
- variante `NVFP4_AWQ_CLIP_CFG` ;
- 128 conversations de calibration au format prod, construites par `serving/build_calib_rag.py` :
  - questions des données d'entraînement, gold exclu ;
  - 3 sur 4 avec un vrai contexte RAG ;
  - réponse incluse ;
- `CALIB_MAX_LEN=3072`.

Le modèle est dans `artifacts/iadaf_ministral3_14b_v5b_nvfp4_awq`. L'export prend 35 min avec déchargement CPU, et le format reste du NVFP4 standard.

| Éval (température 0, KV FP8) | NVFP4 initial | **NVFP4 AWQ + calib RAG** |
|---|---|---|
| quality sans RAG | 89,8 % | **94,4 % (102/108)** |
| quality avec RAG | 93,5 % | 94,4 % (102/108) |
| multilang | 95,7 % | **97,8 % (90/92)** |
| docs | 97,1 % | 91,4 % (32/35) |
| **Total** | 320 | **326** |

**Retenu comme nouveau modèle TRT.** La fidélité token par token au BF16, elle, ne bouge pas (top-5 : 94,7 %, contre 94,3 % avant).

### Cause racine trouvée : base HF avec un RoPE cassé (2026-12-09)

**La base sur laquelle v5B a été entraîné avait un RoPE faux sous transformers.**

- `artifacts/base_models/export_ministral_text.py` convertissait `consolidated.safetensors` (format Mistral) en HF en renommant `wq` en `q_proj` et `wk` en `k_proj`, **sans la permutation q/k**.
  - Les poids Mistral sont rangés pour le RoPE « interleaved ».
  - Le `Ministral3` de transformers applique `rotate_half` (NeoX) et attend des lignes permutées, comme le fait la conversion HF officielle de Mistral.
- Mesure décisive, NLL du modèle de base sur 2 223 tokens de texte officiel (`eval/rope_ppl_hf.py`) :

| Base BF16 (avant fine-tuning) | NLL |
|---|---|
| `-text` (utilisée pour entraîner v5B, stages 2/3/3b) | **4,94** |
| `-text-hf` (q/k permutés, `serving/fix_ministral_rope_layout.py`) | **1,68** |

**Conséquences :**
- Tout l'entraînement QLoRA v5B (et v5A, même script) s'est fait sur un modèle de base dont l'attention positionnelle était brouillée. Le LoRA a compensé en partie, ce qui explique que le modèle répond de façon cohérente. Mais les connaissances de base sont très dégradées, ce qui correspond aux hallucinations du type « ANEF = Aide à la Nouvelle Économie Française » ou « IADAF = Identification des Actes… ».
- Cela explique aussi les observations précédentes :
  - **Serving TRT** : FLASHINFER avec `is_neox=False` applique le RoPE « interleaved », correct pour ces poids bruts. Il donne la meilleure NLL (1,826 sur le v5B fusionné) et les meilleures évals. Le backend TRTLLM et FLASHINFER en `is_neox=True` reproduisent le RoPE faux de l'entraînement (NLL 1,945).
  - **GGUF et BF16 HF** reproduisent le RoPE faux, d'où leur grande proximité mutuelle et leur écart avec TRT.
  - La configuration de serving TRT actuelle reste la meilleure pour **ce** modèle : ne rien changer tant que v5B est servi.
- Le tokenizer est hors de cause : `fix_mistral_regex=True` ne change aucun token sur les échantillons testés.

**Correctifs faits :**
- `export_ministral_text.py` permute désormais q/k : une reconstruction de base donne la bonne disposition, pour v5A comme pour v5B.
- `artifacts/base_models/Ministral-3-14B-Instruct-2512-BF16-text-hf` : base 14B corrigée (27 Go, shards de 4 Go).

**Ce que ça change pour atteindre 100 % : réentraîner v5C sur la base corrigée.** C'est désormais le levier n°1, devant tous les autres.
1. Les configs `model_v5b*.yaml` doivent pointer vers `...-BF16-text-hf`.
2. Un seul run SFT, sans gold (B3), avec perte sur la réponse seule (B1), `max_seq` 4096 (B2) et des paraphrases de faits rares (B5).
3. Fusion avec `merge_lora_streaming.py`, puis réexport NVFP4 AWQ-clip avec calibration RAG.
4. **Au serving, la disposition change.** Les poids corrigés sont en NeoX : il faut alors le backend TRTLLM, ou FLASHINFER avec `is_neox=True`. Le vérifier avec `eval/rope_ppl_llmapi.py` : la bonne variante donne la NLL la plus basse.
5. Le GGUF fait à partir de la base corrigée sera cohérent sans rien changer.

Reconstruire aussi la base 8B (v5A) avec le script corrigé avant tout entraînement v5A.

### v5C préparé (2026-12-09)

Tout est prêt pour le réentraînement, à lancer sur la machine de train : ce PC n'a ni `bitsandbytes` ni `trl`.
- `configs/model_v5c.yaml` : base `-text-hf`, `assistant_only_loss`, un seul run.
- `datasets/build_instruct_v5c.py` : mix v5 + fixes des stages 2/3/3b (77 paires × 12 formulations), dédupliqué, sans gold.
- `training/train_qlora.py` : `training.assistant_only_loss` (labels -100 sur le prompt par offsets ; testé avec le tokenizer Ministral 3 : apprentissage de la réponse et de `</s>` seulement, 36 % des tokens ; un pas d'entraînement OK).
- `training/run_train_v5c.ps1` : build → audit gold → train → fusion exacte en streaming → GGUF.
- Procédure complète, avec l'export NVFP4 et la vérification du RoPE au serving : `datasets/TRAIN-PACK-V4-V5.md`, section v5C.

Durée estimée sur une RTX 5080 Laptop : environ 33k exemples × 2 epochs / 16 ≈ 4 100 pas, soit **12 à 17 h**. À vérifier sur le smoke run.
