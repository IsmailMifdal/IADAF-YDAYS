# Retrospective backlog

What the IADAF team delivered, why, and the technical decisions behind it: one entry per
logical work item. It is a historical record, not a changelog: GitHub and Linear hold the
tickets, Git holds every change, the code and `docs/architecture/` hold the current design.

**Maintenance.** The [`feature-retrospective`](../.claude/skills/feature-retrospective/SKILL.md)
skill updates or adds one entry after substantive work; see
[docs/retrospective/README.md](retrospective/README.md). Entries are grouped by month, oldest
first (GitHub has no milestones). The history up to 9 December 2026 was rebuilt from GitHub and
Git ([bootstrap report](retrospective/BOOTSTRAP_REPORT.md)); unfinished work is listed in the
[open work inventory](retrospective/OPEN_WORK_INVENTORY.md), not here.

**Ids.** Each entry starts with a `retro-id` comment: `ISM-<n>` (Linear task), `GH-<n>`
(GitHub issue) or `<TYPE>-<yyyymmdd>-<slug>` when no ticket exists. A Linear id is not the
GitHub issue with the same number.

**Wording.** "CI result verified" means the last recorded checks of the PR were read on GitHub;
"Not verified" means no test run can be confirmed. A decision later reversed stays in its entry;
the reversal is recorded in the later one.

## December 2025

<!-- retro-id: FEAT-20251217-create-maven-multi-module-structure -->
### 2025-12-17 — Maven multi-module backend

- Type: Infrastructure
- PR: #1, #2
- Goal: Lay out the backend as one Maven module per microservice.
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Parent POM (Java 17, Spring Boot 3.2.0, Spring Cloud 2023.0.0) declaring seven modules: discovery, gateway and the business services.
- Decisions: Microservices architecture, one module and one port per service (8761, 8080–8085).
- Verification: Not verified: no CI run is recorded for this PR.

<!-- retro-id: INFRA-20251217-configure-docker-compose-env -->
### 2025-12-17 — Docker Compose with PostgreSQL and pgAdmin

- Type: Infrastructure
- PR: #4, #8
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: docker-compose.yml with PostgreSQL 15 and pgAdmin 4, health checks and named volumes; an init script creating the service schemas; .env.example.
- Decisions: One PostgreSQL database with one schema per service, configured through environment variables.
- Verification: Not verified: no CI run is recorded for this PR.

<!-- retro-id: FEAT-20251217-implement-discovery-service -->
### 2025-12-17 — Eureka discovery service

- Type: Infrastructure
- PR: #5, #7
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Eureka server on port 8761 with Actuator monitoring and per-environment profiles, including a cluster setup.
- Verification: Not verified: no CI run is recorded for this PR.

<!-- retro-id: FEAT-20251217-implement-api-gateway -->
### 2025-12-17 — Spring Cloud Gateway

