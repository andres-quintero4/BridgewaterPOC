# Testing

- Practice TDD: Red (a failing test that fails for the expected reason, output read), Green (minimal code to pass), Refactor (tests stay green). Do not write production code before its failing test. Work in small cycles, one behavior per test.
- Inside-out order: domain, then application use cases with in-memory fakes of ports, then infrastructure adapters, then API/end-to-end.
- Every behavior change has a test traceable to an acceptance criterion; bug fixes start with a failing reproduction.
- Cover happy path, edge cases and error paths proportionate to risk.
- Tests are deterministic, independent and fast; no reliance on order, wall-clock time or external services unless isolated.
- Test behavior, not implementation details.
- Never delete, skip or loosen a test to get green; investigate the cause.
- Discover the repository's test tooling before running; if none exists, say so rather than inventing commands.
- Report exact commands and output when claiming a pass.
