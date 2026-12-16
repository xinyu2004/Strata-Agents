---
name: requirements-quality
description: >-
  Check that a requirement states one behavior, the condition, and how to
  tell it passed. Vague wording and a missing condition stay open. Do not
  turn a requirement into a design.
  Use when the user mentions requirements, EARS, a requirement review, or
  ambiguous wording.
---

# Requirements quality

This skill reviews the wording of a requirement. It does not write the architecture, and it does not claim a process assessment.

## Steps

1. One requirement, one behavior. Split a sentence that changes two outputs.
2. Write the condition in one of these shapes: while, when, if, or where. A requirement with no condition says when it is always true.
3. Name the observable result and the unit or state. "Handled correctly" and "as appropriate" are open, not accepted.
4. The requirement does not name the function, the file, or the internal variable that will implement it.
5. Unknowns stay `unknown`. Do not invent a safety goal or an ASIL to make the sentence look finished.

## Record

```text
Requirement id:
Condition:
Observable result:
Open wording:
Split from:
```

A requirement that fails this check is not traced as accepted. The link, if any, is recorded by the `trace-check` skill.
