# One decision lives in one place

Applies to every directory. A decision has one body in the program. A second copy of the same condition is a defect, even when both copies currently agree.

Required:

- A function does one job. When a function already has several policy branches, split it by responsibility before adding another flag, then add the new behavior in the new function.
- Name the owner of shared mutable state, and name who may write it from init, an interrupt, and a thread. Do not add a global that has no owner.
- Control flow should read straight through. Replace a hidden state machine made of booleans with named states.
- Use `lizard -C 15` or clang-tidy cognitive complexity as a signal. When a profile threshold is exceeded, split before adding behavior. The threshold is a signal. Split because of responsibility, not to chase the number.

```c
/* good: the output decision lives in one place */
static bool output_allowed(const struct loop *loop)
{
    return loop->state == LOOP_RUN && loop->fault == FAULT_NONE;
}

/* bad: the same decision is copied into two layers; fixing one still lets the other through */
void arbiter_step(struct arbiter *a)
{
    if (a->run && !a->fault)
        pwm_apply(a->duty);
}
void pwm_apply(uint16 duty)
{
    if (g_run && !g_fault)
        hw_write(duty);
}
```
