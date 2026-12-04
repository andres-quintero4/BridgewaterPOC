---
name: planning
description: Turn a request into confirmed requirements, acceptance criteria and a step-by-step implementation plan before any code is written. Use at the start of any non-trivial task.
argument-hint: "[task or feature description]"
allowed-tools: Read, Grep, Glob
---

# Planning

## When to use
Start of any task larger than a trivial fix, or whenever the request is ambiguous.

## Workflow
1. **Restate** the goal in one or two sentences.
2. **Clarify**: list unknowns; ask the user the ones that change the outcome; record the rest as explicit assumptions.
3. **Acceptance criteria**: observable, testable statements of "done".
4. **Explore** existing code and docs relevant to the change (read-only).
5. **Plan**: ordered, small steps; each names files/areas touched and how it will be verified.
6. **Risks and out-of-scope**: list what will not be done.
7. **Get approval** before implementation begins.

## Deliverables
Requirements, acceptance criteria, assumptions/open questions, ordered plan, risks, out-of-scope list.

## Completion criteria
User confirmed the plan; every step is verifiable; no step introduces unrequested scope. Escalate to the `architect` agent or `/architecture-decision` if a significant structural choice emerges.
