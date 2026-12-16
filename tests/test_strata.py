import json
import os
import stat
from pathlib import Path

import pytest
import yaml

from strata.apply import apply_project, check_project
from strata.cli import main
from strata.doctor import probe_tools, resolve_command
from strata.explain import explain_path
from strata.globmatch import directory_anchor, match
from strata.initcmd import init_project
from strata.load import ConfigError, load_project
from strata.project import project_files

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog"


def test_globs():
    assert match("drivers/foo.c", "**/drivers/**")
    assert match("kernel/sched/core.c", "**/kernel/**")
    assert not match("notdrivers/foo.c", "**/drivers/**")
    assert match("vendor/ara-com/foo.cpp", "**/*ara*/**")
    assert not match("middleware/svc.cpp", "**/*ara*/**")
    assert match("middleware/svc.cpp", "**/middleware/**")
    assert directory_anchor("**/kernel/**") == ("name", "kernel")
    assert directory_anchor("**/*ara*/**") == ("name", "*ara*")
    assert directory_anchor("bsp/**") == ("fixed", "bsp")
    assert directory_anchor("**/*.c") is None


def test_schema_file_is_json():
    schema = json.loads((ROOT / "schemas" / "strata.schema.json").read_text(encoding="utf-8"))
    assert "profiles" in schema["properties"]
    assert "command" in schema["$defs"]["tool"]["properties"]


def _tree(tmp: Path) -> None:
    for rel in (
        "drivers/foo.c",
        "drivers/readme.md",
        "kernel/sched.c",
        "bsp/bar.c",
        "bsw/mod.c",
        "middleware/svc.cpp",
        "vendor/ara-com/port.cpp",
    ):
        path = tmp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("int x;\n", encoding="utf-8")


def _write_config(tmp: Path, *, kernel: bool = True, bsp: bool = True, autosar: bool = True, middleware: bool = True, compiler: str = "", agents: tuple[str, ...] = ("cursor", "codex", "claude", "opencode")) -> None:
    profiles = []
    for name, enabled in (
        ("kernel", kernel),
        ("bsp-driver", bsp),
        ("autosar-classic", autosar),
        ("middleware-cxx", middleware),
    ):
        profiles.append(f"  {name}:\n    enabled: {'true' if enabled else 'false'}")
    tools = "\n".join(
        f"  {name}:\n    command: \"\"\n    args: []\n    required_for: []"
        for name in (
            "clang-format",
            "clang-tidy",
            "cppcheck",
            "lizard",
            "checkpatch",
            "ctest",
            "qac",
        )
    )
    agent_lines = "\n".join(f"  - {name}" for name in agents)
    text = f"""catalog: {CATALOG.as_posix()}
catalog_version: "0.1.0"
agents:
{agent_lines}
profiles:
{chr(10).join(profiles)}
skills:
  - change-closed-loop
  - fusa-software-change
  - static-check
  - dynamic-check
tools:
  compiler-warnings:
    command: "{compiler}"
    args: ["-Wall", "-Wextra"]
    required_for: []
{tools}
"""
    (tmp / "strata.yaml").write_text(text, encoding="utf-8")


def test_directory_projection_does_not_duplicate_into_cursor_rules(tmp_path: Path):
    _tree(tmp_path)
    _write_config(tmp_path)
    config = load_project(tmp_path / "strata.yaml")
    files = project_files(config)
    assert "drivers/AGENTS.md" in files
    assert "kernel/AGENTS.md" in files
    assert ".cursor/rules/strata-kernel.mdc" in files
    assert "scripts/checkpatch.pl" in files[".cursor/rules/strata-kernel.mdc"]
    assert "scripts/checkpatch.pl" in files["drivers/AGENTS.md"]
    assert "no malloc after initialization" not in files["drivers/AGENTS.md"]
    assert "no malloc after initialization" in files["bsp/AGENTS.md"]
    assert "MISRA C:2023" in files["bsp/AGENTS.md"]
    assert "MISRA C:2023" not in files["kernel/AGENTS.md"]
    assert "exceptions_cross_abi is false" in files["middleware/AGENTS.md"]
    assert "exceptions_cross_abi is false" in files["vendor/ara-com/AGENTS.md"]
    assert "One decision lives in one place" in files["AGENTS.md"]
    assert "does not close the next level" in files["AGENTS.md"]
    assert "does not close the next level" in files[".cursor/rules/strata-baseline.mdc"]
    assert "alwaysApply: true" in files[".cursor/rules/strata-baseline.mdc"]
    assert "One decision lives in one place" in files[".cursor/rules/strata-baseline.mdc"]
    assert "One decision lives in one place" not in files["drivers/AGENTS.md"]
    assert files["CLAUDE.md"].strip().endswith("@AGENTS.md")
    assert ".agents/skills/static-check/SKILL.md" in files
    assert ".cursor/skills/static-check/SKILL.md" in files
    assert files[".agents/skills/static-check/SKILL.md"] == files[".claude/skills/static-check/SKILL.md"]
    assert files[".cursor/skills/static-check/SKILL.md"] == files[".claude/skills/static-check/SKILL.md"]
    assert ".agents/generated/strata-kernel.md" in files
    assert "opencode.json" in files


