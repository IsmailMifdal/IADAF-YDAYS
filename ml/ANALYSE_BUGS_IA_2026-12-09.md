# Analyse des bugs de la partie IA (2026-12-09)

## Contexte

- **Point de départ** : le test de bout en bout en local (13 documents réels, 14 questions de chat, montée en charge jusqu'à 16 utilisateurs).
- **Méthode** : chaque problème a été reproduit sur la stack, puis isolé en interrogeant TRT-LLM directement avec le modèle `v5b_nvfp4_awq`.
- **Tests existants** : la suite de l'ai-service passe (85 réussis, 6 ignorés), correctif PDF compris.

Tout ce qui suit se corrige côté service (prompt, code, base de connaissances), sans réentraîner le modèle.

## État : les 9 correctifs sont appliqués (même jour)

Tests de l'ai-service : 139 réussis, 6 ignorés (85 avant ; 54 tests ajoutés, dont `tests/test_language_and_guards.py`).

| # | Correctif appliqué | Fichiers |
|---|---|---|
| 1 | Langue :<br>• une ligne « réponds uniquement en <langue> » **en tête** du message système ;<br>• la règle forte après le contexte ;<br>• l'état du dossier dans le message système, plus dans le message utilisateur.<br>Mesure : en arabe, 9/9 contre 6/9 ; en anglais, 3/3. | `rag_service.py`, `chat_service.py`, `routes/skills.py` |
| 2 | Checklist, refus, aide à la pré-vérification et préremplissage en FR, EN, ES et AR. Nouveau : « quels documents me manquent » est servi par la checklist, mais seulement quand un parcours est connu. | `skills/messages.py` (nouveau), `skills/service.py`, `skills/prefill.py`, `skills/router.py` |
| 3 | Conservation : 180 jours, effacement, chiffrement, conversations 30 jours, en 4 langues. La FAQ « produit » est servie même avec un dossier. | `quality_v3_patches.json`, `faq_overlay.py`, `chat_service.py` |
| 4 | Entrées ajoutées :<br>• attestation de prolongation d'instruction, prudente sur le travail, car non garanti d'après le Conseil d'État et le ministère de l'Intérieur ;<br>• VLS-TS validé ;<br>• avis d'échéance (FR et EN).<br>Glossaire ANEF et VLS-TS corrigé. | `quality_v3_patches.json`, `rag_service.py` |
| 5 | Une première ligne qui ne fait que répéter une consigne est retirée, en streaming comme en réponse complète. Le texte n'est retenu que tant qu'il peut encore être une consigne, donc le premier mot affiché n'est pas retardé. | `services/output_guard.py` (nouveau), `llm_service.py` |
| 6 | Garde anti-boucle : une séquence de 12 mots vue 4 fois arrête le flux.<br>`OPENAI_MAX_TOKENS` passe de 1000 à 600.<br>La traduction reçoit son propre budget, `min(4096, 200 + longueur/2)`, sans garde-fou. Avant, elle était coupée au plafond du chat. | `output_guard.py`, `llm_service.py`, `translation_service.py`, `config.py`, `docker-compose.yml`, `.env.example` |
| 7 | En interface FR, l'arabe (écriture) et l'espagnol (mots, ñ ¿ ¡) sont détectés. | `chat_service.py` |
| 8 | Refus finance : actions, bourse, ETF, stocks, acciones, invertir, أسهم. Les questions administratives qui contiennent ces mots restent dans le périmètre. | `skills/router.py`, `skills/service.py` |
| 9 | `pypdf[crypto]` en dev ; tests sur les PDF chiffrés, la langue, les gardes et la finance. Les métriques du script e2e sont corrigées. | `requirements-dev.txt`, `tests/`, `ml/eval/run_local_e2e.py` |

### Test de bout en bout avant et après (mêmes 13 documents, mêmes 14 questions)

| Mesure | Avant (`e2e_20261209_144136`) | Après (`e2e_20261209_153354`) |
|---|---|---|
| Documents pré-vérifiés | 13/13 | 13/13 |
| Chat réussi | 14/14 | 14/14 |
| Bonne langue de réponse | 12/14 (le score arabe était surestimé) ; en réalité EN 0/2, AR 0/1 | **14/14** |
| Faits faux (conservation, VLS-TS, avis d'échéance, ANEF) | 4 | 0 |
| Refus d'une question sur les actions | par le LLM, long | déterministe, 20 ms |
| « Quels documents me manquent ? » | LLM, 2,1 s | checklist déterministe, 17 ms |
| Premier mot affiché, médiane | 0,97 s | **0,20 s** |
| Réponse complète, médiane | 5,1 s | **2,1 s** |
| Débit par utilisateur | 227 c/s | 228 c/s (inchangé) |
| 16 utilisateurs simultanés | 0 erreur, premier mot en 1,28 s | 0 erreur, premier mot en 1,39 s |

Un passage intermédiaire a donné environ 20 c/s : le PC était passé en veille pendant le test. Ce passage n'est pas comparable.

Le garde anti-boucle s'est déclenché une fois sur l'ensemble du test, sans erreur côté utilisateur.

### Ce qui reste

- **Attestation d'hébergement : corrigé.** Deux entrées ont été ajoutées à la base de connaissances (FR et EN) : attestation acceptée avec la pièce d'identité et le justificatif de domicile de l'hébergeant.
  - Sur 10 formulations (FR, EN et ES, avec et sans dossier), 8 répondent « Oui, avec les pièces de l'hébergeant ».
  - Les 2 autres portent sur « … suffit-elle ? » et répondent « Non, elle ne suffit pas seule », ce qui est juste aussi.
- **« What documents am I missing? » sans parcours** : la réponse arrive encore en français (refus mémorisé, « Je ne peux pas répondre sans le contexte officiel »). À traiter dans les données de v5C.
- **Attestation de prolongation** : le modèle tranche encore parfois (« ne vous autorise pas à travailler ») au lieu de reprendre la formulation prudente de la base de connaissances.

## Déjà corrigé

| Bug | Correctif |
|---|---|
| Un PDF chiffré AES (mot de passe propriétaire seul, fréquent pour les attestations et relevés) provoquait une **erreur 500** à la pré-vérification | `pypdf[crypto]` ; `decrypt("")` ; `DependencyError` intercepté (`analyzer.py`, `requirements.txt`) |

## À corriger tout de suite

### 1. Langue de réponse non respectée en EN et en AR (gravité haute)

**Symptôme.**
- Une question en anglais posée dans un dossier reçoit une réponse en français, une fois avec le refus « pas en français ».
- Une question en arabe reçoit « أجب بالفرنسية: » (« réponds en français »), puis une réponse en français.

**Cause.**
- Le bloc « ÉTAT DU DOSSIER », en français, est placé dans le message utilisateur, avant la question. Le modèle suit cette langue.
- La consigne de langue des templates de production est plus faible que celle utilisée en évaluation (`run_multilang.py` : « CRITICAL: reply entirely in English »). C'est pour cela que l'évaluation donnait 97,8 % et la production non.

**Mesure** (8 questions EN, AR et ES, avec état du dossier, température 0) :

| Variante de prompt | Langue correcte |
|---|---|
| A, actuelle | 4/8 |
| B, + consigne de langue forte | 6/8 |
| C, + consigne finale dans la langue | 5/8 |
| **D, état du dossier dans le message système + consigne forte** | **7/8** (8/8 en comptant une réponse espagnole mal détectée) |

**Correctif.** Appliquer la variante D :
- `rag_service.prepare()` reçoit l'état séparément et le place dans le message système ;
- `chat_service._with_state` ne préfixe plus la question ;
- chaque template reçoit une ligne « contexte et état souvent en français, traduis-les ; réponds uniquement en <langue> ».

### 2. Les réponses déterministes sont toujours en français (gravité haute)

**Symptôme.** `run_skill()` ne reçoit pas la langue. Un utilisateur EN, ES ou AR reçoit donc en français la checklist (« il manque encore… »), le refus, l'aide à la pré-vérification et le préremplissage, ainsi que la reformulation déterministe de `analyze-document` en FR.

**Correctif.** Passer `lang` à `run_skill`, et écrire les 4 à 5 messages fixes (`REFUSE_*`, `PRECHECK_HINT`, en-têtes de la checklist, disclaimer) en EN, ES et AR.

### 3. Fausse information sur IADAF : conservation des pièces (gravité haute)

**Symptôme.** Selon la formulation, le modèle répond :
- « IADAF ne conserve pas vos documents » ;
- « 3 ans » ;
- « le temps du traitement ».

La réalité, d'après le registre RGPD (T6) : **180 jours après le dépôt** (`DOCUMENT_RETENTION_DAYS`), effacement immédiat quand on retire la pièce ou supprime le compte, contenu chiffré en AES-256-GCM.

**Causes.**
1. Les patches `kb_q099` et `kb_iadaf_retention` de `quality_v3_patches.json` sont vagues (« durée limitée »), en français seulement, et citent service-public comme source alors que c'est une information sur le produit.
2. `_faq_answer` désactive la FAQ curée dès qu'un état de dossier existe. Or dans l'application web, l'utilisateur est **toujours** dans un pack : les réponses curées ne s'appliquent donc jamais en production.

**Correctif.**
- Réécrire ces 2 patches (180 jours, suppression, chiffrement) et ajouter les variantes EN, ES et AR.
- Garder la FAQ produit active même avec un état de dossier, pour les entrées marquées `product`.

### 4. Attestation de prolongation d'instruction (gravité haute)

**Symptôme.** « Puis-je travailler avec une attestation de prolongation d'instruction ? » reçoit mot pour mot la réponse sur le **titre étudiant** (964 h par an). C'est faux pour ce document.

**Cause.**
- La base de connaissances n'a aucune entrée sur ce document.
- Le RAG ramène `kb_q003` (« travailler avec un titre étudiant »), que le modèle a mémorisé à l'entraînement.

**Correctif.**
- Ajouter une entrée « attestation de prolongation d'instruction » (droits du titre précédent maintenus, dont le travail si ce titre l'autorisait), **après vérification sur service-public**.
- Ajouter aussi une entrée « VLS-TS validé, et ensuite ? ». La réponse actuelle invente un récépissé, et dans un cas « ANEF = Agence Nationale de l'Emploi et de la Formation ».
- Ajouter « anef » au glossaire quand la question parle de VLS-TS ou de titre de séjour.

### 5. La consigne interne fuit en arabe (gravité moyenne)

**Symptôme.** La réponse commence par une consigne : « أجب بالفرنسية: » ou « أجب بالعربية فقط ». Une fois, la réponse ne contenait **que** cette consigne.

**Correctif.**
- La variante D réduit le problème.
- En plus, supprimer côté service une première ligne qui n'est qu'une consigne (`^(أجب|Answer in|Réponds|Responde)…:$`).
- Si la réponse est vide après ce nettoyage, renvoyer le message d'erreur standard.

### 6. Boucle de répétition (gravité moyenne)

**Symptôme.** Une réponse sur les relevés bancaires a tourné en boucle pendant 19 s.

**Mesure sur TRT** (même question, 4 graines) :

| Réglage | Résultat |
|---|---|
| base (température 0,1) | réponses saines |
| `frequency_penalty` 0,3 | **provoque** des boucles (51 à 65 % de 4-grammes répétés) |
| `repetition_penalty` 1,1 | coupe les réponses à 40–70 tokens |

**Correctif.**
- Ne pas ajouter de pénalité.
- Passer `OPENAI_MAX_TOKENS` de 1000 à 600.
- Ajouter dans `llm_service.astream` un garde-fou qui arrête le flux quand un même n-gramme se répète plus de N fois.

### 7. Détection de langue trop étroite (gravité moyenne)

**Symptôme.** Avec l'interface en FR, seul l'anglais tapé est détecté. Une question tapée en arabe ou en espagnol reçoit une réponse en français.

**Correctif.** Dans `_detect_language`, reconnaître l'écriture arabe et ajouter une liste de mots espagnols, sur le modèle de la liste anglaise.

### 8. Refus finance incomplet (gravité basse)

**Symptôme.** Ces messages ne sont pas routés vers le refus et partent au LLM, qui refuse de façon irrégulière et verbeuse :
- « acheter des actions » ;
- « buy stocks » ;
- « invest in ETFs » ;
- « comprar acciones ».

**Correctif.** Étendre `_REFUSE_FINANCE` (actions, stocks, ETF, acciones, invertir), puis tester que « impôts » et « déclaration de revenus » restent dans le périmètre.

### 9. Couverture des tests (gravité basse)

**Problèmes.**
- `requirements-dev.txt` a `pypdf` sans `[crypto]`.
- Aucun test ne couvre un PDF chiffré.
- Aucun test ne vérifie la langue des skills ni la place du bloc d'état dans le prompt.

**Correctif.** Ajouter ces tests avec les correctifs 1, 2, 3 et 8.

## Hors partie IA, mais bloquant pour une installation neuve

**Flyway.**
- Sur une base neuve, document-service, demarches-service et analytics-service redémarrent en boucle.
- Cause : leur migration V1 contient `CREATE SCHEMA IF NOT EXISTS`, alors que `provision.sql` retire le droit CREATE sur la base (`REVOKE CREATE ON DATABASE … FROM PUBLIC`).
- Retirer cette ligne change la somme de contrôle de V1 : les bases déjà migrées demanderont un `flyway repair`. C'est à décider avec l'équipe backend.

## Pas un bug

- **VLS-TS, « date de fin non lue »** : le PDF de validation OFII ne contient aucune date de fin de validité. Le statut « à vérifier » est donc juste.
- **Avis d'échéance « de plus de 3 mois »** : erreur correcte.
- **Scans et photos « non lus »** : attendu sans OCR local.
- **Script de test `run_local_e2e.py`** : la détection de langue voyait de l'arabe dès qu'un caractère arabe apparaissait, ce qui a gonflé le score AR, et sa détection de refus avait des faux positifs. C'est un défaut de l'outil de mesure, pas du produit ; il est à corriger avec le reste.
