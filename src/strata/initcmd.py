"""Write a commented strata.yaml. Tool commands are empty when the binary is absent."""

from __future__ import annotations

from pathlib import Path

from strata.doctor import resolve_command
from strata.load import SUPPORTED_AGENTS, ConfigError, load_catalog, read_yaml

STATIC_TOOLS = (
    "compiler-warnings",
    "clang-format",
    "clang-tidy",
    "cppcheck",
    "lizard",
)
KERNEL_TOOLS = ("checkpatch",)
DYNAMIC_TOOLS = ("ctest",)


def tools_for(skills: list[str], enable: set[str]) -> list[str]:
    """Tools are written only for a skill that runs them."""
    chosen: list[str] = []
    if "static-check" in skills:
        chosen.extend(STATIC_TOOLS)
        if "kernel" in enable:
            chosen.extend(KERNEL_TOOLS)
    if "dynamic-check" in skills:
        chosen.extend(DYNAMIC_TOOLS)
    return chosen


def init_project(
    target: Path,
    catalog_root: Path,
    enable: set[str] | None,
    skills: list[str] | None,
    compiler: str | None,
    include_overrides: dict[str, list[str]] | None = None,
    *,
    agents: list[str] | None = None,
    reset: bool = False,
) -> Path:
    """Create strata.yaml, or patch one side of an existing file.

    enable, skills, or agents None keeps that side. reset writes groups and skills off and clears tools.
    """
    catalog = load_catalog(catalog_root.resolve())
    destination = target / "strata.yaml"
    existing = read_yaml(destination) if destination.exists() else None
    if reset:
        enable = set()
        skills = []
        compiler = None
    if existing is None:
        enable = set() if enable is None else enable
        skills = [] if skills is None else skills
        agents = [] if agents is None else agents
    else:
        if enable is None:
            enable = _enabled_ids(existing)
        if skills is None:
            skills = _skill_ids(existing)
        if agents is None:
            agents = _agent_ids(existing)
    unknown_agents = [item for item in agents if item not in SUPPORTED_AGENTS]
    if unknown_agents:
        supported = ", ".join(SUPPORTED_AGENTS)
        raise ConfigError([f"unknown agent {', '.join(unknown_agents)}. Supported: {supported}"])
    unknown = sorted(enable - set(catalog["profiles"]))
    if unknown:
        raise ConfigError([f"unknown profile {', '.join(unknown)}"])
    missing_skills = [skill for skill in skills if skill not in catalog["skills"]]
    if missing_skills:
        raise ConfigError([f"unknown skill {', '.join(missing_skills)}"])
    prior = None if existing is None or reset else existing
    text = render_yaml(
        catalog_root.resolve(),
        target.resolve(),
        catalog,
        enable,
        skills,
        compiler,
        include_overrides or {},
        prior,
        catalog_source=existing,
        agents=agents,
    )
    destination.write_text(text, encoding="utf-8", newline="\n")
    return destination


