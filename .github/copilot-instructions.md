The full instructions live in `AGENTS.md`, at the repository root.

Copilot code review only reads this file; when reviewing a PR, check first:

- no secret and no real personal data in the diff;
- no edit to an already merged Flyway migration;
- a test for every feature or fix;
- no `any` in TypeScript, no blocking call inside an `async` function;
- UI texts present in the 4 languages (fr, en, ar, es);
- code, comments, commits and docs written in English, except the UI texts (4 languages)
  and, in French, the legal and GDPR documents (`docs/rgpd`, the DPIA, the legal
  pages), the ADRs, specs and diagrams (`docs/architecture/decisions`,
  `docs/architecture/specs`, `docs/architecture/diagrams`, except ADR-0001 and
  `docs/architecture/diagrams/architecture/`, still in English) and the design
  study (`docs/design`).
