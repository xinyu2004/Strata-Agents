---
paths:
  - "**/kernel/**/*.c"
  - "**/kernel/**/*.h"
  - "**/drivers/**/*.c"
  - "**/drivers/**/*.h"
---

<!-- strata-generated: catalog 0.1.0 -->

# Strata profile kernel

# C in the kernel and driver tree

Applies to C under `kernel/` and `drivers/`. Style follows the Linux kernel coding-style, checked with `scripts/checkpatch.pl` in the tree. The safe-C ban on allocation after startup does not apply here.

Required:

- Indent with tabs. Line length follows kernel practice. Names are lower case with underscores.
- Clean up with `goto`, releasing resources in the reverse of the order they were acquired. Do not simulate cleanup with nested `if`s.
- Prefer `devm_*` for allocation and lifetime. Both a failed `probe` and `remove` unregister what was already registered.
- A driver registers through the subsystem API (bus / device / driver). It does not call another subsystem's internal symbols, and it does not export a global the caller should not see.
- Do not `typedef` a struct casually. Header guards use the kernel form.
- One patch does not carry unrelated reformatting. Fix your own lines when `checkpatch` reports them.

```c
/* good: a failed probe uses one cleanup path */
static int foo_probe(struct platform_device *pdev)
{
    struct foo *foo;
    int ret;

    foo = devm_kzalloc(&pdev->dev, sizeof(*foo), GFP_KERNEL);
    if (!foo)
        return -ENOMEM;
    ret = subsystem_register(foo);
    if (ret)
        return ret;
    platform_set_drvdata(pdev, foo);
    return 0;
}

/* bad: bypass the subsystem and touch another component's internal list */
void foo_start(void)
{
    list_add(&foo->node, &other_subsys_internal_list);
}
```

If `scripts/checkpatch.pl` is not in the tree, skip it. Do not substitute another style tool and report that result as checkpatch.
