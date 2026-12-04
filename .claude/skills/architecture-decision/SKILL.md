---
name: architecture-decision
description: Evaluate options and record a significant technical decision as an ADR in docs/decisions/. Use when choosing technology, structure, data model, integration or any hard-to-reverse approach.
argument-hint: "[decision to be made]"
---

# Architecture Decision

## When to use
A choice is costly to reverse, affects multiple components, or constrains future work. Not for routine implementation details.

## Workflow
1. State the decision and the requirements/constraints driving it.
2. List 2-3 realistic options, including "do nothing" where valid.
3. Compare against the requirements: benefits, costs, risks, reversibility.
4. Recommend one; present to the user for approval. The user decides.
5. Record the approved decision as `docs/decisions/NNNN-short-title.md` using the template in `docs/decisions/README.md`; update the index there.

## Deliverables
ADR with status, context, options, decision, consequences.

## Completion criteria
User approved; ADR saved with next sequential number; rejected options and reasons recorded; no technology chosen without this record.
