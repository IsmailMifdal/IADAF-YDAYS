# Architecture dossier

The single entry point to IADAF's conception documents: how the backend is structured, which
decisions shape it, and how to read the folder. Since ADR-0001 was accepted, code conforms to
this dossier and a change that makes them diverge updates both.

## Scope

The backend as deployed by `docker-compose.yml`: `api-gateway`, `discovery-service`, the four
Spring Boot services (`user`, `demarches`, `document`, `analytics`) and `ai-service` (FastAPI).
The Next.js front is drawn only as a client of the gateway, and so is the mobile app once
ADR-0002 step 3 ships; their internals belong to their teams.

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

```mermaid
---
title: Contexte système — IADAF
---
flowchart LR
  Person["Personne : visiteur ou utilisateur final (non francophone)"]
  Front["front (Next.js, :3000)"]
  Backend["Backend IADAF (gateway, services, ai-service)"]
  LLM["Fournisseur de LLM (API compatible OpenAI)"]
  OCR["Fournisseur d'OCR (facultatif)"]
  Pg[("PostgreSQL")]
  Person --> Front
  Front -->|"runtime: HTTP /api sur le réseau compose, JWT interne"| Backend
  Backend -->|"runtime: HTTPS"| LLM
  Backend -->|"runtime: HTTPS"| OCR
  Backend -->|"runtime: SQL, un schéma par service"| Pg
```

ADR-0002 (accepted) makes the mobile app and Stripe direct clients of the gateway
(`api.<domaine>`), moves the Google identity check and the sending of e-mails from the front to
`user-service`, and replaces the internal JWT with `user-service` access tokens; this diagram is
redrawn as its steps 3 and 5 ship. Who runs the sign-in exchange with Google, the client or
`user-service`, is an open question of ADR-0002. The diagram labels are in French, like ADR-0002,
the authentication spec and diagrams (`CONTRIBUTING.md` § 9).

## How to read the folder

| Path | What it holds |
|---|---|
| `decisions/` | Architecture decision records. Start with `0001-adopt-proportional-clean-architecture.md`, then `0002-user-service-owns-accounts-and-authentication.md`. |
| `diagrams/architecture/` | Component diagrams of the target structure (gateway and discovery, `demarches-service`, `ai-service`). |
| `diagrams/authentication/` | Use cases, then sequences, components, the refresh-token state machine, the personal-data flow and the production deployment, of accounts, sign-in, purchases and consent (ADR-0002). |
| `specs/` | Business rules and use-case texts, each written once (`authentication-use-cases.md`). |
| `glossary.md` | Every term used in the diagrams and ADRs, defined once. |
| `traceability-matrix.md` | Each use case linked to its spec, diagrams, components and tests. |

## Related documents

- `CONTRIBUTING.md` § 3 and `AGENTS.md` § Before changing code — a plan, and for a new
  feature an approved diagram, before the code.
- [docs/rgpd](../rgpd/) — DPIA (data protection impact assessment) and other data-protection
  documents (in French).
