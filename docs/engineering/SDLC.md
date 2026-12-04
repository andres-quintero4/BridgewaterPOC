# SDLC

A lightweight, technology-agnostic lifecycle for time-constrained work.

| Phase | Output | Tool |
|---|---|---|
| Clarify | Requirements, assumptions, open questions | `/planning` |
| Design | Options and recorded decisions (only if significant) | `architect`, `/architecture-decision` |
| Plan | Acceptance criteria, ordered steps | `/planning` |
| Implement | Minimal, verified change | `implementer`, `/implementation` |
| Verify | Test evidence mapped to criteria | `qa-engineer`, `/testing` |
| Review | Independent findings and verdict | `code-reviewer`, `/code-review` |
| Document | Updated docs and ADRs | `.claude/rules/documentation.md` |
| Done | Definition of Done met | `DEFINITION_OF_DONE.md` |

Gates: no implementation without confirmed requirements and plan; no "done" without verification evidence and review.
Scale the ceremony to the size of the change: a one-line fix needs a reproduction and a check, not a design document.
