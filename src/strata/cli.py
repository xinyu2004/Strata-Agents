"""Command line for init, apply, explain, doctor, and check."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from strata.apply import apply_project, check_project
from strata.doctor import format_probes, probe_tools
from strata.explain import explain_path
from strata.find import find_catalog
from strata.initcmd import init_project
from strata.listing import format_listing
from strata.load import SUPPORTED_AGENTS, ConfigError, load_catalog, load_project, read_yaml

_USAGE = """
everyday:
  strata ls
  strata init
  strata apply

each flag rewrites only that side of an existing strata.yaml:
  strata init --rules middleware-cxx
  strata init --skills static-check
  strata init --rules reset
  strata init --skills reset
  strata init --agents cursor
  strata init --reset

inspect, not used by the agent:
  strata explain drivers/foo.c
  strata doctor
  strata check
""".strip()


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["complete"]:
        return _run_complete(argv[1:])
    argv = _hoist_config(argv)
    parser = argparse.ArgumentParser(
        prog="strata",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Install grouped rules and skills for Cursor, OpenCode, Claude, and Codex.",
        epilog=_USAGE,
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="path to strata.yaml (default: ./strata.yaml)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    init_parser = sub.add_parser("init", help="write or update strata.yaml")
    init_parser.add_argument("--catalog", type=Path, default=None)
    init_parser.add_argument("--target", type=Path, default=Path("."))
    init_parser.add_argument("--non-interactive", action="store_true")
    init_parser.add_argument(
        "--rules",
        default="",
        help="replace rule groups: a comma-separated list, all, or reset. Omit to leave an existing file unchanged",
    )
    init_parser.add_argument(
        "--skills",
        default="",
        help="replace skills: a comma-separated list, all, or reset. Omit to leave an existing file unchanged",
    )
    init_parser.add_argument(
        "--agents",
        default="",
        help="who reads the files: cursor, codex, claude, opencode, all, or reset. Omit to leave an existing file unchanged",
    )
    init_parser.add_argument("--compiler", default=None, help="bare name or full compiler path")
    init_parser.add_argument(
        "--reset",
        action="store_true",
        help="turn every group off, clear skills and tools, and keep the catalog path",
    )

    ls_parser = sub.add_parser("ls", help="show always-on rules, profiles, and skills")
    ls_parser.add_argument("--catalog", type=Path, default=None)

    apply_parser = sub.add_parser("apply", help="write the agent files from strata.yaml")
    apply_parser.add_argument("--force", action="store_true")

    explain_parser = sub.add_parser("explain", help="inspect which rules cover one file")
    explain_parser.add_argument("path")

    sub.add_parser("doctor", help="inspect which tools this machine can run")
    sub.add_parser("check", help="inspect that generated files match strata.yaml")
    completion_parser = sub.add_parser("completion", help="print a shell completion script")
    completion_parser.add_argument("shell", choices=["bash"])

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            return _init(args)
        if args.command == "ls":
            return _ls(args)
        if args.command == "completion":
            sys.stdout.write(_bash_completion())
            return 0
        config_path = (args.config or Path("strata.yaml")).resolve()
        config = load_project(config_path)
        if args.command == "apply":
            written = apply_project(config, force=args.force)
            print(_apply_report(config, written))
            return 0
        if args.command == "explain":
            sys.stdout.write(explain_path(config, args.path))
            return 0
        if args.command == "doctor":
            sys.stdout.write(format_probes(probe_tools(config)))
            return 0
        if args.command == "check":
            problems = check_project(config)
            if problems:
                print("\n".join(problems), file=sys.stderr)
                return 1
            print("strata check: ok")
            return 0
    except ConfigError as exc:
        print(_paint(str(exc), "31"), file=sys.stderr)
        return 1
    return 2


def _hoist_config(argv: list[str] | None) -> list[str] | None:
    """Accept --config before or after the subcommand."""
    if argv is None or "--config" not in argv:
        return argv
    index = argv.index("--config")
    if index == 0:
        return argv
    if index + 1 >= len(argv):
        return ["--config", *argv[:index]]
    value = argv[index + 1]
    rest = argv[:index] + argv[index + 2 :]
    return ["--config", value, *rest]


def _init(args: argparse.Namespace) -> int:
    destination = args.target.resolve() / "strata.yaml"
    catalog_root = find_catalog(args.catalog)
    catalog = load_catalog(catalog_root)
    rules = _parse_names(args.rules, list(catalog["profiles"]), "rules")
    skills = _parse_names(args.skills, list(catalog["skills"]), "skills")
    agents = _parse_names(args.agents, list(SUPPORTED_AGENTS), "agents")
    if args.reset and (rules is not None or skills is not None or agents is not None or args.compiler):
        raise ConfigError(
            ["--reset replaces the whole file; omit --rules, --skills, --agents, and --compiler"]
        )
    if (
        destination.exists()
        and not args.reset
        and rules is None
        and skills is None
        and agents is None
        and not args.compiler
    ):
        print(_exists_message(destination), file=sys.stderr)
        return 1
    overrides: dict[str, list[str]] = {}
    if (
        not destination.exists()
        and not args.reset
        and rules is None
        and skills is None
        and agents is None
        and not args.non_interactive
    ):
        enable, chosen_skills, chosen_agents, overrides = _ask(catalog_root)
        compiler = args.compiler
        if compiler is None and "static-check" in chosen_skills:
            entered = input(
                "Compiler command (bare name or full path, empty leaves it unset): "
            ).strip()
            compiler = entered or None
        compiler = _compiler_for(compiler, chosen_skills)
        init_project(
            args.target.resolve(),
            catalog_root,
            enable,
            chosen_skills,
            compiler,
            include_overrides=overrides,
            agents=chosen_agents,
        )
    else:
        if args.reset or not destination.exists():
            enable_arg = set() if rules is None else set(rules)
            skills_arg = [] if skills is None else list(skills)
            agents_arg = [] if agents is None else list(agents)
            effective = [] if args.reset else skills_arg
        else:
            enable_arg = None if rules is None else set(rules)
            skills_arg = None if skills is None else list(skills)
            agents_arg = None if agents is None else list(agents)
            effective = skills_arg if skills_arg is not None else _file_skills(destination)
        compiler = _compiler_for(args.compiler, effective)
        init_project(
            args.target.resolve(),
            catalog_root,
            enable_arg,
            skills_arg,
            compiler,
            include_overrides=overrides,
            agents=agents_arg,
            reset=args.reset,
        )
    print(f"wrote {destination}")
    return 0


def _exists_message(destination: Path) -> str:
    return "\n".join(
        [
            f"{destination} already exists.",
            "Change groups: strata init --rules middleware-cxx",
            "Change skills: strata init --skills static-check",
            "Choose agents: strata init --agents cursor",
            "Supported agents: cursor, codex, claude, opencode",
            "Clear one side: strata init --rules reset",
            "Start over: strata init --reset",
        ]
    )


def _file_skills(path: Path) -> list[str]:
    if not path.is_file():
        return []
    data = read_yaml(path)
    skills = data.get("skills") if isinstance(data, dict) else None
    if not isinstance(skills, list):
        return []
    return [str(item) for item in skills if isinstance(item, str)]


def _parse_names(raw: str, known: list[str], label: str) -> list[str] | None:
    text = raw.strip()
    if not text:
        return None
    parts = [item.strip() for item in text.split(",") if item.strip()]
    if not parts:
        return None
    if "reset" in parts:
        if parts != ["reset"]:
            raise ConfigError([f"--{label} reset cannot be combined with other names"])
        return []
    if "all" in parts:
        if parts != ["all"]:
            raise ConfigError([f"--{label} all cannot be combined with other names"])
        return list(known)
    unknown = [item for item in parts if item not in set(known)]
    if unknown:
        kind = {"rules": "profile", "skills": "skill", "agents": "agent"}.get(label, label)
        supported = f" Supported: {', '.join(known)}." if label == "agents" else ""
        raise ConfigError([f"unknown {kind} {', '.join(unknown)}.{supported}"])
    return parts


def _ls(args: argparse.Namespace) -> int:
    config_path = args.config or Path("strata.yaml")
    if args.catalog is None and config_path.is_file():
        path = config_path.resolve()
        raw = read_yaml(path)
        project = load_project(path, require_agents=False)
        if "agents" not in raw:
            supported = ", ".join(SUPPORTED_AGENTS)
            print(
                _paint(f"{path.name}: missing agents. Supported: {supported}", "33"),
                file=sys.stderr,
            )
        elif not project["agents"]:
            print(_paint(f"{path.name}: agents is empty. apply will not write files.", "33"), file=sys.stderr)
        sys.stdout.write(format_listing(project["catalog"], project))
        return 0
    catalog = load_catalog(find_catalog(args.catalog))
    sys.stdout.write(format_listing(catalog))
    return 0


def _apply_report(config: dict, written: list[str]) -> str:
    agents = ", ".join(config["agents"])
    lines = [f"wrote {len(written)} files for {agents}:"]
    lines.extend(f"  {rel}" for rel in written)
    skipped = []
    selected = set(config["agents"])
    if not selected & {"codex", "claude"}:
        skipped.append("root AGENTS.md")
    if "codex" not in selected:
        skipped.append("Codex nested AGENTS.md")
    if "claude" not in selected:
        skipped.append("Claude files")
    if "opencode" not in selected:
        skipped.append("OpenCode files")
    if not config["skills"]:
        skipped.append("skill files")
    if skipped:
        lines.append("not written: " + ", ".join(skipped) + ".")
    return "\n".join(lines)


def _run_complete(argv: list[str]) -> int:
    if not argv:
        return 0
    try:
        cword = int(argv[0])
    except ValueError:
        return 0
    words = argv[1:]
    for item in _completion_values(cword, words):
        print(item)
    return 0


def _completion_values(cword: int, words: list[str]) -> list[str]:
    commands = ["ls", "init", "apply", "explain", "doctor", "check", "completion"]
    if cword <= 0:
        return []
    current = words[cword] if cword < len(words) else ""
    if cword == 1:
        return _starting(commands + ["--config", "--help"], current)
    command = words[1]
    previous = words[cword - 1] if cword >= 1 else ""
    if previous in {"--agents"}:
        return _comma_values(current, list(SUPPORTED_AGENTS))
    if previous in {"--rules", "--skills"}:
        return _comma_values(current, _catalog_ids(previous))
    if previous in {"--shell"} or command == "completion":
        return _starting(["bash"], current)
    flags = ["--config", "--help"]
    if command == "init":
        flags += [
            "--catalog",
            "--target",
            "--non-interactive",
            "--rules",
            "--skills",
            "--agents",
            "--compiler",
            "--reset",
        ]
    elif command == "apply":
        flags += ["--force"]
    elif command == "ls":
        flags += ["--catalog"]
    if current.startswith("-") or not current:
        return _starting(flags, current)
    return []


def _catalog_ids(flag: str) -> list[str]:
    try:
        catalog = load_catalog(find_catalog(None))
    except ConfigError:
        return []
    if flag == "--skills":
        return list(catalog["skills"])
    return list(catalog["profiles"])


def _comma_values(current: str, options: list[str]) -> list[str]:
    if "," not in current:
        return _starting([*options, "all", "reset"], current)
    prefix, _, partial = current.rpartition(",")
    chosen = set(prefix.split(","))
    return [
        f"{prefix},{item}"
        for item in options
        if item not in chosen and item.startswith(partial)
    ]


def _starting(options: list[str], prefix: str) -> list[str]:
    return [item for item in options if item.startswith(prefix)]


def _bash_completion() -> str:
    return """\