- Type: Infrastructure
- PR: #10
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Single entry point on port 8080 routing /api/* to five services through Eureka, Resilience4J circuit breakers on every route, CORS origins from configuration.
- Decisions: All client traffic goes through the gateway.
- Verification: Not verified: no CI run is recorded for this PR.

<!-- retro-id: FEAT-20251217-implement-user-service-architecture -->
### 2025-12-17 — User service

- Type: Feature
- PR: #11
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: User entity in the users schema, queries by email, language and country of origin, 8 REST endpoints (CRUD and search).
- Decisions: Layered architecture: controller, service, repository.
- Verification: Not verified: no CI run is recorded for this PR.

<!-- retro-id: FEAT-20251217-add-keycloak-docker-setup -->
### 2025-12-17 — Keycloak and OAuth2 JWT authentication

- Type: Security
- PR: #12, #13, #15, #16, #26
- Goal: Authenticate users and protect every service.
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner. Four PRs, one per phase.
- Delivered: Keycloak 23.0 in Compose with an imported realm (4 roles, OAuth2 clients); JWT validation and role checks in the gateway; resource-server configuration in the user, demarches, document and analytics services.
- Decisions: Keycloak as identity provider; stateless JWT checked by every service.
- Verification: Not verified: no CI run is recorded for this PR.
- Follow-up: Keycloak was removed in October 2026 (PR #30).

<!-- retro-id: FIX-20251218-fix-postgresql-authentication-error -->
### 2025-12-18 — PostgreSQL authentication and SQL init fixes

- Type: Fix
- PR: #14
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Services authenticate to PostgreSQL with environment credentials; SQL init scripts fixed; Hibernate warnings removed; missing OAuth2 dependencies added to the gateway; start-services.sh loads .env with source instead of xargs.
- Verification: Not verified: no CI run is recorded for this PR.

<!-- retro-id: FEAT-20251218-implement-demarches-service -->
### 2025-12-18 — Démarches service

- Type: Feature
- PR: #18
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Administrative procedures with ordered steps and comments, statuses and types (residence permit, naturalisation…), per-user isolation, multi-criteria filters, progress computed from completed steps.
- Verification: Not verified: no CI run is recorded for this PR.

## January 2026

<!-- retro-id: FEAT-20260115-implement-ai-service-integration -->
### 2026-01-15 — Java AI service with OpenAI

- Type: Feature
- PR: #21, #23
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Spring Boot service with conversation history (schema ai): chat, document analysis, suggestions and translation through OpenAI GPT-4.
- Verification: Not verified: no CI run is recorded for this PR.
- Follow-up: Replaced by a Python service in March 2026 (PR #29).

<!-- retro-id: FEAT-20260123-implement-analytics-service -->
### 2026-01-23 — Analytics service

- Type: Feature
- PR: #20
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Service on port 8085 aggregating metrics from the user, demarches and document services over REST, with a 5-minute Caffeine cache and OAuth2 security.
- Verification: Not verified: no CI run is recorded for this PR.
- Follow-up: The aggregation endpoints were removed in November 2026 (ISM-109).

<!-- retro-id: MAINT-20260123-fix-configuration-dependencies-docs -->
### 2026-01-23 — Service configuration and startup documentation

- Type: Maintenance
- PR: #27
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Configuration aligned across services (SQL logging off by default), health-check dependencies added, ai schema added to the PostgreSQL init, startup script and documentation covering every service.
- Verification: Not verified: no CI run is recorded for this PR.

## February 2026

<!-- retro-id: FEAT-20260221-create-integration-test-suite -->
### 2026-02-21 — Integration test scripts

- Type: Maintenance
- PR: #28
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: Shell scripts checking the Docker infrastructure, Eureka registration, OAuth2 authentication and calls between services.
- Verification: Not verified: no CI run is recorded for this PR.

## March 2026

<!-- retro-id: REFACTOR-20260325-refactor-to-three-services -->
### 2026-03-25 — Python FastAPI AI service

- Type: Refactor
- PR: #29
- Goal: Replace the Java AI service and patch vulnerable dependencies.
- Brief: Written by the GitHub Copilot coding agent, merged by the project owner.
- Delivered: ai-service rewritten in Python and FastAPI (port 8086, behind the gateway) with LangChain, ChromaDB and Ollama (Mistral 7B); five CVEs patched in requirements.txt.
- Decisions: Reverses the January 2026 Java service calling OpenAI; three active services.
- Verification: CI result verified: success on the last commit.
- Follow-up: LangChain was removed in October 2026 (PR #30).

<!-- retro-id: FEAT-20260325-front-prototype -->
### 2026-03-25 — Next.js front prototype

- Type: Feature
- Delivered: First Next.js front: user pages and sign-in pages under front/src/app (commits d95adba, 56e0160).
- Verification: Not verified: direct commit to main, without PR, review or CI record.

## April 2026

<!-- retro-id: FEAT-20260415-packs -->
### 2026-04-15 — Packs and mock payment

- Type: Feature
- Delivered: Pack list, pack detail and payment pages with a mock payment helper (commits 2e21aa8, 36b051d).
- Verification: Not verified: direct commit to main, without PR, review or CI record.
- Follow-up: Real Stripe payments arrived in PR #30.

<!-- retro-id: MAINT-20260427-clean-history -->
### 2026-04-27 — History cleanup and app updates

- Type: Maintenance
- Delivered: Python virtual environment excluded from Git, with updates to the gateway, the front and the ai-service knowledge base (commit d7f6bdf, 47 files).
- Verification: Not verified: direct commit to main, without PR, review or CI record.

## October 2026

<!-- retro-id: MAINT-20261018-finalisation-production -->
### 2026-10-18 — Production readiness, phases 0 to 7

- Type: Feature
- PR: #30
- Goal: Make the application ready for its first production release.
- Brief: 24 commits labelled phases 0 to 7, merged into main.
- Delivered: Auth.js sign-in, Stripe, legal pages and GDPR file, rate limiting, internal JWT, real case files with encrypted documents and automatic pre-checks, streamed AI answers, installable web app, CI/CD with end-to-end suite, hardened images, Caddy production overlay, encrypted backups and runbook, per-service PostgreSQL accounts, strict CSP.
- Decisions: Keycloak removed in favour of Auth.js (reverses December 2025); LangChain removed from ai-service (Trivy: 10 high findings to 0); production served behind Caddy.
- Verification: CI result verified: SonarCloud Code Analysis failed on the last commit; the other recorded checks passed or were skipped.

<!-- retro-id: FEAT-20261021-front-redesign -->
### 2026-10-21 — Front visual redesign

- Type: Feature
- Delivered: Light theme and a reworked home page (commit 2162771).
- Decisions: An indigo brand colour was tried, then reverted the same day to the original blue, the French flag colour (commit 108e556).
- Verification: Not verified: direct commit to main, without PR, review or CI record.

<!-- retro-id: DOC-20261028-team-organisation -->
### 2026-10-28 — Team organisation and GitHub templates

- Type: Documentation
- Delivered: docs/equipe/ORGANISATION.md (Web and Mobile teams, roles, backlogs), CODEOWNERS, issue and PR templates (commit 04a5732).
- Verification: Not verified: direct commit to main, without PR, review or CI record.

<!-- retro-id: FEAT-20261028-front-i18n -->
### 2026-10-28 — Interface in four languages

- Type: Feature
- Delivered: Front translated into French, English, Arabic and Spanish, with a right-to-left layout for Arabic (commit da658bc, 75 files).
- Decisions: Every UI text exists in the four languages, now a rule in AGENTS.md.
- Verification: Not verified: direct commit to main, without PR, review or CI record.

<!-- retro-id: ISM-13 -->
### 2026-10-29 — ISM-13 Flyway V1 migrations no longer create schemas

- Type: Fix
- Issue: ISM-13 / GitHub #42
- PR: #64
- Goal: Stop the demarches, document and analytics services crash-looping on a fresh database.
- Delivered: CREATE SCHEMA removed from the V1 migrations; spring.flyway.create-schemas set to false so missing provisioning fails fast.
- Decisions: Schemas are created by provision.sql only; service roles do not create them.
- Verification: CI result verified: Image ai-service (Trivy) failed on the last commit; that job was red on every PR at the time (see ISM-115).

<!-- retro-id: GH-65 -->
### 2026-10-29 — #65 Next.js and zod security update

- Type: Security
- Issue: GitHub #65 (#40 closed as its duplicate)
- PR: #71
- Delivered: next 16.3.8 → 16.4.3 (critical remote code execution advisories) and zod 4.6.5 → 4.6.7.
- Verification: CI result verified: Image ai-service (Trivy) failed on the last commit; that job was red on every PR at the time (see ISM-115).

<!-- retro-id: FIX-20261029-ai-pillow-pypdf -->
### 2026-10-29 — Pillow and pypdf security update

- Type: Security
- PR: #139
- Delivered: Pillow 12.3.0 → 13.0.0 and pypdf 6.19.0 → 6.21.2 in ai-service, clearing the critical Trivy findings that blocked the image push.
- Verification: CI result verified: success on the last commit.

## November 2026

<!-- retro-id: ISM-9 -->
### 2026-11-05 — ISM-9 Contributing guide and shared AI instructions

- Type: Documentation
- Issue: ISM-9, ISM-10 / GitHub #33, #35
- PR: #34
- Delivered: CONTRIBUTING.md (from issue to merge, each rule with its reason), AGENTS.md for AI assistants, CLAUDE.md importing it, Copilot instructions.
- Decisions: One instruction file shared by every AI assistant; PR #36 was closed in favour of #34.
- Verification: CI result verified: success on the last commit.

<!-- retro-id: ISM-23 -->
### 2026-11-05 — ISM-23 Service roles lose CREATE ON DATABASE

- Type: Security
- Issue: ISM-23 / GitHub #53
- PR: #140
- Goal: Close a gap found while testing PR #64: roles granted CREATE directly kept it.
- Delivered: provision.sql revokes CREATE ON DATABASE from each service role and the legacy iadaf_user; the script stays idempotent.
- Verification: CI result verified: success on the last commit.

<!-- retro-id: ISM-38 -->
### 2026-11-05 — ISM-38 Branches, environments and approved releases

- Type: Infrastructure
- Issue: ISM-38 / GitHub #70
- PR: #141
- Delivered: Three permanent branches, dev_v1 (integration), develop (staging) and main (production), with the matching deployment workflow and documentation.
- Decisions: Option B (a single main, tagged releases) was chosen first in #70, then replaced by option A so the team never works on the production branch; only the project owner merges into main.
- Verification: CI result verified: success on the last commit.

<!-- retro-id: ISM-115 -->
### 2026-11-05 — ISM-115 ai-service image without compilers

- Type: Security
- Issue: ISM-115 / GitHub #150 (same title, no link recorded)
- PR: #151
- Delivered: Two-stage ai-service Dockerfile: Python packages are built in a build stage, so build-essential and the kernel headers (CVE-2026-99083) stay out of the final image.
- Decisions: A multi-stage build rather than apt-get upgrade, which the CI layer cache made ineffective.
- Verification: CI result verified: success on the last commit.

<!-- retro-id: ISM-116 -->
### 2026-11-05 — ISM-116 ADR-0001: proportional Clean architecture

- Type: Spec
- Issue: ISM-116 (under ISM-111) / GitHub #152
- PR: #153
- Delivered: docs/architecture/ conception folder with ADR-0001 and component diagrams.
- Decisions: Three rules per backend service: the dependency rule (domain and services never import web or security types), invariants on entities, a port only on a named trigger; chosen with a weighted matrix against keeping the layering or going hexagonal.
- Verification: CI result verified: success on the last commit.

<!-- retro-id: ISM-109 -->
### 2026-11-12 — ISM-109 Remove the analytics aggregation endpoints

- Type: Refactor
- Issue: ISM-109 / GitHub #144
- PR: #164
- Goal: Step 1 of ADR-0001: delete before refactoring.
- Delivered: Dashboard, statistics, activity and evolution endpoints removed with their service, DTOs, REST client, cache and WebFlux dependencies (791 lines deleted).
- Decisions: Reverses the January 2026 aggregation design: nothing in front/, ai-service/ or tests/e2e/ called it, and it bypassed Eureka with fixed URLs. Issues #43 and #44 on these endpoints were closed as not planned the same day.
- Verification: CI result verified: success on the last commit.

## December 2026

<!-- retro-id: GH-207 -->
### 2026-12-09 — #207 Docker and DevOps audit

- Status: In progress: PR #209 open, not merged
- Type: Infrastructure
- Issue: GitHub #207 (no Linear task)
- PR: #209
- Goal: Assess Docker, Compose, CI/CD and deployment before the first secure production release.
- Delivered: Audit and counter-audit (docs/devops/audit/, docs/DevOps/): 66 findings, no P0, 6 P1, a V1 roadmap; Hadolint and Trivy reports; docs corrected where they contradicted the code.
- Decisions: No Dockerfile, Compose or workflow change in this ticket: remediation goes to separate tickets. The git-workflow-guardian skill first included in PR #209 moved to #211.
- Verification: Tested: Hadolint 2.14.0 and Trivy 0.74.0 results versioned in docs/DevOps/reports/. Static review for the rest.

<!-- retro-id: GH-211 -->
### 2026-12-09 — #211 Claude Code workflow skills: Git guardian and retrospective

- Status: In progress: PR #212 open, not merged
- Type: Infrastructure
- Issue: GitHub #211 (no Linear task)
- PR: #212
- Goal: Make Git conventions and delivery history hard to get wrong for the team and its AI assistants.
- Delivered: git-workflow-guardian (read-only checks, PreToolUse hook denying or asking before dangerous git and gh commands) and feature-retrospective (backlog rebuilt from 155 issues, 49 PRs and Git history, Stop hook reminder).
- Decisions: The current dev_v1 → develop → main policy stays active, dev → main is only a proposal; hooks fail open but say so; the model writes entries, scripts only check them; the bootstrap runs only on request.
- Verification: Tested: 64 guardian and 30 retrospective unit tests; hook commands run from settings.json through sh; live Claude Code session: bash -c, "$(…)", cd … && git push, status && gh pr merge denied, heredoc text allowed.
