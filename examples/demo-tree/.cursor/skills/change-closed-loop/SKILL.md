---
name: change-closed-loop
description: >-
  Close one change around one problem. Before editing, write the impact and the
  invariant. The diff contains only that one change. A second problem found
  along the way is recorded and left untouched. After the edit, recheck the
  dependents and name the verification that is still missing.
  Use when the user mentions a change closed loop, impact, a drive-by edit,
  or fixing one thing and breaking another.
---

# Change closed loop

Write the impact before editing code. The `design-change` rule is already in context. This skill adds the steps and the blank template.

## Steps

1. Write one sentence for this change, and the invariant that must still hold.
2. List the dependents: callers, shared data, init order, error paths, execution context, and another layer this change could push. The template is [references/impact.md](references/impact.md).
3. Change only that one thing. Reformatting, renames, and a second defect stay out of this diff.
4. A second problem found along the way goes into the shape in [references/second-issue.md](references/second-issue.md). Leave that code untouched.
5. After the edit, recheck each dependent, not only the lines that changed.
6. Name the verification that is still missing (host test, static check, target log). An item that did not run is `not-run`, not a pass.

If the change has no problem, stop and ask what the one problem is. Do not edit first.
