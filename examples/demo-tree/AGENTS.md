<!-- strata-generated: catalog 0.1.0 -->

# Strata

Always-on rules apply to every file.

# Layering and dependency direction

Applies to every directory. This rule covers which way a dependency points. It does not cover how a function is written inside.

A dependency points only toward a layer closer to the hardware or closer to a base service. An upper layer may call an interface the lower layer has already published. A lower layer does not call back into upper-layer policy, and it does not grow a branch for one caller.

Two reference stacks:

- Linux: user space → system call → subsystem → driver → bus. A driver uses the subsystem's public API. It does not call another subsystem's internal symbols.
- AUTOSAR Classic: Application → RTE → Services → ECU Abstraction → MCAL. MCAL does not read application calibration. A service does not contain one SWC's policy.

Required:

- Cross a layer only through functions, macros, and types in a public header.
- An implementation behind a stable boundary may be replaced. Callers depend on the boundary, not on file layout or static variables.
- Do not put policy in an interrupt. Leave policy in a thread or task. The interrupt reports an event or fills a buffer that is already prepared.
- When a lower layer needs an upper-layer header to finish its work, pass the data down as a parameter. Do not reverse the dependency.

```c
/* good: the driver only registers with the subsystem; policy stays out of probe */
int foo_probe(struct platform_device *pdev)
{
    return subsystem_register(&foo_ops, dev_get_platdata(&pdev->dev));
}

/* bad: MCAL reads an application global to save a parameter */
uint16 Adc_ReadChannel(uint8 ch)
{
    return App_LastCommand.channel == ch ? raw : 0;
}
```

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

# Interfaces, units, and time base

Applies to every directory. A public header is a contract. When the contract changes, update the callers in the same change.

The contract states four things: who allocates and frees each buffer; which one error return this module uses; which time base time is counted in; the unit of each physical quantity.

Required:

- One module, one error policy. Pick a return code, errno, or a status enum. Do not mix them in the same module.
- Put the unit of a physical quantity in the name or the type, for example `speed_mps` or `timeout_ms`. Do not leave a bare numeric timeout whose unit cannot be read.
- Keep variants of one feature behind one switch or one configuration. Do not copy the same `#ifdef` through the logic.
- AUTOSAR Classic configuration is this rule as applied to BSW. MemMap and configuration-structure detail live in the `autosar-classic` profile, not here.

```c
/* good: the unit is in the name, and the caller owns the buffer */
int32_t speed_mps(const struct wheel *wheel);
Std_ReturnType Can_Write(uint8 hth, const Can_PduType *pdu);

/* bad: a bare timeout; milliseconds and ticks are both possible */
void wait_ready(void)
{
    while (!ready && ++n < 1000)
        ;
}

/* bad: the same switch is copied into two blocks */
#ifdef FEATURE_X
    output_a();
#endif
#ifdef FEATURE_X
    log_a();
#endif
```

Fold the variant into one place: read the configuration, or one function that then chooses the output and the log. Two `#ifdef` blocks will later be updated as only one of them.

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

# A lower gate does not close the next level

Applies to every directory. A passing check names its level. Unit, integration, and system or target are different claims. A green result at a lower level does not close a higher one.

Required:

- The assertion reads the value the consumer uses. A log or status the producer wrote for itself is not that value.
- A unit test that replaces the neighbor with a fake does not close integration. An integration run that never executes the real wiring does not close a system or target run.
- One decision still has one body. A test that stays green while a second copy of the same decision exists is a failing test, even when both copies currently agree.
- Name the gate that passed and the run that failed. Do not record the lower gate as the result of the higher run.
- A host unit or integration result is not target evidence.

The steps for writing the three levels are in the `dynamic-check` skill.

```text
Good: the unit test asserts pwm_apply stays at 0 while the fault is latched.
      Integration asserts the consumer reads that same duty. The system run is not-run,
      and the record says so.
Bad: the module test checks its own status flag and the record says the feature passed.
      The consumer still reads a second copy of the decision.
Bad: host tests are green, recorded as the target run.
```

## Profile index

- kernel: `**/kernel/**`, `**/drivers/**`. `.cursor/rules/strata-kernel.mdc`, `.claude/rules/strata-kernel.md`, `.agents/generated/strata-kernel.md`, nested AGENTS.md: `drivers/AGENTS.md`, `kernel/AGENTS.md`.
- bsp-driver: `**/bsp/**`, `**/mcal/**`, `**/hal/**`. `.cursor/rules/strata-bsp-driver.mdc`, `.claude/rules/strata-bsp-driver.md`, `.agents/generated/strata-bsp-driver.md`, nested AGENTS.md: `bsp/AGENTS.md`, `hal/AGENTS.md`, `mcal/AGENTS.md`.
- autosar-classic: `**/bsw/**`, `**/swc/**`. `.cursor/rules/strata-autosar-classic.mdc`, `.claude/rules/strata-autosar-classic.md`, `.agents/generated/strata-autosar-classic.md`, nested AGENTS.md: `bsw/AGENTS.md`, `swc/AGENTS.md`.
- middleware-cxx: `**/middleware/**`, `**/*ara*/**`. `.cursor/rules/strata-middleware-cxx.mdc`, `.claude/rules/strata-middleware-cxx.md`, `.agents/generated/strata-middleware-cxx.md`, nested AGENTS.md: `middleware/AGENTS.md`, `vendor/ara-com/AGENTS.md`.
