# Strata-Agents

English documentation: [README.md](README.md).

每次修改适用的约束：

- 每次修改都会碰到分层、一个判断只住一处、接口和单位、执行上下文。
- 一次通过必须写明是单元、集成，还是系统或目标机。低一层的绿，关不了高一层。
- 没跑过的检查记成 `not-run`。这不是通过。
- 内核、BSP、AUTOSAR Classic、中间件按目录打开，不按单条规则勾。
- 变更收口、功能安全、静态检查、动态检查、需求、追溯平时不占上下文，点名才展开。

这些文件在项目里。同事打开同一棵树就能用，不必再安装 Strata。

不包含：MISRA、ISO 26262、ASPICE 的条文；每次编辑运行分析器；Helix QAC、PC-lint Plus、Polyspace、Coverity 的安装。

## 规则

基线规则没有开关。profile 只在命中的目录里生效。

#### 基线

作用于每个文件。给 Cursor 时写在 `.cursor/rules/strata-baseline.mdc`，并且 `alwaysApply: true`。

<table>
  <thead>
    <tr>
      <th align="left" width="240">规则</th>
      <th align="left">用途</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td width="240" nowrap><code>layering</code></td>
      <td>依赖只向下，只通过公开头文件。下层不回调上层的业务。中断里不放策略。</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>design-clarity</code></td>
      <td>一个判断只住一处。一个函数一件事。共享可变状态有主人。用布尔拼出来的隐藏状态机改成有名字的状态。</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>design-change</code></td>
      <td>一次改动只解决一件事，并写明必须仍然成立的不变量。途中发现的第二个问题记下来，不写进同一次 diff。改完复查依赖方。</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>execution-context</code></td>
      <td>碰到共享数据或可能阻塞的代码，写明跑在线程、中断还是底半部。中断里不分配、不睡眠、不等待线程持有的锁。锁的顺序固定。</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>interface-and-units</code></td>
      <td>对外头文件是合同：缓冲区谁分配谁释放、模块用哪一种错误返回、时间用哪一个时基、物理量是什么单位。改合同的同一次改动里更新调用方。变体集中在一处开关，不复制多份 <code>#ifdef</code>。</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>evidence-honesty</code></td>
      <td>检查、覆盖率或证明只有命令实际跑完才记录。没跑的写成 <code>not-run</code>，这不是通过。</td>
    </tr>
    <tr>
      <td width="240" nowrap><code>verification-level</code></td>
      <td>一次通过要写明是哪一层。单元关不了集成，集成关不了系统或目标机。断言读的是使用方真正用到的值。</td>
    </tr>
  </tbody>
</table>

#### Profile

| profile | 目录 | 带上的规则 |
| --- | --- | --- |
| `kernel` | `kernel/`、`drivers/` | `kernel-c` |
| `bsp-driver` | `bsp/`、`mcal/`、`hal/` | `bsp-driver`、`misra-posture` |
| `autosar-classic` | `bsw/`、`swc/` | `autosar-classic`、`misra-posture` |
| `middleware-cxx` | `middleware/`、目录名含 `ara` | `middleware-cxx`、`misra-posture` |

`misra-posture` 不是单独一项，跟在 BSP、AUTOSAR、中间件后面。内核那组不带它。语言只决定组内看哪些后缀：内核看 `.c` / `.h`，中间件看 C++。同一个仓库可以同时留下几组，靠目录分开。

## 技能

平时只看到名字和描述。点名那项工作时才打开对应的 `SKILL.md`。

| 技能 | 什么时候打开 | 工具 |
| --- | --- | --- |
| `change-closed-loop` | 一次改动要收口 | 无 |
| `fusa-software-change` | 软件变更要做安全检查 | 无 |
| `static-check` | 静态检查 | 读 `tools:` |
| `dynamic-check` | 结果要写明单元、集成或系统、目标机 | `ctest` |
| `requirements-quality` | 检查需求措辞 | 无 |
| `trace-check` | 变更要写明它实现的需求 | 无 |

#### 装进项目

本仓库是工具和清单。你的项目仓库才是生成文件的位置。生成文件提交进那棵树。`strata.yaml` 留在跑 `apply` 的这台机器上。

需要 Python 3.11+。在本仓库执行一次：

```bash
pip install -e .
```

不安装也可以：`PYTHONPATH=src python -m strata`。不需要 Node.js。

安装目录是执行命令时的当前目录，和 `git init` 一样。先进入要写代码的仓库，不要在本工具仓库里执行。

```bash
cd /path/to/your-project
strata ls
strata init --agents cursor --rules kernel,bsp-driver --skills static-check
strata apply
```

`strata init` 只写出 `strata.yaml`。这时智能体还读不到规则。`strata apply` 把这些智能体会加载的文件写进同一个项目。写完打开项目即可，写代码时不用再跑 Strata。

