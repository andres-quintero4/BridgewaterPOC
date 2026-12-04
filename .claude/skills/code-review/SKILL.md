---
name: code-review
description: Review a change for correctness, security, test adequacy, maintainability and scope. Use after implementation and testing, before declaring done.
argument-hint: "[diff, files or branch]"
context: fork
agent: code-reviewer
allowed-tools: Read, Grep, Glob, Bash(git status:*), Bash(git diff:*)
---

# Code Review

## When to use
Before a change is considered done. Runs independently of the author via the `code-reviewer` agent.

## Change under review
Uncommitted changes (empty or an error means no git repository or no changes; then review the files named in the request):

!`git status --short 2>&1 | head -50`

!`git diff HEAD 2>&1 | head -2000`

## Workflow
1. Identify the change (diff, files) and the requirement it serves.
2. Read every changed file in full context, not only the diff.
3. Check, in order: correctness against acceptance criteria; security (`.claude/rules/security.md`); error handling; test adequacy; simplicity and scope creep; documentation.
4. For each finding give: severity (blocker/major/minor), `file:line`, the issue, a concrete failure scenario, suggested direction.
5. Do not edit code. Do not report style issues covered by tooling.
6. State a verdict: approve, approve with comments, or request changes.

## Deliverables
Ranked findings list and verdict.

## Completion criteria
All changed files reviewed; findings are specific and verifiable; verdict stated.
