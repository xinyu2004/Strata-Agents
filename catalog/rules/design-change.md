# One change, one problem

Applies to every directory. The source is the kernel patch rule: one patch fixes one problem; split a change whose explanation grows long; keep a defect fix separate from cleanup. ASPICE SWE.2 / SWE.3 requires this change to trace to one problem in the architecture or the detailed design.

Before editing, write two sentences: what this one change is, and which invariant must still hold. A change with no problem does not enter the diff.

Required:

- Do not tuck a second problem, a drive-by rename, or a reformat of untouched logic into the diff.
- Before editing, list the dependents: callers, shared data, init order, error paths, and another layer this change could push out of place. A dependent you did not recheck is the one that gets pushed.
- When another defect shows up during the edit, record it and leave that code untouched. The record format is in the `change-closed-loop` skill.
- After the edit, recheck the dependents, not only the line you changed.
- A behavior change needs one check that fails before the edit. The check names its level. A lower level does not close a higher one. How to run it is in the `dynamic-check` skill. The levels are in `verification-level`.

The note before editing is only these lines. The steps and the blank template are in the `change-closed-loop` skill:

```text
Problem: output continues after timeout
Invariant: duty stays 0 while the fault is latched
Dependents: callers of pwm_apply, the fault latch, the default duty at init
Left for later: log format, unrelated renames
```

```text
Good: the subject is only "stop output after timeout". The three callers of pwm_apply and the fault latch are on the recheck list.
Bad: the timeout fix also renames a global and changes an unrelated log format.
Bad: another channel's unit is wrong, so that edit is folded in. Record the unit problem and leave it for the next change.
```
