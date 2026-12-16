---
name: trace-check
description: >-
  Check that a change names the requirement it implements and the
  verification that observes it. A missing link stays open. Do not draw a
  trace that is not in the repository.
  Use when the user mentions traceability, a trace matrix, coverage of
  requirements, or which test proves a requirement.
---

# Trace check

Links are ids that already exist in the repository. This skill does not invent a matrix and does not produce a process score.

## Steps

1. The change names one requirement id. No id means the trace is open. Do not write "traced".
2. The requirement must pass `requirements-quality`, or the trace record says the requirement is still open.
3. Name the verification that observes the requirement, and its level from `verification-level`. A unit test does not close an integration or system claim.
4. A requirement with no verification is open. A verification that names no requirement is open.
5. Record only links you can point at. A missing file or a missing id is an open item, not a guess.

## Record

```text
Change:
Requirement id:
Requirement wording: accepted / open
Verification:
Level: unit / integration / system-or-target
Open items:
```
