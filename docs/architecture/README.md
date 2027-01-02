# Architecture dossier

The single entry point to IADAF's conception documents: how the backend is structured, which
decisions shape it, and how to read the folder. Since ADR-0001 was accepted, code conforms to
this dossier and a change that makes them diverge updates both.

## Scope

The backend as deployed by `docker-compose.yml`: `api-gateway`, `discovery-service`, the four
Spring Boot services (`user`, `demarches`, `document`, `analytics`) and `ai-service` (FastAPI).
The Next.js front is drawn as a client of the gateway, plus one component diagram because it holds
accounts and purchases today (`03e`). The mobile app is drawn only in the targets: it is not coded.

## Stakeholders and goals

| Stakeholder | What the dossier gives them |
|---|---|
| Ismail (product owner, tech lead) | Decisions to accept, reject or re-weight, with the arguments on the page. |
| Backend team (Corentin, Benoît) | The rules every backend PR is reviewed against, and the order of the refactoring steps. |
| Front team | The backend contracts that change (verdict ownership, error bodies, accounts, purchases and consent: ADR-0002 steps 3 bis, 5 and 6). |
| Mobile team | The authentication API it calls directly (ADR-0002). |
| School jury | A justified architecture, not a tour of the code. |

Goals: make the document completeness verdict testable without mocks, make the fine-tuned model
and the vision reader a configuration plus one adapter, and remove dead infrastructure before
May 2027. ADR-0002 adds one: a single backend authentication for the web front and the mobile app.

## Method

- Docs-as-code: Markdown and Mermaid in git, reviewed in pull requests like code.
- Lightweight hybrid: decisions as MADR (Markdown Architectural Decision Records) in
  `decisions/`, numbered once, never renumbered (`ADR-0001`); diagrams in UML 2.5 notation at a
  stated C4 zoom level (the C4 model's context, container, component and code views); use
  cases per feature in `diagrams/<feature>/`, their business rules written once in `specs/`, and
  `traceability-matrix.md` linking each use case to its spec, diagrams, components and tests.
- Every choice between options is argued with a weighted decision matrix inside the ADR, so a
  reviewer can contest a weight or a score rather than the conclusion (agreed with ADR-0001;
  to be added to CONTRIBUTING).

## Context (C4 level 1)

Two views: what the code does today, then the target of ADR-0002. Diagram labels are in French,
like ADR-0002, the authentication spec and most diagrams: a team rule Ismail approved on
2026-11-29 (PR #196), which PR #265 adds to `CONTRIBUTING.md` § 9.

### Today (`DEV`, `c0c70d8`)

```mermaid
---
title: Contexte système — IADAF, état actuel
---
flowchart LR
  Person["Personne : visiteur ou usager (non francophone)"]
  Front["front (Next.js, :3000)"]
  Backend["Backend IADAF (passerelle, services, ai-service)"]
  Pg[("PostgreSQL")]
  Google["Google (connexion)"]
  Stripe["Stripe (paiement)"]
  Smtp["Serveur SMTP"]
  LLM["Fournisseur de LLM (API compatible OpenAI)"]
  OCR["Fournisseur d'OCR (facultatif)"]
  Person --> Front
  Front -->|"runtime: HTTP /api sur le réseau compose, JWT interne"| Backend
  Front -->|"runtime: SQL, comptes et achats"| Pg
  Front -->|"runtime: HTTPS"| Google
  Front -->|"runtime: session de paiement"| Stripe
  Stripe -->|"runtime: notification signée"| Front
  Front -->|"runtime: lien de réinitialisation"| Smtp
  Backend -->|"runtime: HTTPS"| LLM
  Backend -->|"runtime: HTTPS"| OCR
  Backend -->|"runtime: SQL, un schéma par service"| Pg
```

### Target (ADR-0002, after step 6)

```mermaid
---
title: Contexte système — IADAF, cible de l'ADR-0002
---
flowchart LR
  Person["Personne : visiteur ou usager (non francophone)"]
  Front["front (Next.js)"]
  Mobile["application mobile (Flutter)"]
  Backend["Backend IADAF (passerelle, services, ai-service)"]
  Pg[("PostgreSQL")]
  Google["Google (connexion)"]
  Stripe["Stripe (paiement)"]
  Smtp["Serveur SMTP"]
  LLM["Fournisseur de LLM (API compatible OpenAI)"]
  OCR["Fournisseur d'OCR (facultatif)"]
  Person --> Front
  Person --> Mobile
  Person -->|"runtime: obtient le jeton d'identité"| Google
  Front -->|"runtime: HTTP /api, jetons de user-service"| Backend
  Mobile -->|"runtime: HTTPS, api.#lt;domaine#gt;"| Backend
  Stripe -->|"runtime: notification signée, api.#lt;domaine#gt;"| Backend
  Backend -->|"runtime: session de paiement"| Stripe
  Backend -->|"runtime: clés publiques"| Google
  Backend -->|"runtime: confirmation, réinitialisation, alertes"| Smtp
  Backend -->|"runtime: HTTPS"| LLM
  Backend -->|"runtime: HTTPS"| OCR
  Backend -->|"runtime: SQL, un schéma par service"| Pg
```

The front stops reading PostgreSQL and stops talking to Google, Stripe and SMTP; ADR-0002
(question 3) has the client obtain the Google ID token, which `user-service` verifies. The first
view is redrawn as steps 3 and 5 ship.

## How to read the folder

| Path | What it holds |
|---|---|
| `decisions/` | Architecture decision records. Start with `0001-adopt-proportional-clean-architecture.md`, then `0002-user-service-owns-accounts-and-authentication.md` and `0003-define-api-conventions.md`. |
| `diagrams/overview/` | Start here: every use case on one page, with its number, what exists today and where it is detailed. |
| `diagrams/procedures/` | Folder and documents: use cases, deposit and check sequences, classes, states of a folder and of a document, the activity from the request to the new card. |
| `diagrams/assistant/` | Assistant: use cases, chat sequence, classes, and the proposal "understand an official letter" (GitHub #279). |
| `diagrams/billing/` | Buying a pack, as the front does it today. |
| `diagrams/authentication/` | Accounts, sign-in, purchases and consent, target of ADR-0002: use cases, sequences, components, the refresh-token state machine, the personal-data flow and the production deployment. |
| `diagrams/architecture/` | Structure: containers and components of each service, the data model and the current production deployment. |
| `specs/` | Business rules and use-case texts, each written once (`authentication-use-cases.md`); `api-route-inventory.md` lists every REST route, its callers and personal data. |
| `glossary.md` | Every term used in the diagrams and ADRs, defined once. |
| `traceability-matrix.md` | Each use case linked to its spec, diagrams, components and tests. |

Every diagram says what it shows: **état actuel** (what the code does) or **cible** (what is decided
or proposed). File numbers give the kind: `01` use case, `02` sequence, `03` component, `04` class,
`05` state, `06` data flow, `07` activity, `08` deployment.

## Related documents

- `CONTRIBUTING.md` § 3 and `AGENTS.md` § Before changing code — a plan, and for a new
  feature an approved diagram, before the code.
- [docs/rgpd](../rgpd/) — DPIA (data protection impact assessment) and other data-protection
  documents (in French).
