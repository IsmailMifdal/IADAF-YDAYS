# Diagramme de séquence — assistant — poser une question

> **Feature** : étude UML, soutenance du 2027-01-14 (tâche Linear à créer)
> **Spécifications** : `01-use-case.md` (UC8, UC21)
> **ADR liés** : ADR-0001 (étapes 5 à 7), ADR-0002 (jeton anonyme)
> **Réalise** : UC8, UC21 · **Voir aussi** : `04-class.md`,
> `../authentication/02-sequence-anonymous-token.md` (cible d'UC8),
> `../architecture/03b-component-ai-service.md`

## Contexte

**État actuel** (`DEV`, `c0c70d8`), avec ou sans compte. La réponse arrive mot après mot, par
événements envoyés par le serveur (SSE, Server-Sent Events). Hors champ : la réponse en un bloc
(`/api/ai/chat`), la traduction et le conseil de complétude, qui suivent le même
chemin jusqu'à `ai-service`, puis appellent le LLM sans fiches et sans garder de conversation.

## Diagramme

```mermaid
sequenceDiagram
  title sd — UC8, UC21 Poser une question à l'assistant (état actuel)
  actor V as Visiteur ou usager
  participant F as front (relais /api/ai)
  participant G as api-gateway
  participant A as ai-service
  participant DB as PostgreSQL (schéma ai)
  participant K as ChromaDB (fiches officielles)
  participant L as fournisseur de LLM

  V->>F: question, langue, numéro de conversation s'il existe
  F->>F: compter l'essai (compte : 200 par heure, sans compte : 30 par heure et par IP, 1000 par jour en tout)
  alt trop d'essais
    F-->>V: 429, réessayer plus tard
  else sous la limite
    F->>G: POST /api/ai/chat/stream (jeton interne, avec le compte ou sans)
    G->>G: vérifier le jeton (HS256)
    G->>A: POST /ai/chat/stream
    A->>A: vérifier le jeton
    A->>DB: reprendre la conversation si elle est à la même personne, sinon en créer une
    A->>DB: enregistrer la question
    DB-->>A: fait
    A-->>V: événement meta (numéro de conversation), relayé par la passerelle et le front
    A->>K: chercher les fiches proches de la question
    K-->>A: extraits et sources
    A->>L: consigne, extraits, question
    loop chaque morceau de texte
      L-->>A: morceau
      A-->>V: événement token
    end
    alt réponse complète
      A->>DB: enregistrer la réponse
      DB-->>A: fait
      A-->>V: événement done (sources)
    else erreur pendant la réponse
      A-->>V: événement error, réessayer ou lire service-public.fr
    end
  end
```

## Notes

- Une réponse interrompue n'est pas enregistrée ; la question l'est.
- Si la personne quitte la page, le front coupe l'appel et la génération s'arrête.
- Connaître le numéro d'une conversation ne suffit pas pour la lire : elle doit être à la même
  personne. Deux visiteurs sans compte ne sont pas distingués entre eux.
- Une conversation sans activité est effacée par une purge quotidienne ; celles d'un compte le sont
  aussi avec lui.
- Cible pour le visiteur : un jeton anonyme signé par `user-service`, et la limite comptée par
  `ai-service` (ADR-0002).
