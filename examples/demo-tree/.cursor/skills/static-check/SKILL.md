---
name: static-check
description: >-
  Run the static checks from the project's tool table and split the result
  into everyday, compliance, and proof rows. An item that did not run is
  not-run, not a pass. Split findings into must-fix, deviation, and tool noise.
  Use when the user mentions static analysis, MISRA, clang-tidy, cppcheck,
  checkpatch, QAC, PC-lint, Polyspace, Coverity, or a deviation.
---

# Static check

## Read the tool table

Read `tools:` from `strata.yaml` at the repository root. Each tool has `command`, `args`, `tier`, and `required_for`. No `tools:` key, or an empty table: every item is `not-run`.

- An empty `command`, or a command string that does not find an executable: that item is `not-run`, with the reason.
- A `command` that contains a path separator names that file only. If the file is missing, do not substitute the same name from `PATH`.
- A relative path is relative to the repository root, for example `scripts/checkpatch.pl`. If the file is not in the tree, the item is `not-run`.
- `clang-tidy` needs `compile_commands.json` in the repository. Without it, the item is `not-run`. Say that a compilation database is required. Do not invent a compiler command line.
- The current change hits a profile listed in a tool's `required_for`, and that tool is missing: stop in this skill and list the yaml fields to fill. Do not write an empty "pass".

## How to run

Run only tools whose `tier` is `everyday`, `compliance`, or `proof` and whose `command` is non-empty. Use the `args` from the table, then the source files in this change. Record the command that ran and the version (`--version`, or `version-unknown` when that fails).

`tier` is the three rows of the report. When one row has several tools, list each one. A row with no actual run is `not-run` for the whole row.

## Classification

Split findings into three classes. The template is [references/report.md](references/report.md):

- must-fix: a definite defect, or a problem under the Mandatory posture.
- deviation: a departure from a Required rule. Write it in [references/deviation.md](references/deviation.md). Leave approval empty.
- tool noise: say why this one is not changed.

cppcheck, clang-tidy, and compiler warnings appear only on `everyday`. They are not a MISRA compliance conclusion. Which conclusion each tool may record is in [references/conclusion.md](references/conclusion.md). A deviation that stays in the tree also names the in-source note and the safety impact. Leave approval empty.