def render_yaml(
    catalog_root: Path,
    target: Path,
    catalog: dict,
    enable: set[str],
    skills: list[str],
    compiler: str | None,
    include_overrides: dict[str, list[str]],
    prior: dict | None = None,
    catalog_source: dict | None = None,
    agents: list[str] | None = None,
) -> str:
    catalog_field, version = _catalog_fields(
        catalog_root, target, catalog, catalog_source if catalog_source is not None else prior
    )
    if prior is None:
        tool_plan = {tool_id: None for tool_id in tools_for(skills, enable)}
    else:
        tool_plan = _kept_tools(prior.get("tools") or {}, catalog, skills, enable)
    lines = [
        "# Strata project configuration. Edit this file, then run: strata apply",
        "# This file stays on this machine. apply adds strata.yaml to .gitignore.",
        "# Generated agent files are derived from it. Do not hand-edit those files.",
        f"catalog: {yaml_string(catalog_field)}",
        f"catalog_version: {yaml_string(version)}",
        "# agents: who reads the generated files. apply writes only these names.",
        "# Supported: cursor, codex, claude, opencode.",
        "#   cursor   -> .cursor/rules/strata-*.mdc and .cursor/skills/<id>/",
        "#   codex    -> AGENTS.md, one nested AGENTS.md at each source root, and .agents/skills/<id>/",
        "#   claude   -> CLAUDE.md, .claude/rules/strata-<profile>.md, and .claude/skills/<id>/",
        "#   opencode -> .agents/generated/strata-<profile>.md, opencode.json, and .agents/skills/<id>/",
        "# A skill directory is written only for an agent that is on, and only when that skill is on.",
        "# Cursor's project scan that actually loads is .cursor/skills. ~/.cursor/skills is personal and is not written.",
        "# build/, build-*/, and CMakeFiles/ are never written.",
        "# An empty list makes apply stop.",
    ]
    if agents:
        lines.append("agents:")
        for name in agents:
            lines.append(f"  - {name}")
    else:
        lines.append("agents: []")
    lines.append("profiles:")
    prior_profiles = {}
    if prior is not None and isinstance(prior.get("profiles"), dict):
        prior_profiles = prior["profiles"]
    for profile_id, spec in catalog["profiles"].items():
        previous = prior_profiles.get(profile_id)
        previous = previous if isinstance(previous, dict) else {}
        include = include_overrides.get(profile_id) or _string_list(previous.get("include")) or list(spec["include"])
        exclude = _string_list(previous.get("exclude"))
        if exclude is None:
            exclude = []
        languages = _string_list(previous.get("languages"))
        if languages is None:
            languages = list(spec.get("languages") or [])
        lines.append(f"  {profile_id}:")
        lines.append(f"    enabled: {'true' if profile_id in enable else 'false'}")
        lines.append("    include:")
        for pattern in include:
            lines.append(f"      - {yaml_string(pattern)}")
        if exclude:
            lines.append("    exclude:")
            for pattern in exclude:
                lines.append(f"      - {yaml_string(pattern)}")
        else:
            lines.append("    exclude: []")
        lines.append(f"    languages: [{', '.join(languages)}]")
        if "exceptions_cross_abi" in spec or "exceptions_cross_abi" in previous:
            if "exceptions_cross_abi" in previous:
                value = "true" if previous["exceptions_cross_abi"] else "false"
            else:
                value = "true" if spec["exceptions_cross_abi"] else "false"
            lines.append(f"    exceptions_cross_abi: {value}")
    if skills:
        lines.append("skills:")
        for skill_id in skills:
            lines.append(f"  - {skill_id}")
    else:
        lines.append("skills: []")
    if not tool_plan:
        lines.append("# Tools stay empty until static-check or dynamic-check is enabled.")
        lines.append("tools: {}")
    else:
        lines.append("tools:")
        lines.append("  # command is a bare name on PATH, or a full path. Empty skips the tool.")
        lines.append("  # A missing full path is not replaced with another binary.")
        lines.append("  # compiler-warnings stays empty unless --compiler was passed.")
        for tool_id, previous in tool_plan.items():
            spec = catalog["tools"].get(tool_id) or {}
            command, comment, args, required = _tool_fields(target, tool_id, spec, compiler, previous)
            lines.append(f"  {tool_id}:")
            if comment:
                lines.append(f"    # {comment}")
            lines.append(f"    command: {yaml_string(command)}")
            if args:
                rendered = ", ".join(yaml_string(str(arg)) for arg in args)
                lines.append(f"    args: [{rendered}]")
            else:
                lines.append("    args: []")
            if required:
                rendered = ", ".join(yaml_string(str(arg)) for arg in required)
                lines.append(f"    required_for: [{rendered}]")
            else:
                lines.append("    required_for: []")
        if "static-check" in skills:
            lines.append("  # Commercial tools stay out of this file until you add a command, for example:")
            lines.append("  # qac:")
            lines.append("  #   command: qacli")
            lines.append('  #   args: ["analyze"]')
    lines.append("")
    return "\n".join(lines)


def _catalog_fields(catalog_root: Path, target: Path, catalog: dict, prior: dict | None) -> tuple[str, str]:
    if prior is not None and isinstance(prior.get("catalog"), str) and prior["catalog"].strip():
        field = prior["catalog"]
    else:
        try:
            field = catalog_root.relative_to(target).as_posix() or "."
        except ValueError:
            field = catalog_root.as_posix()
    if prior is not None and isinstance(prior.get("catalog_version"), str) and prior["catalog_version"].strip():
        version = prior["catalog_version"]
    else:
        version = str(catalog["version"])
    return field, version