def test_cursor_only_skips_nested_and_build(tmp_path: Path):
    _tree(tmp_path)
    (tmp_path / "build" / "kernel").mkdir(parents=True)
    (tmp_path / "build-sil" / "middleware").mkdir(parents=True)
    (tmp_path / "middleware" / "com" / "include" / "gf_ara").mkdir(parents=True)
    (tmp_path / "projects" / "adc" / "cfg" / "gf_ara_cfg").mkdir(parents=True)
    _write_config(tmp_path, agents=("cursor", "codex"))
    files = project_files(load_project(tmp_path / "strata.yaml"))
    assert "middleware/AGENTS.md" in files
    assert "middleware/com/include/gf_ara/AGENTS.md" not in files
    assert "projects/adc/cfg/gf_ara_cfg/AGENTS.md" in files
    assert "build/kernel/AGENTS.md" not in files
    assert "build-sil/middleware/AGENTS.md" not in files
    assert ".cursor/rules/strata-middleware-cxx.mdc" in files
    assert "CLAUDE.md" not in files
    assert "opencode.json" not in files
    cursor_only = tmp_path / "cursor"
    cursor_only.mkdir()
    _tree(cursor_only)
    _write_config(cursor_only, agents=("cursor",))
    cursor_files = project_files(load_project(cursor_only / "strata.yaml"))
    assert "drivers/AGENTS.md" not in cursor_files
    assert "AGENTS.md" not in cursor_files
    assert ".cursor/rules/strata-kernel.mdc" in cursor_files
    assert ".cursor/skills/static-check/SKILL.md" in cursor_files
    assert ".agents/skills/static-check/SKILL.md" not in cursor_files
    assert "alwaysApply: true" in cursor_files[".cursor/rules/strata-baseline.mdc"]


def test_missing_directory_uses_glob_files(tmp_path: Path):
    _write_config(tmp_path, bsp=False, autosar=False, middleware=False)
    config = load_project(tmp_path / "strata.yaml")
    files = project_files(config)
    assert "drivers/AGENTS.md" not in files
    rule = files[".cursor/rules/strata-kernel.mdc"]
    assert "alwaysApply: false" in rule
    assert "**/drivers/**/*.c" in rule
    assert "scripts/checkpatch.pl" in rule
    assert "scripts/checkpatch.pl" not in files["AGENTS.md"]
    assert "Codex does not load" in files["AGENTS.md"]
    claude = files[".claude/rules/strata-kernel.md"]
    assert 'paths:' in claude
    assert "**/kernel/**/*.h" in claude
    opencode = json.loads(files["opencode.json"])
    assert ".agents/generated/strata-kernel.md" in opencode["instructions"]
    assert "scripts/checkpatch.pl" in files[".agents/generated/strata-kernel.md"]


