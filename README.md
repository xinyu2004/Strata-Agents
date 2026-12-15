# Strata-Agents

Layered AI agent rules and self-verifying engineering workflows for deterministic system development — starting with Automotive Electronics and expanding down to Linux, BSP, and low-level drivers.

中文说明见 [README.zh.md](README.zh.md)。

Strata writes coding rules, design rules, and check workflows used in automotive electronics into project files that Cursor, OpenCode, Claude, and Codex read. Rules are installed in groups. You do not pick files under `catalog/rules/` one by one.

Two directories:

- **This repository** is the tool and the catalog. After `pip install -e .`, the `strata` command is on the machine.
- **Your project repository** is the install location. Commit the generated files there. Teammates open that project in an agent and do not install Strata.

## Install the command

Python 3.11+ is required. Once, in this repository:

```bash
pip install -e .
```

Without installing: `PYTHONPATH=src python -m strata`. Node.js is not required.

## Install into a project

The install directory is the current directory, the same way `git init` works. Enter the repository you write code in. Do not run this inside the tool repository.

```bash
cd /path/to/your-project
strata ls
strata init --agents cursor --rules kernel,bsp-driver --skills static-check
strata apply
```

`agents` chooses who reads the files. Supported names are `cursor`, `codex`, `claude`, and `opencode`. `strata ls` still prints the groups when `agents` is missing, and warns. `apply` writes only that list, then prints each path. An empty list or a missing field stops `apply` before any file is written. The comment in `strata.yaml` records the same four names.

Bash does not offer `strata` completions until the script is loaded. Add this to `~/.bashrc`:

```bash
eval "$(strata completion bash)"
```

`strata init --rules middleware-cxx` does not ask questions. On an existing file it rewrites only the rule groups: the names you gave are on, the other groups are off, and skills, agents, compiler paths, and directory globs stay. `--skills` rewrites only the skill list. `--agents cursor` rewrites only the agent list. `--rules reset` turns every group off. `--skills reset` clears the skills and the tool commands. `strata init --reset` puts both sides back to off and clears tools, and keeps the catalog path and the agent list.

A bare `strata init` asks only when `strata.yaml` is not there yet. Enter leaves that side off. If the file is already there, the bare command stops. `--rules` takes a group name (`kernel`, `bsp-driver`, `autosar-classic`, `middleware-cxx`), not a single rule file. `reset` cannot be combined with a group name.

`apply` writes the files for the current yaml and deletes a generated file that is no longer part of it. A file that still contains the `strata-generated` marker is replaced. Remove that marker to keep a hand edit. A file that never had the marker is left alone unless you pass `--force`. `apply` still writes the six always-on rules. For Cursor they are `.cursor/rules/strata-baseline.mdc`. Root `AGENTS.md` is written for Codex and Claude. Profile files are named `strata-<profile>`: `.cursor/rules/strata-middleware-cxx.mdc`, `.claude/rules/strata-middleware-cxx.md`, and `.agents/generated/strata-middleware-cxx.md`. `CLAUDE.md` and `opencode.json` keep those names.

From somewhere else, point at that repository:

```bash
strata init --target /path/to/your-project
strata apply --config /path/to/your-project/strata.yaml
```

`strata init` writes only `strata.yaml` at the project root. Agents do not read rules yet.

`strata apply` reads that file and writes the files agents actually load into the **same project**. After that, open the project. No further Strata command is required while editing.

Commit the generated rules and skills. `strata.yaml` stays on the machine that runs `apply`, and `apply` adds it to `.gitignore`. Do not hand-edit generated files. The next `apply` overwrites a file that still has the `strata-generated` marker.

## What each group contains

`strata ls` is the install list. `init` leaves every profile and every skill off. The six rules below are the exception: `apply` always includes them.

These six rules apply to every file. They have no switch. They are about structure and changes, not about tabs or a language dialect. For Cursor they are also `.cursor/rules/strata-baseline.mdc` with `alwaysApply: true`.

