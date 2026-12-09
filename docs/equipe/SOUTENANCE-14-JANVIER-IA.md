# Soutenance du 14 janvier : contribution du pôle IA

Rédigé par Matéo (IA). Les parties **Mobile** sont à compléter par Ugo et Kevin.
État au 9 décembre 2026.

## 1. Ce qui marchait quand on a repris l'IA (28 octobre)

- Un **ai-service** (FastAPI) branché au site : chat en streaming, historique des conversations en base, accès protégé par JWT, limitation de débit.
- Un **RAG** simple : recherche par similarité (ChromaDB) dans une petite base de fiches Service-Public, de FAQ et de démarches.
- Une **analyse de documents** par du code : OCR, lecture de la bande MRZ, contrôle de qualité de l'image.
- Le modèle : un **Mistral générique** servi par Ollama, sans adaptation au domaine.

## 2. Ce qui ne marchait pas

- **Aucune mesure de qualité** : pas de questions tests, donc impossible de dire si l'IA répondait juste.
- Modèle **non spécialisé** : faits administratifs imprécis (CAF, CPAM, titres de séjour, ANTS), inventions possibles.
- RAG **purement sémantique** sur une base réduite : il ratait les questions où un mot exact compte (numéros, sigles, noms de formulaires).
- **Langue de réponse** non maîtrisée (réponses en français à une question en anglais ou en arabe).
- Aucune mesure de **débit** ni de **nombre d'utilisateurs simultanés**.

## 3. Ce qu'on a fait depuis le 28 octobre

- **Bancs d'évaluation** : 108 questions de référence (FR), 92 questions multilingues (23 par langue : FR, EN, ES, AR), 35 cas de documents, 20 scénarios réels, tests de débit et de montée en charge.
- **Données** : collecte de sources officielles (DILA / Service-Public, etc.) et construction des jeux d'entraînement (environ 32 000 exemples en v4).
- **Entraînement QLoRA** de cinq versions successives (v1 à v5B), d'abord sur Qwen3-8B puis sur Ministral 3 (8B et 14B).
- **RAG hybride** : recherche par mots-clés (BM25) et par sens, fusionnées ; index d'environ 41 000 passages ; 100 % des bonnes sources dans les 3 premiers résultats sur notre banc.
- **Documents** : le code contrôle (IBAN, MRZ, dates, flou) ; le modèle explique le résultat et dit « prêt / pas prêt à déposer ».
- **Serving local** sur une RTX 5080 16 Go : llama.cpp (GGUF) et TensorRT-LLM (4 bits NVFP4) pour le multi-utilisateur.
- **ai-service** : routage vers des « skills » déterministes (état du dossier, finance, ANTS), détection de la langue, sonde de disponibilité, refus partagés.
- **Audit de notre propre mesure** (8 décembre) : une partie des questions tests avait servi à l'entraînement. Les scores récents sont donc trop optimistes. On a ajouté un garde-fou qui exclut automatiquement ces questions de l'entraînement.

## 4. Ce qui sera prêt le 14 janvier

- Le modèle final **réentraîné sans les questions tests**, servi en local et branché à l'ai-service.
- Un **score mesuré honnêtement** : questions jamais vues à l'entraînement, passées par le vrai chemin de production (ai-service + RAG).
- Une **démo** dans le chat du site : questions sur les démarches en 4 langues, et vérification d'un document avec verdict « prêt / pas prêt ».
- Les chiffres de **débit** (tokens/s par utilisateur) et de **capacité** (utilisateurs simultanés) sur notre machine.

## 5. Choix faits

| Sujet | Envisagé | Gardé | Écarté, et pourquoi |
|---|---|---|---|
| Modèle | Mistral générique (Ollama), Qwen3-8B, Ministral 3 8B, Ministral 3 14B | **Ministral 3 14B** | Mistral générique : non spécialisé. Qwen3-8B : 88 % sur nos questions en v4, sous le seuil de 90 %. Ministral 8B : plus rapide, mais 77 % en multilingue et 10/23 en arabe. |
| Adaptation | RAG seul, fine-tuning complet, QLoRA | **QLoRA + RAG** | RAG seul : le modèle de base inventait encore. Fine-tuning complet : impossible avec 16 Go de VRAM. |
| Recherche (RAG) | Recherche par sens seule, hybride mots-clés + sens | **Hybride** | La recherche par sens seule ratait sigles, numéros et noms de formulaires. |
| Hébergement | API cloud (OpenAI), serveur local | **Local** | Le cloud envoie des données personnelles d'usagers (titres de séjour, CAF) chez un tiers : problème RGPD et de souveraineté. |
| Moteur d'inférence | Ollama, llama.cpp, vLLM, TensorRT-LLM | **llama.cpp** (qualité) et **TensorRT-LLM** (multi-utilisateur) | Ollama : trop peu de réglages. vLLM : n'apportait rien de plus sur notre carte. |
| Compression | 4 bits GGUF, 5 bits GGUF, NVFP4, FP8 | **NVFP4** pour le débit, **5 bits** pour la qualité | FP8 : le 14B ne tient pas en 16 Go avec sa mémoire de contexte. |
| Contrôle des documents | Laisser le modèle valider, contrôler par du code | **Code** | Un modèle peut se tromper sur un IBAN ou une date ; le code est exact et vérifiable. |
| Accélération | Décodage spéculatif avec un petit modèle « brouillon » | Non retenu | Vocabulaires incompatibles : le débit tombait de 160 à 14 tokens/s. |

## 6. Objectif chiffré

- **Au moins 90 % de bonnes réponses** sur **100 questions tests jamais vues à l'entraînement**, posées à travers l'ai-service (RAG actif).
- **Au moins 90 %** sur les **92 questions multilingues** (23 par langue).
- **Au moins 85 %** sur les **35 cas de documents**.
- Débit : **au moins 50 tokens/s par utilisateur**.

Pour situer : les scores actuels (98 % FR, 100 % multilingue) sont surestimés, car mesurés en partie sur des questions vues à l'entraînement. Les 90 % visés sont donc un objectif réaliste sur une mesure propre.

## Annexe : modèle d'IA choisi

**Ministral 3 14B Instruct** (Mistral AI, décembre 2025), affiné par QLoRA sur nos données administratives, compressé en 4 bits (NVFP4) ou en 5 bits (GGUF).

Pourquoi ce modèle :
- **Meilleurs résultats de nos essais** : 98 % sur les questions FR, 92/92 en multilingue dont 23/23 en arabe (mesures du 7 décembre, à confirmer sur questions inédites).
- **Tient sur une seule carte de 16 Go** une fois compressé, donc hébergement local possible.
- **Licence Apache 2.0** : usage commercial libre.
- **Éditeur français** : bon niveau en français administratif, cohérent avec la souveraineté des données.
- **Débit suffisant** : environ 50 tokens/s par utilisateur, et jusqu'à 16 utilisateurs simultanés à environ 34 tokens/s avec un document long en contexte.

Solution de repli si on a besoin de plus de vitesse : **Ministral 3 8B** (environ 150 tokens/s), au prix de la qualité en multilingue.

---

## Partie Mobile (Ugo, Kevin)

_À compléter : ce qui marchait, ce qui ne marchait pas, ce qui a été fait depuis le 28 octobre, ce qui sera prêt le 14 janvier, choix faits._
