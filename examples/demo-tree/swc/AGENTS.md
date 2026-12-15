<!-- strata-generated: catalog 0.1.0 profiles=autosar-classic -->

# Strata

## Profile autosar-classic

Applies to languages: c. Always-on rules stay in the repository root AGENTS.md.

# AUTOSAR Classic module shape

Applies to C under `bsw/` and `swc/`. How coding rules are waived is in `misra-posture`. This rule only fixes how a module is laid out.

Required:

- Public symbols carry the module prefix, for example `Can_Write` and `Can_Init`. Do not export an internal function with no prefix.
- Wrap memory sections with MemMap (`CAN_START_SEC_CODE` and that family). Do not invent section names inside the module.
- Compiler-specific keywords go through the compiler-abstraction header. Do not put a `#pragma` or a vendor keyword inside a logic function.
- Do not touch another module's internal variables or internal headers. Cross a module only through its public API and RTE ports.
- Put behavior variants in configuration. A logic function reads the configuration structure. Do not copy several `#ifdef` blocks for the same switch.
- Keep the layers Application / RTE / Services / ECU Abstraction / MCAL. This module does not call an API of a layer above it.

```c
/* good: prefix, configuration, public API */
Std_ReturnType Can_SetControllerMode(uint8 Controller, Can_ControllerStateType mode)
{
    if (Controller >= Can_Config.controller_count)
        return E_NOT_OK;
    return Can_Hw_SetMode(Controller, mode);
}

/* bad: write another module's internal state */
void Can_SetControllerMode(uint8 Controller, uint8 mode)
{
    Com_InternalTxEnabled = (mode == 1);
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
