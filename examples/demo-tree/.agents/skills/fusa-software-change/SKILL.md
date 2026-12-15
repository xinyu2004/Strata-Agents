---
name: fusa-software-change
description: >-
  Record a software change against the ISO 26262-6 checklist: safety
  requirements, ASIL, freedom from interference, and verification gaps.
  When no safety goal exists, write that safety relevance is not established
  for this change. Do not upgrade that into an ASIL conclusion.
  Use when the user mentions functional safety, a safety goal, or freedom
  from interference.
---

# Functional safety software change

This skill produces a checklist. It does not produce a certification conclusion.

## Steps

1. Find the safety goal for this change. When the repository has no safety goal, hazard analysis, or safety requirement, write this on the first line of the checklist: `safety relevance not established for this change`. Stop there. Do not fill in an ASIL. Do not claim conformance to ISO 26262.
2. When a safety goal exists, fill in [references/checklist.md](references/checklist.md). An unknown cell is `unknown`. Do not guess an ASIL.
3. Freedom from interference: state how this software is separated from software of another ASIL (partition, memory, timing, communication). If that cannot be stated, write `unknown`.
4. Verification: write unit, integration, and MC/DC separately. Write an MC/DC number only when a tool log from the target environment is present. Mark host coverage as a host result on its own line.
5. Coding rules point at the project's MISRA posture and the `compliance` row from `static-check`. When that row is `not-run`, the checklist says `not-run` too.

A passing host test is not a completed safety argument.
