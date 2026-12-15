# Record tool results as they ran

Applies to every directory.

A static check, a dynamic check, a coverage number, or a formal proof is recorded only after the command has actually finished.

Required:

- Write `not-run` for an item that did not run, and write the reason (empty command, executable not found, no compilation database, no target log).
- `not-run` is not a pass.
- Do not invent a warning list, a coverage number, an MC/DC figure, or an ASIL conclusion.
- Record the tool name, the command that ran, and the version. When the version cannot be read, write `version-unknown` and still keep the command.
- Statement or branch coverage on the host is not target evidence and is not MC/DC evidence.

When a report has three rows: `everyday` is the free tools, `compliance` is QAC, PC-lint Plus, Polyspace Bug Finder, Coverity, and that class of tool, and `proof` is Polyspace Code Prover. A row that did not run is `not-run`.

```text
Good:
  everyday: cppcheck 2.x, command cppcheck --enable=warning src/foo.c, findings 1
  compliance: not-run, because qac.command is empty
  proof: not-run, no Code Prover log

Bad: QAC did not run, and the record says "MISRA check passed".
Bad: host gcov line coverage is 80%, recorded as MC/DC 80%.
```
