---
paths:
  - "**/bsp/**/*.c"
  - "**/bsp/**/*.h"
  - "**/mcal/**/*.c"
  - "**/mcal/**/*.h"
  - "**/hal/**/*.c"
  - "**/hal/**/*.h"
---

<!-- strata-generated: catalog 0.1.0 -->

# Strata profile bsp-driver

# BSP, MCAL, and HAL

Applies to C under `bsp/`, `mcal/`, and `hal/`. This profile also follows `misra-posture`. Resource lifetime follows safe C: finish allocation during initialization, and no malloc after initialization.

Required:

- Read and write registers through an accessor or a generated register header. Do not scatter raw addresses through driver logic.
- An interrupt service routine holds no policy. It clears a flag, moves a buffer that is already allocated, or sets an event.
- Use fixed-width integers (`stdint.h`). Loops have an upper bound. Do not recurse on a runtime path.
- Check return values. Send the error to the caller. Do not swallow it in the lower layer.
- After initialization, do not allocate and do not free. Prepare the buffers at initialization, and name the owner in the interface contract.

```c
/* good: the address sits behind an accessor; no malloc after initialization */
uint32_t uart_read_lsr(uintptr_t base)
{
    return mmio_read32(base + UART_LSR);
}

void uart_isr(struct uart_port *port)
{
    port->events |= uart_read_lsr(port->base);
}

/* bad: allocate on the runtime path, and put policy in the interrupt */
void uart_isr(struct uart_port *port)
{
    uint8_t *buf = malloc(64);
    if (app_wants_diag())
        log_flush(buf);
    free(buf);
}
```

# MISRA posture

Applies to a profile that includes this rule. C files target MISRA C:2023. C++ files target MISRA C++:2023. MISRA C++:2023 targets C++17 and replaces AUTOSAR C++14. Rule text is not copied here. The project's configured static-analysis tool decides a finding.

Required:

- Mandatory: no deviation.
- Required: a deviation is allowed when it is recorded. The record has the rule id, the location, and the reason. Leave the approval field empty until the person the project names fills it. The template is in the `static-check` skill.
- Advisory: leaving it unchanged is allowed, but mark it in the finding list. Do not treat it as unseen.
- Output from the free tools (compiler warnings, clang-tidy, cppcheck) goes on the `everyday` row. It is not a MISRA compliance conclusion.
- Fill the `compliance` row only after Helix QAC, PC-lint Plus, Polyspace Bug Finder, or Coverity has actually run. Otherwise write `not-run`.
- Do not recite a MISRA rule from memory, and do not invent a new prohibition from a rule number.

When no tool is configured, still write code in this posture: fixed-width integers, checked return values, no hidden side effects. Classify the concrete warnings when a tool is present.

```text
Good: cppcheck reports a null pointer. Record it on everyday / must-fix. The compliance row is not-run.
Good: QAC reports a deviation from a Required rule. Record the deviation. Leave approval empty.
Bad: a remembered number "means no dynamic memory", so a kernel driver is forbidden from calling devm_kzalloc.
Bad: clang-tidy output is renamed into a MISRA compliance report.
```
