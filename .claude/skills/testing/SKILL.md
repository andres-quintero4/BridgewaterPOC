---
name: testing
description: Design, run and report verification of a change against its acceptance criteria. Use after implementation, when adding coverage, or to reproduce a defect.
argument-hint: "[change, feature or acceptance criteria]"
---

# Testing

## When to use
After implementation, before review, or when a defect needs a reproduction.

## Workflow
1. Gather acceptance criteria and the change summary.
2. Map each criterion to one or more test cases: happy path, edge cases, error paths.
3. Discover the repository's existing test tooling and conventions. If none exists, report that and propose options; do not invent commands.
4. Write or update tests test-first (see Red/Green/Refactor in `.claude/rules/testing.md`); run them; capture exact commands and output, including the initial failing run.
5. Investigate failures to root cause; never skip, delete or loosen tests to pass.
6. Report gaps: what is not tested and why.

## Deliverables
Criterion-to-test mapping, commands and results, coverage gaps, defects with reproduction steps.

## Completion criteria
Every acceptance criterion is verified or listed as a gap; results come from real runs.
