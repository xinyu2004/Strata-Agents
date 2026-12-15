# Execution context

Applies to every directory. On an embedded target, one edit that wedges another path is usually a context that was never named.

Code that touches shared data or may block names whether it runs in a thread, a task, an interrupt, or a bottom half.

Required:

- In interrupt context, do not allocate, do not sleep, and do not wait on a lock a thread already holds.
- Lock order inside one module is fixed and written in that module's lock comment. New code keeps that order.
- A function reachable from an interrupt keeps interrupt context for the whole call chain. Before adding a call that may sleep, confirm the chain.
- For data shared by an interrupt and a thread, name which side writes and what synchronizes the access. `volatile` alone is not synchronization.

```c
/* good: the interrupt only sets a flag; the thread does the work that may block */
static void foo_isr(void)
{
    foo->event = 1;
}

static void foo_thread(void)
{
    if (foo->event)
        subsystem_report(foo->event);
}

/* bad: the interrupt takes a lock a thread also takes, or allocates */
static void foo_isr(void)
{
    mutex_lock(&foo->lock);
    foo->buf = malloc(32);
    mutex_unlock(&foo->lock);
}
```
