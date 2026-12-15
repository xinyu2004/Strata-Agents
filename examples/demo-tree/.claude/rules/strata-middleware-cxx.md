---
paths:
  - "**/middleware/**/*.cpp"
  - "**/middleware/**/*.cc"
  - "**/middleware/**/*.cxx"
  - "**/middleware/**/*.hpp"
  - "**/middleware/**/*.hh"
  - "**/middleware/**/*.hxx"
  - "**/*ara*/**/*.cpp"
  - "**/*ara*/**/*.cc"
  - "**/*ara*/**/*.cxx"
  - "**/*ara*/**/*.hpp"
  - "**/*ara*/**/*.hh"
  - "**/*ara*/**/*.hxx"
---

<!-- strata-generated: catalog 0.1.0 -->

# Strata profile middleware-cxx

# Middleware C++ boundary

Applies to C++ under `middleware/` and under directories whose names match `*ara*`. The language baseline is C++17. Coding rules are in `misra-posture` (MISRA C++:2023).

exceptions_cross_abi is false for this profile: exceptions do not cross the module ABI. Convert them to an error code or status at the boundary. Do not let an exception escape a public C ABI.

Required:

- A public header is the ABI and API contract. Do not put internal types in a public header.
- A module's public interface stays stable. Replacing the implementation does not require callers to change.
- Ownership is written on the interface. RAII is fine inside the module. When crossing into a no-allocation region or a C interface, hand over a buffer that is already prepared. Do not leak a C++ container across that boundary.
- One error policy at the boundary. After choosing exceptions or error codes, do not mix them in the same public API.

```cpp
/* good: the contract is a public type; the internal buffer stays in the implementation file */
Status publish(std::span<const std::byte> payload);

/* bad: an internal container in the public header, so callers start depending on it */
std::vector<InternalEvent> &pending_events();

/* bad: exceptions are required to stop at the boundary, but the public C function still lets one escape */
extern "C" int ara_send(const uint8_t *data, size_t len)
{
    return client.send(data, len); /* send() throws */
}
```

When `exceptions_cross_abi` is false, the C boundary catches exceptions and returns a status code. When it is true, the header lists the exception types allowed to cross the ABI. Do not add another type inside the implementation.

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
