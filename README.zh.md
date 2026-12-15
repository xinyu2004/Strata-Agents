# Strata-Agents

Layered AI agent rules and self-verifying engineering workflows for deterministic system development — starting with Automotive Electronics and expanding down to Linux, BSP, and low-level drivers.

English documentation: [README.md](README.md).

Strata 把汽车电子里常用的编码纪律、设计纪律和检查流程，写成 Cursor、OpenCode、Claude、Codex 都能读的项目文件。规则按组安装，不按 `catalog/rules/` 里的文件逐个勾选。

有两棵目录：

- **本仓库**是工具和清单。`pip install -e .` 之后，机器上有 `strata` 命令。
- **你的项目仓库**才是安装位置。生成文件提交在那棵树里。同事打开项目即可，不必再安装 Strata。

## 先装命令

需要 Python 3.11+。在本仓库执行一次：

```bash
pip install -e .
```

不安装也可以：`PYTHONPATH=src python -m strata`。不需要 Node.js。

## 装进项目

安装目录是执行命令时的当前目录，和 `git init` 一样。先进入要写代码的仓库，不要在本工具仓库里执行。

```bash
cd /path/to/your-project
strata ls
strata init --agents cursor --rules kernel,bsp-driver --skills static-check
strata apply
```

`agents` 决定写给谁。支持的名字是 `cursor`、`codex`、`claude`、`opencode`。`agents` 还没写时，`strata ls` 仍然列出各组，并给出警告。`apply` 只给这份名单写文件，并逐条打印路径。名单空着或没有这个字段时，`apply` 一个文件都不写。`strata.yaml` 里的注释写着同样的四个名字。

bash 不会自动补全 `strata`。把下面这一行放进 `~/.bashrc`：

```bash
eval "$(strata completion bash)"
```

`strata init --rules middleware-cxx` 不再提问。文件已经存在时，它只重写规则组：点名的打开，其余关掉；技能、智能体、编译器路径、目录 glob 保持原样。`--skills` 只重写技能名单。`--agents cursor` 只重写智能体名单。`--rules reset` 把每个组关掉。`--skills reset` 清空技能和工具命令。`strata init --reset` 把两侧都关、工具清空，并保留 catalog 路径和智能体名单。

什么参数都不写的 `strata init` 只在还没有 `strata.yaml` 时提问，直接回车是关。文件已经在时，这条命令会停下来。`--rules` 写的是组名（`kernel`、`bsp-driver`、`autosar-classic`、`middleware-cxx`），不是某一条规则文件。`reset` 不能和组名写在一起。

`apply` 按当前 yaml 生成文件，并删掉这次已经对不上的生成文件。文件里还留着 `strata-generated` 标记的，下次会被盖掉。想留下手改，就去掉这个标记。从没带过标记的文件会留着，除非加上 `--force`。`apply` 仍会写上那六条始终生效的规则。给 Cursor 时写在 `.cursor/rules/strata-baseline.mdc`。根上的 `AGENTS.md` 写给 Codex 和 Claude。组文件名是 `strata-<profile>`：`.cursor/rules/strata-middleware-cxx.mdc`、`.claude/rules/strata-middleware-cxx.md`、`.agents/generated/strata-middleware-cxx.md`。`CLAUDE.md`、`opencode.json` 仍用这些名字。

人如果不在那个目录里，用 `--target` 指过去，效果相同：

```bash
strata init --target /path/to/your-project
strata apply --config /path/to/your-project/strata.yaml
```

`strata init` 只写出项目根上的 `strata.yaml`。这时智能体还读不到规则。

`strata apply` 读这份 yaml，把智能体真正会读的文件写进**同一个项目**。写完就生效。之后打开这个项目即可，不用再跑 Strata。

提交生成的规则和技能。`strata.yaml` 留在跑 `apply` 的这台机器上，`apply` 会把它写进 `.gitignore`。生成文件不要手改，还带着 `strata-generated` 标记的，下次 `apply` 会盖掉。

## 各组里有什么

`strata ls` 是安装清单。`init` 默认把每个 profile 和每个技能都关掉。下面六条例外：只要 `apply`，它们就会写上。

下面六条改任何文件都会读到，没有开关。它们管结构和改动方式，不管缩进或某一种语言方言。给 Cursor 时另外写成 `.cursor/rules/strata-baseline.mdc`，并且 `alwaysApply: true`。

