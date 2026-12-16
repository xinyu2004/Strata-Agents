---
name: dynamic-check
description: >-
  Run the host tests, sanitizers, and coverage that the repository already
  has, and record them separately. Leave target and HIL blank when there is
  no log. Do not install a test framework. Do not record host coverage as MC/DC.
  Use when the user mentions a unit test, ctest, kunit, a sanitizer, coverage,
  or HIL.
---

# Dynamic check

## Find a target that already exists

Use the first one that exists. If none exists, that item is `not-run`:

1. An entry in `tools:` of `strata.yaml` whose `tier` is `dynamic` and whose `command` is non-empty. Run `ctest` only when the build directory already has a test file (`CTestTestfile.cmake`, or the same file under `build/`).
2. A `kunit` target the kernel tree already has. Do not add a new kunit configuration.
3. A Unity or GTest executable the repository already has. Do not add a test framework and do not install one.

Turn on ASan / UBSan only when this host target already supports them, or the build system already has the switch. Do not force a sanitizer onto a cross-compiled target on the host.

## Record

Use [references/evidence.md](references/evidence.md).

- Host tests, sanitizer, and host coverage are three separate rows.
- Say whether coverage is statement, branch, or something else. Do not record a host number as MC/DC.
- Target and HIL stay blank by default. Fill them only from a log the user provides, and name the log path.
- Keep the command. When the version cannot be read, write `version-unknown`.

When behavior changes, at least one check must be able to fail before the edit. If that check does not exist, say so under `Verification still missing`. Do not add an assertion that is always true.

Name the level of the command that ran: unit, integration, or system-or-target. How to place the assertion is in [references/levels.md](references/levels.md). A green result closes only that level. The rule is `verification-level`.
