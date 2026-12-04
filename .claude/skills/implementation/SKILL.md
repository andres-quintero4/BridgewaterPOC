---
name: implementation
description: Execute an approved plan with small, verified, minimal changes. Use only after requirements and plan are confirmed.
argument-hint: "[plan step or reference]"
---

# Implementation

## When to use
After `/planning` produced an approved plan.

## Workflow
1. Confirm the approved plan and acceptance criteria exist; if not, stop and run `/planning`.
2. Read the code you will touch and follow its conventions (`.claude/rules/`).
3. Implement one plan step at a time using TDD cycles; keep each diff minimal and cohesive.
4. Red: write one failing test for the next behavior and run it; confirm it fails for the expected reason. Green: write the least code that passes. Refactor with tests green.
5. Verify after each step using the repository's own tooling; read the real output.
6. If reality contradicts the plan, stop, report, and update the plan with the user. Do not improvise scope.
7. Summarize: changes, deviations, verification results, open issues.

## Deliverables
Working change, tests, summary with evidence.

## Completion criteria
All plan steps done or explicitly reported open; verification run and honestly reported; no unrequested changes; ready for `/code-review`.