| 规则 | 用途 |
| --- | --- |
| `layering` | 依赖只向下，只通过公开头文件。下层不回调上层的业务。中断里不放策略。 |
| `design-clarity` | 一个判断只住一处。一个函数一件事。共享可变状态有主人。用布尔拼出来的隐藏状态机改成有名字的状态。 |
| `design-change` | 一次改动只解决一件事，并写明必须仍然成立的不变量。途中发现的第二个问题记下来，不写进同一次 diff。改完复查依赖方。 |
| `execution-context` | 碰到共享数据或可能阻塞的代码，写明跑在线程、中断还是底半部。中断里不分配、不睡眠、不等待线程持有的锁。锁的顺序固定。 |
| `interface-and-units` | 对外头文件是合同：缓冲区谁分配谁释放、模块用哪一种错误返回、时间用哪一个时基、物理量是什么单位。改合同的同一次改动里更新调用方。变体集中在一处开关，不复制多份 `#ifdef`。 |
| `evidence-honesty` | 检查、覆盖率或证明只有命令实际跑完才记录。没跑的写成 `not-run`，这不是通过。 |

| profile | 目录 | 带上的规则 |
| --- | --- | --- |
| `kernel` | `kernel/`、`drivers/` | `kernel-c` |
| `bsp-driver` | `bsp/`、`mcal/`、`hal/` | `bsp-driver`、`misra-posture` |
| `autosar-classic` | `bsw/`、`swc/` | `autosar-classic`、`misra-posture` |
| `middleware-cxx` | `middleware/`、目录名含 `ara` | `middleware-cxx`、`misra-posture` |

`misra-posture` 不是单独一项，跟在 BSP、AUTOSAR、中间件后面。内核那组不带它。语言只决定组内看哪些后缀：内核看 `.c` / `.h`，中间件看 C++。同一个仓库可以同时留下几组，靠目录分开。

规则组和技能分开开。新文件里，没写的那一侧是关的。已有文件里，没写的那一侧保持原样。

```bash
strata init --rules kernel,bsp-driver
strata init --skills static-check,dynamic-check
strata init --rules all --skills all
strata init --rules reset
strata init --reset
```

交叉编译器不在 `PATH` 上时，写完整路径：

```bash
strata init --compiler /opt/gcc-arm/bin/arm-none-eabi-gcc
```

四个技能是 `change-closed-loop`、`fusa-software-change`、`static-check`、`dynamic-check`。平时只有名字和描述。你提到 ASPICE、功能安全、静态分析、单元测试时，智能体才打开对应的 `SKILL.md`。

## 改了什么时候生效

在这台机器上改 `strata.yaml`，然后重新 `apply`。提交规则和技能。智能体不把 `strata.yaml` 当成规则读。`static-check` 和 `dynamic-check` 读里面的 `tools:`。常见修改：

- `profiles.<id>.enabled`：关掉一组
- `profiles.<id>.include`：目录不叫 `drivers/` 或 `bsw/` 时改 glob
- `tools.<id>.command`：检查工具的名字或完整路径。留空表示跳过

`command` 写成 `clang-format` 时，检查技能在 `PATH` 里找这个程序。写成 `/opt/llvm/bin/clang-format` 时只认这个文件，找不到就记 `not-run`，不会改用 `PATH` 里的另一个同名程序。

这些程序不会在每次编辑时自动跑，`apply` 也不会安装它们。写代码时靠规则约束。你要求做静态检查时，技能按 `strata.yaml` 里的 `tools:` 执行。没装、没有 `compile_commands.json`、或命令为空，该项是 `not-run`。跳过不是通过。

`init` 只在有技能会用到时才写工具。`static-check` 带上编译器告警、`clang-format`、`clang-tidy`、`cppcheck`、`lizard`。`checkpatch` 要这个技能和 `kernel` 组同时开着才写。`dynamic-check` 带上 `ctest`。另外两个技能不带工具。两个检查技能都没开时，`tools` 是 `{}`。

`compiler-warnings` 的命令默认是空的，只有传了 `--compiler` 才填写。`PATH` 上有 `cc` 也不会代填。其余免费工具是本机找得到才写入命令，找不到就留空。Helix QAC、PC-lint Plus、Polyspace、Coverity 继续不写，买了之后在 `tools:` 下加一段，再 `apply`。免费工具的结果在 `everyday` 行，不能写成 MISRA 符合性结论。

## 排错

写代码时不用跑这三条。

- `strata explain drivers/foo.c`：这个文件命中哪一组、技能在不在、工具是 `ready`、`missing` 还是 `skipped`
- `strata doctor`：这台机器上的检查工具找不找得到。它不安装软件
- `strata check`：这台机器上的生成文件是否还和 `strata.yaml` 一致。抓住改了 yaml 却忘了 `apply`，或有人手改了生成文件

示例项目在 `examples/demo-tree/`。本仓库根目录不是已安装的项目。