# Source this file, or add to ~/.bashrc:
#   eval "$(strata completion bash)"
_strata_complete() {
  local cur prev
  cur="${COMP_WORDS[COMP_CWORD]}"
  prev="${COMP_WORDS[COMP_CWORD-1]}"
  if [[ "$prev" == --config || "$prev" == --catalog || "$prev" == --target || "$prev" == --compiler ]]; then
    COMPREPLY=( $(compgen -f -- "$cur") )
    return 0
  fi
  if [[ ${COMP_CWORD} -ge 2 && ${COMP_WORDS[1]} == explain && ${cur} != -* ]]; then
    COMPREPLY=( $(compgen -f -- "$cur") )
    return 0
  fi
  local out
  out="$(strata complete "$COMP_CWORD" "${COMP_WORDS[@]}" 2>/dev/null)" || return 0
  local IFS=$'\\n'
  COMPREPLY=( $(compgen -W "$out" -- "$cur") )
}
complete -F _strata_complete strata
"""


def _paint(text: str, code: str) -> str:
    if not sys.stderr.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


def _compiler_for(compiler: str | None, skills: list[str]) -> str | None:
    if compiler and "static-check" not in skills:
        print("compiler ignored: static-check is off", file=sys.stderr)
        return None
    return compiler


def _ask(catalog_root: Path) -> tuple[set[str], list[str], list[str], dict[str, list[str]]]:
    catalog = load_catalog(catalog_root)
    enable, overrides = _ask_profiles(catalog)
    skills = _ask_skills(catalog)
    agents = _ask_agents()
    return enable, skills, agents, overrides


def _ask_profiles(catalog: dict) -> tuple[set[str], dict[str, list[str]]]:
    if not _yes("Turn on rules? [y/N] ", default=False):
        return set(), {}
    if _yes("Turn on every rule group? [y/N] ", default=False):
        return set(catalog["profiles"]), {}
    enable: set[str] = set()
    overrides: dict[str, list[str]] = {}
    for profile_id, spec in catalog["profiles"].items():
        places = ", ".join(spec["include"])
        if not _yes(f"Turn on {profile_id} ({places})? [y/N] ", default=False):
            continue
        enable.add(profile_id)
        custom = input("include globs, comma-separated, empty keeps the default: ").strip()
        if custom:
            overrides[profile_id] = [item.strip() for item in custom.split(",") if item.strip()]
    return enable, overrides


def _ask_agents() -> list[str]:
    print("Supported agents: cursor, codex, claude, opencode")
    chosen = []
    for name in SUPPORTED_AGENTS:
        if _yes(f"Write files for {name}? [y/N] ", default=False):
            chosen.append(name)
    return chosen


def _ask_skills(catalog: dict) -> list[str]:
    if not _yes("Turn on skills? [y/N] ", default=False):
        return []
    if _yes("Turn on every skill? [y/N] ", default=False):
        return list(catalog["skills"])
    chosen = []
    for skill_id in catalog["skills"]:
        if _yes(f"Turn on {skill_id}? [y/N] ", default=False):
            chosen.append(skill_id)
    return chosen


def _yes(prompt: str, default: bool) -> bool:
    answer = input(prompt).strip().lower()
    if not answer:
        return default
    return answer in {"y", "yes"}
