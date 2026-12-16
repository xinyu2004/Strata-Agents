# Strata-Agents

中文说明见 [README.zh.md](README.zh.md)。

Constraints on every change:

- Every edit meets layering, one decision in one place, interface and units, and execution context.
- A passing check names its level: unit, integration, or system or target. A green result at a lower level does not close a higher one.
- A check that did not run is `not-run`. That is not a pass.
- Kernel, BSP, AUTOSAR Classic, and middleware turn on by directory. You do not pick rule files one by one.
- Change closure, functional safety, static checks, dynamic checks, requirements, and traceability stay out of ordinary editing. They open when you name that work.

These files live in the project. A teammate opens the same tree and does not install Strata.

Excluded: clause text of MISRA, ISO 26262, and ASPICE; analyzer execution on every edit; installation of Helix QAC, PC-lint Plus, Polyspace, and Coverity.

## Rules

Baseline rules have no switch. A profile applies only in the directories it matches.

#### Baseline

Applied to every file. Cursor also receives `.cursor/rules/strata-baseline.mdc` with `alwaysApply: true`.

<table>
  <thead>
    <tr>
      <th align="left" width="240">rule</th>
      <th align="left">purpose</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td width="240" nowrap><code>layering</code></td>
      <td>Calls go downward only, through a public header. A lower layer does not call back into business logic. An interrupt handler does not hold policy.</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>design-clarity</code></td>
      <td>One decision lives in one place. A function does one job. Shared mutable state has an owner. Hidden boolean state machines become named states.</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>design-change</code></td>
      <td>One change fixes one problem and names the invariant that must still hold. A second bug found along the way is recorded, not folded into the same diff. Dependents are rechecked.</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>execution-context</code></td>
      <td>Code that shares data or may block states whether it runs in a thread, an interrupt, or a bottom half. Interrupt context does not allocate, sleep, or wait on a thread's lock. Lock order stays fixed.</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>interface-and-units</code></td>
      <td>A public header is the contract: who owns the buffer, which error policy the module uses, which time base, and the unit of each physical quantity. Callers update in the same change. Variants live in one switch, not copied <code>#ifdef</code>s.</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>evidence-honesty</code></td>
      <td>A check, a coverage number, or a proof is recorded only after the command actually ran. Anything not run is <code>not-run</code>, which is not a pass.</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>verification-level</code></td>
      <td>A passing check names its level. Unit does not close integration, and integration does not close a system or target run. The assertion reads the value the consumer uses.</td>
    </tr>
  </tbody>
</table>

#### Profiles

| profile | directories | rules included |
| --- | --- | --- |
| `kernel` | `kernel/`, `drivers/` | `kernel-c` |
| `bsp-driver` | `bsp/`, `mcal/`, `hal/` | `bsp-driver`, `misra-posture` |
| `autosar-classic` | `bsw/`, `swc/` | `autosar-classic`, `misra-posture` |
| `middleware-cxx` | `middleware/`, directories whose name contains `ara` | `middleware-cxx`, `misra-posture` |

`misra-posture` is not its own profile. It is included with BSP, AUTOSAR Classic, and middleware. The kernel group does not include it. Language only filters suffixes inside a group: kernel matches `.c` and `.h`, middleware matches C++. One repository can keep several groups. Directories keep them apart.

## Skills

The name and description are visible during ordinary edits. The `SKILL.md` body opens when that work is named.

| skill | opens when | tools |
| --- | --- | --- |
| `change-closed-loop` | one change must close | none |
| `fusa-software-change` | a software change needs a safety check | none |
| `static-check` | static analysis | from `tools:` |
| `dynamic-check` | a result must name unit, integration, or system or target | `ctest` |
| `requirements-quality` | requirement wording | none |
| `trace-check` | a change must name the requirement it implements | none |

#### Install into a project

This repository is the tool and the catalog. Your project repository is where the generated files go. Commit those files. `strata.yaml` stays on the machine that runs `apply`.

Python 3.11+ is required. Once, in this repository:

```bash
pip install -e .
```

Without installing: `PYTHONPATH=src python -m strata`. Node.js is not required.

The install directory is the current directory, the same way `git init` works. Enter the repository you write code in. Do not run this inside the tool repository.

```bash
cd /path/to/your-project
strata ls
strata init --agents cursor --rules kernel,bsp-driver --skills static-check
strata apply
```

`strata init` writes only `strata.yaml`. Agents do not read rules yet. `strata apply` writes the files those agents load into the same project. After that, open the project. No further Strata command is required while editing.

