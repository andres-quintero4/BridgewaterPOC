# Definition of Done

A change is done only when all applicable items hold:

- [ ] Requirement and acceptance criteria were written down and confirmed.
- [ ] Implementation matches the approved plan; deviations are reported.
- [ ] No unrequested features, speculative abstractions or dead code.
- [ ] Built test-first (TDD): each behavior has a test that failed before the code and passes now.
- [ ] Each acceptance criterion is verified by a test or documented manual check, with real output.
- [ ] Existing verification still passes; failures and skipped checks are reported.
- [ ] Independent review completed; blockers and major findings resolved.
- [ ] Security rules checked (no secrets, inputs validated, least privilege).
- [ ] Docs and ADRs updated where behavior or decisions changed.
- [ ] Change is committed per conventions in `CLAUDE.md` (only if the user asked to commit).
- [ ] Open issues and assumptions are listed in the final report.