| 智能体 | 写入 |
| --- | --- |
| `cursor` | `.cursor/rules/strata-baseline.mdc`、`.cursor/rules/strata-<profile>.mdc`、`.cursor/skills/<id>/` |
| `codex` | `AGENTS.md`、每个源码根一份嵌套 `AGENTS.md`、`.agents/skills/<id>/` |
| `claude` | `CLAUDE.md`、`.claude/rules/strata-<profile>.md`、`.claude/skills/<id>/` |
| `opencode` | `.agents/generated/strata-<profile>.md`、`opencode.json`、`.agents/skills/<id>/` |

技能目录只在该技能打开、并且选了对应智能体时才写。`~/.cursor/skills/` 是个人目录，不会写入。`apply` 会逐条打印写下的路径。

人如果不在那个目录里：

```bash
strata init --target /path/to/your-project
strata apply --config /path/to/your-project/strata.yaml
```

提交生成的规则和技能。`apply` 会把 `strata.yaml` 写进 `.gitignore`。文件里还留着 `strata-generated` 标记的，下次 `apply` 会盖掉。想留下手改，就去掉这个标记。从没带过标记的文件会留着，除非加上 `--force`。

bash 补全这样加载：

```bash
eval "$(strata completion bash)"
```

#### 改配置

在这台机器上改 `strata.yaml`，然后重新 `apply`。智能体不把 `strata.yaml` 当成规则读。`static-check` 和 `dynamic-check` 读里面的 `tools:`。

规则组和技能分开开。新文件里，没写的那一侧是关的。已有文件里，没写的那一侧保持原样。

```bash
strata init --rules kernel,bsp-driver
strata init --skills static-check,dynamic-check
strata init --rules all --skills all
strata init --rules reset
strata init --reset
```

`strata init --rules middleware-cxx` 只重写规则组：点名的打开，其余关掉；技能、智能体、编译器路径、目录 glob 保持原样。`--skills` 只重写技能名单。`--agents cursor` 只重写智能体名单。`--rules reset` 把每个组关掉。`--skills reset` 清空技能和工具命令。`strata init --reset` 把两侧都关、工具清空，并保留 catalog 路径和智能体名单。

什么参数都不写的 `strata init` 只在还没有 `strata.yaml` 时提问，直接回车是关。文件已经在时，这条命令会停下来。`--rules` 写的是组名（`kernel`、`bsp-driver`、`autosar-classic`、`middleware-cxx`），不是某一条规则文件。`reset` 不能和组名写在一起。

支持的智能体名字是 `cursor`、`codex`、`claude`、`opencode`。`agents` 还没写时，`strata ls` 仍然列出各组，并给出警告。名单空着或没有这个字段时，`apply` 一个文件都不写。

`apply` 也会删掉这次已经对不上的生成文件。`build/`、`build-*/`、`CMakeFiles/` 不会写入。

常见修改：

- `profiles.<id>.enabled`：关掉一组
- `profiles.<id>.include`：目录不叫 `drivers/` 或 `bsw/` 时改 glob
- `tools.<id>.command`：检查工具的名字或完整路径。留空表示跳过

交叉编译器不在 `PATH` 上时：

```bash
strata init --compiler /opt/gcc-arm/bin/arm-none-eabi-gcc
```

`command` 写成 `clang-format` 时，检查技能在 `PATH` 里找这个程序。写成 `/opt/llvm/bin/clang-format` 时只认这个文件，找不到就记 `not-run`，不会改用 `PATH` 里的另一个同名程序。

这些程序不会在每次编辑时自动跑，`apply` 也不会安装它们。写代码时靠规则约束。你要求做静态检查时，技能按 `strata.yaml` 里的 `tools:` 执行。没装、没有 `compile_commands.json`、或命令为空，该项是 `not-run`。跳过不是通过。

`init` 只在有技能会用到时才写工具。`static-check` 带上编译器告警、`clang-format`、`clang-tidy`、`cppcheck`、`lizard`。`checkpatch` 要这个技能和 `kernel` 组同时开着才写。`dynamic-check` 带上 `ctest`。其余技能不带工具。两个检查技能都没开时，`tools` 是 `{}`。

`compiler-warnings` 的命令默认是空的，只有传了 `--compiler` 才填写。`PATH` 上有 `cc` 也不会代填。其余免费工具是本机找得到才写入命令，找不到就留空。Helix QAC、PC-lint Plus、Polyspace、Coverity 继续不写，买了之后在 `tools:` 下加一段，再 `apply`。免费工具的结果在 `everyday` 行，不能写成 MISRA 符合性结论。

#### 查看

写代码时不用跑这三条。

- `strata explain drivers/foo.c`：这个文件命中哪一组、技能在不在、工具是 `ready`、`missing` 还是 `skipped`
- `strata doctor`：这台机器上的检查工具找不找得到。它不安装软件
- `strata check`：这台机器上的生成文件是否还和 `strata.yaml` 一致。抓住改了 yaml 却忘了 `apply`，或有人手改了生成文件

示例项目在 `examples/demo-tree/`。本仓库根目录不是已安装的项目。
