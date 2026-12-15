"""Load and resolve catalog plus strata.yaml."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

LANG_EXTS = {
    "c": (".c", ".h"),
    "cpp": (".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx"),
}
# apply writes a file only for a name in this list.
SUPPORTED_AGENTS = ("cursor", "codex", "claude", "opencode")
TIERS = ("everyday", "compliance", "proof", "dynamic")
MARKER = "strata-generated"


class ConfigError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


def read_yaml(path: Path) -> Any:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError([f"{path}: {exc}"]) from exc
    if not isinstance(data, dict):
        raise ConfigError([f"{path}: expected a mapping"])
    return data


def load_catalog(catalog_root: Path) -> dict[str, Any]:
    path = catalog_root / "catalog.yaml"
    if not path.is_file():
        raise ConfigError([f"catalog not found: {path}"])
    data = read_yaml(path)
    errors: list[str] = []
    version = data.get("version")
    if not isinstance(version, str) or not version:
        errors.append("catalog version is missing")
    rules = data.get("rules") or {}
    profiles = data.get("profiles") or {}
    skills = data.get("skills") or {}
    tools = data.get("tools") or {}
    if not isinstance(rules, dict) or not rules:
        errors.append("catalog rules are missing")
    if not isinstance(profiles, dict):
        errors.append("catalog profiles are missing")
    for rule_id, spec in rules.items():
        rel = spec.get("path") if isinstance(spec, dict) else None
        scope = spec.get("scope") if isinstance(spec, dict) else None
        if not rel or scope not in ("always", "profile"):
            errors.append(f"rule {rule_id} needs path and scope")
            continue
        file_path = catalog_root / rel
        if not file_path.is_file():
            errors.append(f"rule {rule_id} file missing: {rel}")
            continue
        spec["text"] = file_path.read_text(encoding="utf-8").strip() + "\n"
    for skill_id, rel in skills.items():
        skill_md = catalog_root / rel / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"skill {skill_id} missing SKILL.md")
            continue
        name = _skill_name(skill_md)
        if name != skill_id:
            errors.append(f"skill {skill_id} frontmatter name is {name!r}")
    for tool_id, spec in tools.items():
        if not isinstance(spec, dict) or "command" not in spec:
            errors.append(f"tool {tool_id} needs command")
            continue
        tier = spec.get("tier", "everyday")
        if tier not in TIERS:
            errors.append(f"tool {tool_id} has unknown tier {tier}")
    if errors:
        raise ConfigError(errors)
    data["root"] = catalog_root
    return data


def load_project(strata_yaml: Path, *, require_agents: bool = True) -> dict[str, Any]:
    raw = read_yaml(strata_yaml)
    errors: list[str] = []
    agents_missing = "agents" not in raw
    for key in ("catalog", "catalog_version", "agents", "profiles", "skills", "tools"):
        if key == "agents" and agents_missing and not require_agents:
            continue
        if key not in raw:
            supported = ", ".join(SUPPORTED_AGENTS)
            if key == "agents":
                errors.append(f"{strata_yaml.name}: missing agents. Supported: {supported}")
            else:
                errors.append(f"{strata_yaml.name}: missing {key}")
    if errors:
        raise ConfigError(errors)
    catalog_root = (strata_yaml.parent / str(raw["catalog"])).resolve()
    catalog = load_catalog(catalog_root)
    if raw["catalog_version"] != catalog["version"]:
        raise ConfigError(
            [
                f"catalog_version {raw['catalog_version']} does not match "
                f"catalog {catalog['version']}"
            ]
        )
    if agents_missing and not require_agents:
        agents: list[str] = []
    else:
        agents = _resolve_agents(raw.get("agents"), errors)
    profiles = _resolve_profiles(raw.get("profiles") or {}, catalog, errors)
    skills = _resolve_skills(raw.get("skills") or [], catalog, errors)
    tools = _resolve_tools(raw.get("tools") or {}, catalog, profiles, errors)
    if errors:
        raise ConfigError(errors)
    return {
        "root": strata_yaml.parent.resolve(),
        "strata_yaml": strata_yaml.resolve(),
        "catalog": catalog,
        "catalog_version": catalog["version"],
        "agents": agents,
        "profiles": profiles,
        "skills": skills,
        "tools": tools,
    }


def _resolve_agents(user: Any, errors: list[str]) -> list[str]:
    supported = ", ".join(SUPPORTED_AGENTS)
    if not isinstance(user, list) or not all(isinstance(item, str) for item in user):
        errors.append(f"agents must be a list of names. Supported: {supported}")
        return []
    unknown = [item for item in user if item not in SUPPORTED_AGENTS]
    if unknown:
        errors.append(f"unknown agent {', '.join(unknown)}. Supported: {supported}")
    chosen: list[str] = []
    for item in user:
        if item in SUPPORTED_AGENTS and item not in chosen:
            chosen.append(item)
    return chosen


def _resolve_profiles(
    user: dict[str, Any], catalog: dict[str, Any], errors: list[str]
) -> dict[str, Any]:
    if not isinstance(user, dict):
        errors.append("profiles must be a mapping")
        return {}
    resolved: dict[str, Any] = {}
    for profile_id, overlay in user.items():
        base = catalog["profiles"].get(profile_id)
        if base is None:
            errors.append(f"unknown profile {profile_id}")
            continue
        if not isinstance(overlay, dict) or "enabled" not in overlay:
            errors.append(f"profile {profile_id} needs enabled")
            continue
        item = {
            "enabled": bool(overlay["enabled"]),
            "include": list(overlay.get("include", base.get("include") or [])),
            "exclude": list(overlay.get("exclude", base.get("exclude") or [])),
            "languages": list(overlay.get("languages", base.get("languages") or [])),
            "rules": list(overlay.get("rules", base.get("rules") or [])),
            "exceptions_cross_abi": overlay.get(
                "exceptions_cross_abi", base.get("exceptions_cross_abi", False)
            ),
        }
        if "exceptions_cross_abi" in overlay and profile_id != "middleware-cxx":
            errors.append(f"{profile_id} does not use exceptions_cross_abi")
        for language in item["languages"]:
            if language not in LANG_EXTS:
                errors.append(f"{profile_id} has unknown language {language}")
        if item["enabled"] and not item["include"]:
            errors.append(f"{profile_id} is enabled but include is empty")
        for rule_id in item["rules"]:
            spec = catalog["rules"].get(rule_id)
            if spec is None:
                errors.append(f"{profile_id} references unknown rule {rule_id}")
            elif spec.get("scope") == "always":
                errors.append(f"{profile_id} cannot list always rule {rule_id}")
        resolved[profile_id] = item
    return resolved


def _resolve_skills(
    user: list[Any], catalog: dict[str, Any], errors: list[str]
) -> list[str]:
    if not isinstance(user, list) or not all(isinstance(item, str) for item in user):
        errors.append("skills must be a list of ids")
        return []
    for skill_id in user:
        if skill_id not in catalog["skills"]:
            errors.append(f"unknown skill {skill_id}")
    return list(user)


def _resolve_tools(
    user: dict[str, Any],
    catalog: dict[str, Any],
    profiles: dict[str, Any],
    errors: list[str],
) -> dict[str, Any]:
    if not isinstance(user, dict):
        errors.append("tools must be a mapping")
        return {}
    known = set(catalog["profiles"])
    merged: dict[str, Any] = {}
    for tool_id, overlay in user.items():
        base = catalog["tools"].get(tool_id)
        if base is None:
            errors.append(f"unknown tool {tool_id}")
            continue
        if not isinstance(overlay, dict) or "command" not in overlay:
            errors.append(f"tool {tool_id} needs command")
            continue
        item = {
            "command": str(overlay["command"]),
            "args": [str(arg) for arg in base.get("args") or []],
            "required_for": [str(arg) for arg in base.get("required_for") or []],
            "tier": base.get("tier", "everyday"),
        }
        if "args" in overlay:
            if not isinstance(overlay["args"], list):
                errors.append(f"tool {tool_id} args must be a list")
            else:
                item["args"] = [str(arg) for arg in overlay["args"]]
        if "required_for" in overlay:
            if not isinstance(overlay["required_for"], list):
                errors.append(f"tool {tool_id} required_for must be a list")
            else:
                item["required_for"] = [str(arg) for arg in overlay["required_for"]]
        if "tier" in overlay:
            if overlay["tier"] not in TIERS:
                errors.append(f"tool {tool_id} has unknown tier {overlay['tier']}")
            else:
                item["tier"] = overlay["tier"]
        for profile_id in item["required_for"]:
            if profile_id not in known:
                errors.append(f"tool {tool_id} required_for unknown profile {profile_id}")
        merged[tool_id] = item
    return merged


def _skill_name(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    block = yaml.safe_load(text[3:end])
    if not isinstance(block, dict):
        return None
    name = block.get("name")
    return name if isinstance(name, str) else None


def always_rules(catalog: dict[str, Any]) -> list[tuple[str, str]]:
    return [
        (rule_id, spec["text"])
        for rule_id, spec in catalog["rules"].items()
        if spec.get("scope") == "always"
    ]


def rule_text(catalog: dict[str, Any], rule_id: str, profile: dict[str, Any]) -> str:
    text = catalog["rules"][rule_id]["text"]
    if rule_id == "middleware-cxx":
        if profile.get("exceptions_cross_abi"):
            sentence = (
                "exceptions_cross_abi is true for this profile: "
                "exceptions may cross the module ABI. "
                "The public header names the set of exceptions that may be thrown."
            )
        else:
            sentence = (
                "exceptions_cross_abi is false for this profile: "
                "exceptions do not cross the module ABI. "
                "Convert them to an error code or status at the boundary. "
                "Do not let an exception escape a public C ABI."
            )
        text = text.replace("{{exceptions_cross_abi_sentence}}", sentence)
    if "{{" in text:
        raise ConfigError([f"rule {rule_id} has an unresolved placeholder"])
    return text