| rule | purpose |
| --- | --- |
| `layering` | Calls go downward only, through a public header. A lower layer does not call back into business logic. An interrupt handler does not hold policy. |
| `design-clarity` | One decision lives in one place. A function does one job. Shared mutable state has an owner. Hidden boolean state machines become named states. |
| `design-change` | One change fixes one problem and names the invariant that must still hold. A second bug found along the way is recorded, not folded into the same diff. Dependents are rechecked. |
| `execution-context` | Code that shares data or may block states whether it runs in a thread, an interrupt, or a bottom half. Interrupt context does not allocate, sleep, or wait on a thread's lock. Lock order stays fixed. |
| `interface-and-units` | A public header is the contract: who owns the buffer, which error policy the module uses, which time base, and the unit of each physical quantity. Callers update in the same change. Variants live in one switch, not copied `#ifdef`s. |
| `evidence-honesty` | A check, a coverage number, or a proof is recorded only after the command actually ran. Anything not run is `not-run`, which is not a pass. |

| profile | directories | rules included |
| --- | --- | --- |
| `kernel` | `kernel/`, `drivers/` | `kernel-c` |
| `bsp-driver` | `bsp/`, `mcal/`, `hal/` | `bsp-driver`, `misra-posture` |
| `autosar-classic` | `bsw/`, `swc/` | `autosar-classic`, `misra-posture` |
| `middleware-cxx` | `middleware/`, directories whose name contains `ara` | `middleware-cxx`, `misra-posture` |

`misra-posture` is not its own profile. It is included with BSP, AUTOSAR Classic, and middleware. The kernel group does not include it. Language only filters suffixes inside a group: kernel matches `.c` and `.h`, middleware matches C++. One repository can keep several groups. Directories keep them apart.

Open one side at a time. On a new file, the side you omit stays off. On an existing file, the side you omit stays as it is.

```bash
strata init --rules kernel,bsp-driver
strata init --skills static-check,dynamic-check
strata init --rules all --skills all
strata init --rules reset
strata init --reset
```

When the cross compiler is not on `PATH`, pass its full path:

```bash
strata init --compiler /opt/gcc-arm/bin/arm-none-eabi-gcc
```

The skills are `change-closed-loop`, `fusa-software-change`, `static-check`, and `dynamic-check`. Only the name and description are visible during ordinary edits. The agent opens the matching `SKILL.md` when you mention ASPICE, functional safety, static analysis, or unit tests.

## When a change takes effect

Edit `strata.yaml` on this machine and run `apply` again. Commit the rules and skills. Agents do not load `strata.yaml` as rules. `static-check` and `dynamic-check` read its `tools:` table. Typical edits:

- `profiles.<id>.enabled`: turn a group off
- `profiles.<id>.include`: point at directories that are not named `drivers/` or `bsw/`
- `tools.<id>.command`: a tool's bare name or full path. An empty command skips that tool

A command of `clang-format` is looked up on `PATH` when a check skill runs. A command of `/opt/llvm/bin/clang-format` uses that file only. If it is missing, the result is `not-run`. Another `clang-format` on `PATH` is not substituted.

`apply` does not install these programs, and they do not run on every edit. Rules constrain editing. When you ask for a static check, the skill runs the `tools:` table in `strata.yaml`. A missing program, a missing `compile_commands.json`, or an empty command is `not-run`. A skip is not a pass.

`init` writes a tool only when a skill will run it. `static-check` adds compiler warnings, `clang-format`, `clang-tidy`, `cppcheck`, and `lizard`. `checkpatch` is added only when that skill and the `kernel` group are both on. `dynamic-check` adds `ctest`. The other two skills add no tools. With neither check skill, `tools` is `{}`.

`compiler-warnings` stays an empty command unless you pass `--compiler`. A `cc` found on `PATH` is not filled in. The other free tools are filled when that binary is found, and left empty when it is not. Helix QAC, PC-lint Plus, Polyspace, and Coverity stay out until you add a `tools:` entry and run `apply` again. Output from the free tools belongs on the `everyday` line. It is not a MISRA compliance result.

## Inspect

These three commands are not part of editing.

- `strata explain drivers/foo.c`: which group covers that file, which skills are available, and whether each tool is `ready`, `missing`, or `skipped`
- `strata doctor`: whether check tools on this machine can be found. It does not install them
- `strata check`: whether generated files still match `strata.yaml` on this machine. It catches a yaml edit without `apply`, or a hand-edit of a generated file

The example project is `examples/demo-tree/`. The root of this tool repository is not an installed project.
