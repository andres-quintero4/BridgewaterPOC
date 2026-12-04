---
name: debugging
description: Systematically find the root cause of a defect or failure before fixing it. Use when something is broken, a test fails, or behavior is unexpected.
argument-hint: "[symptom, error message or failing test]"
---

# Debugging

## When to use
Any unexpected behavior, failing test or error.

## Workflow
1. **Capture** the symptom exactly: error text, inputs, expected vs actual, environment.
2. **Reproduce** reliably; prefer a failing test. If it cannot be reproduced, say so.
3. **Hypothesize**: list candidate causes; rank by likelihood.
4. **Isolate**: narrow with evidence (logs, minimal cases, bisecting changes); test one hypothesis at a time.
5. **Root cause**: identify the actual cause, not just the symptom.
6. **Fix minimally**, confirm the reproduction now passes, and check for regressions.
7. **Record**: cause, fix, and how recurrence is prevented.

## Deliverables
Reproduction, root-cause statement, minimal fix, regression test, short write-up.

## Completion criteria
Root cause is evidenced (not guessed); reproduction passes after the fix; no unrelated changes.
