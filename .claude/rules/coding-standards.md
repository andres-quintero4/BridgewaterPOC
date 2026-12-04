# Coding Standards

- Readability over cleverness; names describe intent; functions do one thing.
- Match existing conventions in the repository before introducing new ones.
- Handle errors explicitly at boundaries; never swallow errors silently; fail with actionable messages.
- No dead code, commented-out code, or unowned TODOs.
- Comments explain *why*, not *what*.
- Keep changes cohesive; do not mix refactors with behavior changes.
- Validate inputs at system boundaries; trust internal invariants.
- Prefer the standard library and existing dependencies; adding a dependency requires justification.
