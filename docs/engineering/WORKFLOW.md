# Workflow

## Day-to-day flow
1. Describe the task. Run `/planning`; confirm the plan.
2. If a significant choice arises, run `/architecture-decision` (the `architect` agent analyzes; the user decides).
3. Run `/implementation` (or delegate to `implementer`).
4. Run `/testing` (or delegate to `qa-engineer`).
5. Run `/code-review` (executes in the read-only `code-reviewer`).
6. Walk through `DEFINITION_OF_DONE.md`; report outcomes honestly.
For failures at any step use `/debugging`.

## Agents vs skills
Skills are procedures; agents are isolated roles with restricted tools. Use an agent when independence or tool restriction matters (review, design analysis).

## Hooks
Configured in `.claude/settings.json`, scripts in `.claude/hooks/`:
- `SessionStart` -> `session-context.sh`: prints repo status. Read-only.
- `PreToolUse` (Write|Edit|MultiEdit|NotebookEdit) -> `protect-files.sh`: blocks edits to secrets and `.git`. Resolves relative paths, `..`, symlinks and case; fails closed (requires `jq`).
- `qa-engineer` frontmatter hook -> `qa-scope.sh`: limits that agent's Write/Edit to test-like paths.

### Adding technology-specific hooks later
Once a stack is chosen (recorded as an ADR):
1. Confirm the exact format/lint/test command works locally.
2. Add a script in `.claude/hooks/` that runs that single fixed command; do not pass model-provided text to a shell.
3. Register it under `PostToolUse` with matcher `Write|Edit|MultiEdit`, a short `timeout`, and scope it to relevant file types inside the script.
4. Keep slow checks (full test suites) out of hooks; run them via `/testing`.
5. Add the command to `CLAUDE.md` and matching `permissions.allow` entries in `settings.json`.

## Permissions
Baseline is conservative: read-only git is allowed; commits, pushes and branch changes ask; secrets reads, destructive commands and network downloaders are denied. Personal overrides go in `.claude/settings.local.json` (not committed).

## Enforced vs instructional
| Control | Enforced by tooling? | Notes |
|---|---|---|
| Reviewer cannot modify files | Yes | Tool list is `Read, Grep, Glob` (no Edit/Write/Bash). Caller supplies the diff (`/code-review` injects it). |
| Architect cannot modify files | Yes | Tools are read and web only. |
| QA edits only test files | Partly | Write/Edit enforced by `qa-scope.sh` (path heuristic: test/spec/fixture/e2e). Bash is unrestricted, so this is instructional for shell writes. |
| Implementer stays within plan | No | Instruction only. |
| No secrets edits | Partly | Write/Edit tools enforced by hook and deny rules. Shell (`cat .env`, `echo > .env`) is not covered. |
| Destructive git/shell commands | Partly | Deny rules match command prefixes; variants (e.g. via `sh -c`) can evade them. Use sandboxing for stronger guarantees. |
| No commit/push without request | Yes (prompt) | `ask` rules prompt the user; they do not forbid. |

Per-path hooks and deny rules are guardrails against mistakes, not a security boundary against a determined agent.
