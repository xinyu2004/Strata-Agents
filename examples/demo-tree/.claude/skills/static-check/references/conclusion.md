# What each tool is allowed to conclude

The check implementation and the standard text stay apart. This table names the conclusion a row may record. It does not restate coding-standard clauses.

| `tools:` id | tier | Allowed conclusion |
| --- | --- | --- |
| `compiler-warnings`, `clang-format`, `clang-tidy`, `cppcheck`, `lizard`, `checkpatch` | `everyday` | findings, or `not-run` with a reason. Not a MISRA compliance result. |
| `qac`, `pc-lint-plus`, `polyspace-bug-finder`, `coverity` | `compliance` | findings, or `not-run`. An empty command is `not-run`. |
| `polyspace-code-prover` | `proof` | a result only when that tool's log exists. Otherwise `not-run`. |
| `ctest` | `dynamic` | the level that actually ran (`unit`, `integration`, or `system-or-target`). It does not close a level that did not run. |

A deviation still uses [deviation.md](deviation.md). Leave approval empty. Add the in-source note when the finding stays in the tree.