def _agent_ids(existing: dict) -> list[str]:
    agents = existing.get("agents")
    if agents is None:
        return []
    if not isinstance(agents, list) or not all(isinstance(item, str) for item in agents):
        supported = ", ".join(SUPPORTED_AGENTS)
        raise ConfigError([f"agents must be a list of names. Supported: {supported}"])
    return list(agents)


def _enabled_ids(existing: dict) -> set[str]:
    profiles = existing.get("profiles")
    if not isinstance(profiles, dict):
        raise ConfigError(["profiles must be a mapping"])
    enabled = set()
    for profile_id, overlay in profiles.items():
        if isinstance(overlay, dict) and overlay.get("enabled"):
            enabled.add(str(profile_id))
    return enabled


def _skill_ids(existing: dict) -> list[str]:
    skills = existing.get("skills")
    if skills is None:
        return []
    if not isinstance(skills, list) or not all(isinstance(item, str) for item in skills):
        raise ConfigError(["skills must be a list of ids"])
    return list(skills)


def _string_list(value: object) -> list[str] | None:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    return list(value)


def _kept_tools(existing: dict, catalog: dict, skills: list[str], enable: set[str]) -> dict[str, dict | None]:
    ordered = list(tools_for(skills, enable))
    owned = set(STATIC_TOOLS) | set(KERNEL_TOOLS) | set(DYNAMIC_TOOLS)
    for tool_id, overlay in existing.items():
        if tool_id in ordered or tool_id in owned:
            continue
        if _keep_extra(tool_id, overlay, catalog, skills):
            ordered.append(str(tool_id))
    kept: dict[str, dict | None] = {}
    for tool_id in ordered:
        overlay = existing.get(tool_id)
        kept[tool_id] = overlay if isinstance(overlay, dict) else None
    return kept


def _keep_extra(tool_id: str, overlay: object, catalog: dict, skills: list[str]) -> bool:
    base = catalog["tools"].get(tool_id) or {}
    tier = base.get("tier", "everyday")
    if isinstance(overlay, dict) and overlay.get("tier") in {"everyday", "compliance", "proof", "dynamic"}:
        tier = overlay["tier"]
    if tier == "dynamic":
        return "dynamic-check" in skills
    return "static-check" in skills


def _tool_fields(
    target: Path,
    tool_id: str,
    spec: dict,
    compiler: str | None,
    previous: dict | None,
) -> tuple[str, str, list[str], list[str]]:
    args = _string_list(spec.get("args")) or []
    required: list[str] = []
    if previous is not None and "command" in previous:
        command = str(previous["command"])
        comment = ""
        if _string_list(previous.get("args")) is not None and "args" in previous:
            args = _string_list(previous.get("args")) or []
        if _string_list(previous.get("required_for")) is not None and "required_for" in previous:
            required = _string_list(previous.get("required_for")) or []
        if tool_id == "compiler-warnings" and compiler:
            command = compiler
            comment = ""
        elif tool_id == "compiler-warnings" and not command:
            comment = "unset; pass --compiler with a bare name or a full path"
        return command, comment, args, required
    command, comment = _tool_command(target, tool_id, spec, compiler)
    return command, comment, args, []


def _tool_command(target: Path, tool_id: str, spec: dict, compiler: str | None) -> tuple[str, str]:
    if tool_id == "compiler-warnings":
        if compiler:
            return compiler, ""
        return "", "unset; pass --compiler with a bare name or a full path"
    catalog_command = str(spec.get("command", "")).strip()
    if not catalog_command:
        return "", ""
    if resolve_command(target, catalog_command):
        return catalog_command, ""
    return "", f"not found ({catalog_command}); set a bare name or a full path to enable"


def yaml_string(value: str) -> str:
    if value == "":
        return '""'
    if any(char in value for char in ':{}[]#&*!|>%@`\'",') or value.strip() != value:
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return value
