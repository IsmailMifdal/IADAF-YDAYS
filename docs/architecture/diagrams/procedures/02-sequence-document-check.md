# Diagramme de séquence — dossier — ajouter un document, le contrôler, contester

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC20, UC30)
> **ADR liés** : ADR-0001 (étapes 5 à 7 : contrôle dans `ai-service`), ADR-0002 (question 6)
> **Réalise** : UC20, UC30 · **Voir aussi** : `05-state-document.md`, `04-class.md`,
> `../architecture/03d-component-containers-current.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`), sur le site. Trois séquences : ajouter un document, le
contrôler, contester un résultat. Chaque appel du front vers la passerelle porte un jeton interne
de 60 secondes, signé pour l'usager ; la passerelle et chaque service le vérifient.
Hors champ : le conseil de complétude donné ensuite par l'assistant, le téléchargement et la
suppression d'un document.

## Diagramme 1 — ajouter un document

```mermaid
sequenceDiagram
  title sd — UC20 Ajouter un document (état actuel)
  actor Us as Usager
  participant F as front (route /api/documents)
  participant FDB as PostgreSQL (schémas users, ratelimit)
  participant G as api-gateway
  participant D as document-service
  participant DDB as PostgreSQL (schéma documents)
  participant P as demarches-service

  Us->>F: fichier, pack, type de document
  alt pas de session
    F-->>Us: 401, se connecter
  else session ouverte
    F->>FDB: compter l'essai (60 par heure et par compte)
    FDB-->>F: compteur
    alt trop d'essais
      F-->>Us: 429, réessayer plus tard
    else fichier vide, plus de 10 Mo, ou type hors du pack
      F-->>Us: 400 ou 413, corriger
    else fichier accepté
      F->>FDB: l'usager a-t-il ce pack ?
      FDB-->>F: oui ou non
      alt pack non acheté
        F-->>Us: 403
      else pack acheté
        F->>G: POST /api/documents (jeton interne)
        G->>D: POST /documents
        D->>D: reconnaître le format réel (PDF, JPEG, PNG)
        alt autre format
          D-->>G: 415
          G-->>F: 415
          F-->>Us: formats acceptés
        else format reconnu
          D->>D: empreinte SHA-256, chiffrement AES-256-GCM
          D->>DDB: remplacer l'ancien document du même type, enregistrer le nouveau
          DDB-->>D: fait
          D-->>G: 201, fiche du document
          G-->>F: 201
          opt document attendu, et pack qui a son dossier
            F->>G: PUT /api/demarches/packs/{pack}/etapes (étape faite)
            G->>P: PUT /demarches/packs/{pack}/etapes
            alt dossier déjà créé
              P-->>G: dossier à jour (En attente devient En cours)
              G-->>F: 200
            else pas encore de dossier
              P-->>G: 404
              G-->>F: 404, noté au journal
            end
          end
          F-->>Us: document ajouté
        end
      end
    end
  end
```

## Diagramme 2 — contrôler les documents

```mermaid
sequenceDiagram
  title sd — UC20 Contrôler les documents du dossier (état actuel)
  actor Us as Usager
  participant F as front (route /api/documents/{id}/analyze)
  participant G as api-gateway
  participant A as ai-service
  participant D as document-service
  participant O as fournisseur d'OCR (facultatif)
  participant S as analytics-service

  Us->>F: contrôler mon dossier
  loop chaque document, un par un
    F->>F: session, limite de 60 par heure
    break limite atteinte
      F-->>Us: 429, pas de résultat, document suivant
    end
    F->>G: POST /api/ai/documents/{id}/analyze (jeton interne)
    G->>A: POST /ai/documents/{id}/analyze
    break contrôle désactivé
      A-->>G: 503
      G-->>F: 503
      F-->>Us: contrôle fermé, fin de la boucle
    end
    A->>G: GET /api/documents/{id}/content (jeton de l'usager)
    G->>D: GET /documents/{id}/content
    D->>D: vérifier le propriétaire, déchiffrer, comparer l'empreinte
    D-->>G: fichier, ou 404
    G-->>A: fichier, ou 404
    break document introuvable ou illisible par le service
      A-->>G: 404 ou 502
      G-->>F: 404 ou 502
      F-->>Us: pas de résultat, document suivant
    end
    A->>A: qualité de l'image, ou texte du PDF
    opt pas de texte et OCR configuré
      A->>O: image ou PDF
      O-->>A: texte
    end
    A->>A: règles (identité, adresse, banque), statut le plus grave
    A-->>G: résultat (ok, à vérifier, erreur, inconnu)
    G-->>F: résultat
    F-->>Us: résultat et quoi corriger
    A-)G: POST /api/analytics/document-checks (catégorie, contrôles)
    G-)S: POST /analytics/document-checks
    S->>S: ajouter un au compteur du jour
  end
```

## Diagramme 3 — contester un résultat

```mermaid
sequenceDiagram
  title sd — UC30 Contester un contrôle (état actuel)
  actor Us as Usager
  participant F as front (route /api/precheck/disputes)
  participant G as api-gateway
  participant S as analytics-service
  participant DB as PostgreSQL (schéma analytics)

  Us->>F: « ce résultat est faux » (catégorie, contrôle, résultat affiché)
  F->>F: session, limite de 30 par heure, valeurs connues
  alt refusé
    F-->>Us: 401, 429 ou 400
  else accepté
    F->>G: POST /api/analytics/document-checks/disputes (jeton interne)
    G->>S: POST /analytics/document-checks/disputes
    S->>DB: ajouter un au compteur des contestations du jour
    alt compté
      DB-->>S: fait
      S-->>G: 204
      G-->>F: 204
      F-->>Us: merci, c'est noté
    else erreur ou pas de réponse
      G-->>F: erreur
      F-->>Us: 502, pas enregistré
    end
  end
```

## Notes

- Le droit au pack est vérifié par le front seul ; `document-service` lui fait confiance.
  Cible : `document-service` le demande à `user-service` à chaque ajout (ADR-0002, question 6).
- L'étape du dossier est cochée au mieux : si `demarches-service` échoue, le document est gardé et
  l'ajout réussit quand même. Le pack « tous » n'a pas de dossier à lui, et un document en plus de
  la liste ne coche rien.
- **Défaut du code** : le dossier n'est créé qu'à l'ouverture de « Mes dossiers ». Un document
  ajouté avant ne coche aucune étape, et le dossier créé ensuite reste « En attente » avec cette
  étape vide, tant que ce document n'est pas ajouté de nouveau.
- Un résultat « inconnu » ne se conteste pas : il ne dit rien du document.
- Le contrôle est désactivé par défaut (`DOCUMENT_ANALYSIS_ENABLED=false`) : le registre des
  traitements le garde fermé en production tant que l'analyse d'impact (AIPD) n'est pas menée.
- Le résultat du contrôle n'est pas gardé : il vit dans la page ouverte. `ai-service` compte
  seulement des issues anonymes (ni compte, ni document, ni valeur lue).
- Un document dont le contenu n'a pas été lu est « inconnu », jamais « conforme ».
- `ai-service` lit le fichier avec le jeton de l'usager : le propriétaire est vérifié par
  `document-service`, et le fichier ne repasse pas par le front.
- Sans OCR configuré, seules la qualité des images et le texte des PDF sont contrôlés.
- Les documents sont effacés après 180 jours, et au plus tard avec le compte.