def test_apply_check_and_stale_removal(tmp_path: Path):
    _tree(tmp_path)
    _write_config(tmp_path)
    config = load_project(tmp_path / "strata.yaml")
    apply_project(config)
    assert check_project(config) == []
    apply_project(config)
    assert check_project(config) == []
    agents = tmp_path / "drivers" / "AGENTS.md"
    assert not agents.is_symlink()
    skill = tmp_path / ".agents" / "skills" / "static-check" / "SKILL.md"
    assert skill.is_file() and not skill.is_symlink()
    bsp_agents = tmp_path / "bsp" / "AGENTS.md"
    assert bsp_agents.is_file()
    text = (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    text = text.replace("bsp-driver:\n    enabled: true", "bsp-driver:\n    enabled: false", 1)
    (tmp_path / "strata.yaml").write_text(text, encoding="utf-8")
    config = load_project(tmp_path / "strata.yaml")
    apply_project(config)
    assert not bsp_agents.exists()
    assert (tmp_path / "bsp" / "bar.c").is_file()
    assert check_project(config) == []
    agents.write_text(agents.read_text(encoding="utf-8") + "\nedit\n", encoding="utf-8")
    assert any(item.startswith("differs") for item in check_project(config))
    kept = tmp_path / "drivers" / "AGENTS.md"
    kept.write_text("# local notes\n", encoding="utf-8")
    text = (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    text = text.replace("kernel:\n    enabled: true", "kernel:\n    enabled: false", 1)
    (tmp_path / "strata.yaml").write_text(text, encoding="utf-8")
    config = load_project(tmp_path / "strata.yaml")
    apply_project(config)
    assert kept.is_file()
    assert kept.read_text(encoding="utf-8") == "# local notes\n"
    assert not (tmp_path / ".agents" / "strata-manifest.json").exists()
    assert not (tmp_path / ".agents" / "strata-tools.json").exists()
    ignore = (tmp_path / ".gitignore").read_text(encoding="utf-8")
    assert any(line.strip() in {"strata.yaml", "/strata.yaml"} for line in ignore.splitlines())
    assert "strata-manifest.json" not in ignore
    assert check_project(config) == []


def test_refuse_unmarked_agents(tmp_path: Path):
    _tree(tmp_path)
    _write_config(tmp_path, bsp=False, autosar=False, middleware=False)
    (tmp_path / "AGENTS.md").write_text("# local notes\n", encoding="utf-8")
    config = load_project(tmp_path / "strata.yaml")
    with pytest.raises(ConfigError, match="refusing to overwrite"):
        apply_project(config)


def test_explain(tmp_path: Path):
    _tree(tmp_path)
    _write_config(tmp_path, compiler="/no/such/strata-cc")
    config = load_project(tmp_path / "strata.yaml")
    c_file = explain_path(config, "drivers/foo.c")
    assert "kernel -> drivers/AGENTS.md" in c_file
    assert "rule: kernel-c" in c_file
    assert "bsp-driver" not in c_file
    assert "compiler-warnings: missing" in c_file
    readme = explain_path(config, "drivers/readme.md")
    assert "language does not match" in readme
    cpp = explain_path(config, "middleware/svc.cpp")
    assert "middleware-cxx -> middleware/AGENTS.md" in cpp
    assert "change-closed-loop (available, not auto-injected)" in cpp


def test_version_and_exceptions_switch(tmp_path: Path):
    _write_config(tmp_path)
    bad = (tmp_path / "strata.yaml").read_text(encoding="utf-8").replace("0.1.0", "9.9.9")
    (tmp_path / "strata.yaml").write_text(bad, encoding="utf-8")
    with pytest.raises(ConfigError, match="catalog_version"):
        load_project(tmp_path / "strata.yaml")
    _write_config(tmp_path)
    text = (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    text = text.replace(
        "middleware-cxx:\n    enabled: true",
        "middleware-cxx:\n    enabled: true\n    exceptions_cross_abi: true",
    )
    (tmp_path / "strata.yaml").write_text(text, encoding="utf-8")
    _tree(tmp_path)
    config = load_project(tmp_path / "strata.yaml")
    files = project_files(config)
    assert "exceptions_cross_abi is true" in files["middleware/AGENTS.md"]
    text = text.replace("kernel:\n    enabled: true", "kernel:\n    enabled: true\n    exceptions_cross_abi: true")
    (tmp_path / "strata.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="exceptions_cross_abi"):
        load_project(tmp_path / "strata.yaml")


def test_doctor_path_does_not_fall_back(tmp_path: Path):
    _write_config(tmp_path, compiler="/no/such/strata-cc")
    script = tmp_path / "bin" / "tool.sh"
    script.parent.mkdir()
    script.write_text("#!/bin/sh\necho tool-version\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    config = load_project(tmp_path / "strata.yaml")
    assert resolve_command(tmp_path, "/no/such/strata-cc") is None
    assert resolve_command(tmp_path, "this-binary-is-not-real") is None
    assert resolve_command(tmp_path, str(script)) == str(script)
    config["tools"]["compiler-warnings"]["command"] = "/no/such/strata-cc"
    config["tools"]["lizard"]["command"] = str(script)
    probes = {probe.tool_id: probe for probe in probe_tools(config)}
    assert probes["compiler-warnings"].status == "missing"
    assert probes["lizard"].status == "ready"
    assert "tool-version" in probes["lizard"].version
    config["tools"]["clang-tidy"]["command"] = ""
    probes = {probe.tool_id: probe for probe in probe_tools(config)}
    assert probes["clang-tidy"].status == "skipped"


def test_init_and_cli(tmp_path: Path):
    init_project(
        tmp_path,
        CATALOG,
        {"kernel"},
        ["static-check"],
        "/opt/gcc-arm/bin/arm-none-eabi-gcc",
        agents=["cursor"],
    )
    text = (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    assert "\n  qac:" not in text
    assert "/opt/gcc-arm/bin/arm-none-eabi-gcc" in text
    assert "enabled: true" in text
    loaded = yaml.safe_load(text)
    assert loaded["profiles"]["kernel"]["enabled"] is True
    assert loaded["profiles"]["bsp-driver"]["enabled"] is False
    assert loaded["tools"]["compiler-warnings"]["command"].endswith("arm-none-eabi-gcc")
    assert "checkpatch" in loaded["tools"]
    assert "ctest" not in loaded["tools"]
    assert loaded["tools"]["compiler-warnings"]["command"] != "cc"
    code = main(
        [
            "--config",
            str(tmp_path / "strata.yaml"),
            "apply",
        ]
    )
    assert code == 0
    assert (tmp_path / ".cursor" / "rules" / "strata-kernel.mdc").is_file()
    assert main(["--config", str(tmp_path / "strata.yaml"), "apply"]) == 0
    assert main(["--config", str(tmp_path / "strata.yaml"), "check"]) == 0
    assert main(["--config", str(tmp_path / "strata.yaml"), "doctor"]) == 0
    explained = main(["--config", str(tmp_path / "strata.yaml"), "explain", "drivers/foo.c"])
    assert explained == 0


def test_rules_flag_does_not_prompt(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("builtins.input", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("prompted")))
    assert main(["init", "--rules", "middleware-cxx"]) == 0
    data = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert data["profiles"]["middleware-cxx"]["enabled"] is True
    assert data["profiles"]["kernel"]["enabled"] is False
    assert data["skills"] == []
    assert data["tools"] == {}
    assert main(["init", "--skills", "static-check", "--compiler", "/opt/cc"]) == 0
    with_skill = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert with_skill["profiles"]["middleware-cxx"]["enabled"] is True
    assert with_skill["skills"] == ["static-check"]
    assert with_skill["tools"]["compiler-warnings"]["command"] == "/opt/cc"
    text = (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    text = text.replace('"**/*ara*/**"', '"custom/ara/**"', 1)
    (tmp_path / "strata.yaml").write_text(text, encoding="utf-8")
    assert main(["init", "--rules", "kernel"]) == 0
    updated = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert updated["profiles"]["kernel"]["enabled"] is True
    assert updated["profiles"]["middleware-cxx"]["enabled"] is False
    assert "custom/ara/**" in updated["profiles"]["middleware-cxx"]["include"]
    assert updated["skills"] == ["static-check"]
    assert updated["tools"]["compiler-warnings"]["command"] == "/opt/cc"
    assert "checkpatch" in updated["tools"]
    assert main(["init", "--rules", "middleware-cxx"]) == 0
    dropped = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert "checkpatch" not in dropped["tools"]
    assert dropped["tools"]["compiler-warnings"]["command"] == "/opt/cc"
    assert main(["init", "--rules", "reset"]) == 0
    cleared = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert all(item["enabled"] is False for item in cleared["profiles"].values())
    assert "custom/ara/**" in cleared["profiles"]["middleware-cxx"]["include"]
    assert cleared["skills"] == ["static-check"]
    assert main(["init", "--skills", "reset"]) == 0
    emptied = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert emptied["skills"] == []
    assert emptied["tools"] == {}
    assert main(["init", "--rules", "reset,kernel"]) == 1
    assert main(["init", "--reset"]) == 0
    fresh = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert fresh["skills"] == []
    assert fresh["tools"] == {}
    assert "custom/ara/**" not in fresh["profiles"]["middleware-cxx"]["include"]
    assert main(["init"]) == 1


def test_apply_lists_paths_and_shell_completion(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["init", "--non-interactive", "--agents", "cursor", "--rules", "middleware-cxx"]) == 0
    capsys.readouterr()
    assert main(["apply"]) == 0
    report = capsys.readouterr().out
    assert "wrote 2 files for cursor:" in report
    assert ".cursor/rules/strata-baseline.mdc" in report
    assert ".cursor/rules/strata-middleware-cxx.mdc" in report
    assert "strata-manifest.json" not in report
    assert "strata-tools.json" not in report
    assert "not written: root AGENTS.md, Codex nested AGENTS.md, Claude files, OpenCode files, skill files." in report
    assert main(["complete", "1", "strata", ""]) == 0
    commands = capsys.readouterr().out.split()
    assert "apply" in commands
    assert "init" in commands
    assert main(["complete", "3", "strata", "init", "--agents", ""]) == 0
    agents = capsys.readouterr().out.split()
    assert "cursor" in agents
    assert "codex" in agents
    script = main(["completion", "bash"])
    assert script == 0
    assert "complete -F _strata_complete strata" in capsys.readouterr().out


def test_ls_lists_project_when_agents_is_missing(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["init", "--non-interactive", "--rules", "middleware-cxx"]) == 0
    data = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    del data["agents"]
    (tmp_path / "strata.yaml").write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    capsys.readouterr()
    assert main(["ls"]) == 0
    listed = capsys.readouterr()
    assert "missing agents. Supported: cursor, codex, claude, opencode" in listed.err
    assert "on  middleware-cxx" in listed.out
    assert "off cursor" in listed.out
    assert main(["apply"]) == 1
    assert "missing agents" in capsys.readouterr().err


def test_init_defaults_off_and_each_side_opens_alone(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["ls"]) == 0
    listed = capsys.readouterr().out
    assert "You do not install the .md files one by one." in listed
    assert "Always, every file:" in listed
    assert "layering" in listed
    assert "calls go downward only" in listed
    assert "not-run is not a pass" in listed
    assert "kernel-c" in listed
    assert "misra-posture" in listed
    assert "off kernel" in listed
    assert "off static-check" in listed
    assert main(["init", "--non-interactive"]) == 0
    assert main(["init", "--non-interactive"]) == 1
    data = yaml.safe_load((tmp_path / "strata.yaml").read_text(encoding="utf-8"))
    assert data["skills"] == []
    assert data["tools"] == {}
    assert "command: cc" not in (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    assert all(item["enabled"] is False for item in data["profiles"].values())
    assert load_project(tmp_path / "strata.yaml")["tools"] == {}
    assert data["agents"] == []
    assert "Supported: cursor, codex, claude, opencode." in (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    assert main(["apply"]) == 1
    rules_only = tmp_path / "rules"
    skills_only = tmp_path / "skills"
    rules_only.mkdir()
    skills_only.mkdir()
    assert main(["init", "--non-interactive", "--target", str(rules_only), "--rules", "kernel"]) == 0
    rules = yaml.safe_load((rules_only / "strata.yaml").read_text(encoding="utf-8"))
    assert rules["profiles"]["kernel"]["enabled"] is True
    assert rules["profiles"]["autosar-classic"]["enabled"] is False
    assert rules["skills"] == []
    assert rules["tools"] == {}
    assert load_project(rules_only / "strata.yaml")["tools"] == {}
    assert main(
        ["init", "--non-interactive", "--target", str(skills_only), "--skills", "static-check"]
    ) == 0
    skills = yaml.safe_load((skills_only / "strata.yaml").read_text(encoding="utf-8"))
    assert skills["skills"] == ["static-check"]
    assert all(item["enabled"] is False for item in skills["profiles"].values())
    assert skills["tools"]["compiler-warnings"]["command"] == ""
    assert "checkpatch" not in skills["tools"]
    assert "ctest" not in skills["tools"]
    both = tmp_path / "both"
    both.mkdir()
    assert main(
        [
            "init",
            "--non-interactive",
            "--target",
            str(both),
            "--rules",
            "kernel",
            "--skills",
            "static-check,dynamic-check",
        ]
    ) == 0
    opened = yaml.safe_load((both / "strata.yaml").read_text(encoding="utf-8"))
    assert "checkpatch" in opened["tools"]
    assert "ctest" in opened["tools"]
    assert opened["tools"]["compiler-warnings"]["command"] == ""


def test_demo_tree_is_in_sync():
    config = load_project(ROOT / "examples" / "demo-tree" / "strata.yaml")
    assert check_project(config) == []
    files = project_files(config)
    assert ".cursor/rules/strata-kernel.mdc" in files
    assert "kernel -> drivers/AGENTS.md" in explain_path(config, "drivers/foo.c")


def test_required_for_unknown_profile(tmp_path: Path):
    _write_config(tmp_path)
    text = (tmp_path / "strata.yaml").read_text(encoding="utf-8")
    text = text.replace("required_for: []", 'required_for: ["nope"]', 1)
    (tmp_path / "strata.yaml").write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="unknown profile"):
        load_project(tmp_path / "strata.yaml")


@pytest.mark.skipif(os.name == "nt", reason="posix executable bit")
def test_relative_script_without_exec_bit_is_present(tmp_path: Path):
    script = tmp_path / "scripts" / "checkpatch.pl"
    script.parent.mkdir()
    script.write_text("# perl\n", encoding="utf-8")
    assert resolve_command(tmp_path, "scripts/checkpatch.pl") == str(script)