| agent | written |
| --- | --- |
| `cursor` | `.cursor/rules/strata-baseline.mdc`, `.cursor/rules/strata-<profile>.mdc`, `.cursor/skills/<id>/` |
| `codex` | `AGENTS.md`, one nested `AGENTS.md` at each source root, `.agents/skills/<id>/` |
| `claude` | `CLAUDE.md`, `.claude/rules/strata-<profile>.md`, `.claude/skills/<id>/` |
| `opencode` | `.agents/generated/strata-<profile>.md`, `opencode.json`, `.agents/skills/<id>/` |

A skill directory is written only when that skill is on, and only for an agent that is selected. `~/.cursor/skills/` is personal and is not written. `apply` prints each path it wrote.

From somewhere else:

```bash
strata init --target /path/to/your-project
strata apply --config /path/to/your-project/strata.yaml
```

Commit the generated rules and skills. `apply` adds `strata.yaml` to `.gitignore`. A file that still contains the `strata-generated` marker is replaced on the next `apply`. Remove that marker to keep a hand edit. A file that never had the marker is left alone unless you pass `--force`.

Bash completions load with:

```bash
eval "$(strata completion bash)"
```

#### Change the configuration

Edit `strata.yaml` on this machine and run `apply` again. Agents do not load `strata.yaml` as rules. `static-check` and `dynamic-check` read its `tools:` table.

Open one side at a time. On a new file, the side you omit stays off. On an existing file, the side you omit stays as it is.

```bash
strata init --rules kernel,bsp-driver
strata init --skills static-check,dynamic-check
strata init --rules all --skills all
strata init --rules reset
strata init --reset
```

`strata init --rules middleware-cxx` rewrites only the rule groups: the names you gave are on, the other groups are off, and skills, agents, compiler paths, and directory globs stay. `--skills` rewrites only the skill list. `--agents cursor` rewrites only the agent list. `--rules reset` turns every group off. `--skills reset` clears the skills and the tool commands. `strata init --reset` puts both sides back to off and clears tools, and keeps the catalog path and the agent list.

A bare `strata init` asks only when `strata.yaml` is not there yet. Enter leaves that side off. If the file is already there, the bare command stops. `--rules` takes a group name (`kernel`, `bsp-driver`, `autosar-classic`, `middleware-cxx`), not a single rule file. `reset` cannot be combined with a group name.

Supported agent names are `cursor`, `codex`, `claude`, and `opencode`. `strata ls` still prints the groups when `agents` is missing, and warns. An empty list or a missing field stops `apply` before any file is written.

`apply` also deletes a generated file that is no longer part of the current yaml. `build/`, `build-*/`, and `CMakeFiles/` are never written.

Typical edits:

- `profiles.<id>.enabled`: turn a group off
- `profiles.<id>.include`: point at directories that are not named `drivers/` or `bsw/`
- `tools.<id>.command`: a tool's bare name or full path. An empty command skips that tool

When the cross compiler is not on `PATH`:

```bash
strata init --compiler /opt/gcc-arm/bin/arm-none-eabi-gcc
```

A command of `clang-format` is looked up on `PATH` when a check skill runs. A command of `/opt/llvm/bin/clang-format` uses that file only. If it is missing, the result is `not-run`. Another `clang-format` on `PATH` is not substituted.

`apply` does not install these programs, and they do not run on every edit. Rules constrain editing. When you ask for a static check, the skill runs the `tools:` table. A missing program, a missing `compile_commands.json`, or an empty command is `not-run`. A skip is not a pass.

`init` writes a tool only when a skill will run it. `static-check` adds compiler warnings, `clang-format`, `clang-tidy`, `cppcheck`, and `lizard`. `checkpatch` is added only when that skill and the `kernel` group are both on. `dynamic-check` adds `ctest`. The other skills add no tools. With neither check skill, `tools` is `{}`.

`compiler-warnings` stays an empty command unless you pass `--compiler`. A `cc` found on `PATH` is not filled in. The other free tools are filled when that binary is found, and left empty when it is not. Helix QAC, PC-lint Plus, Polyspace, and Coverity stay out until you add a `tools:` entry and run `apply` again. Output from the free tools belongs on the `everyday` line. It is not a MISRA compliance result.

#### Inspect

These three commands are not part of editing.

- `strata explain drivers/foo.c`: which group covers that file, which skills are available, and whether each tool is `ready`, `missing`, or `skipped`
- `strata doctor`: whether check tools on this machine can be found. It does not install them
- `strata check`: whether generated files still match `strata.yaml` on this machine. It catches a yaml edit without `apply`, or a hand-edit of a generated file

The example project is `examples/demo-tree/`. The root of this tool repository is not an installed project.
