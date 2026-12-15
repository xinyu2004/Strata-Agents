"""Show which rules, skills, and tools apply to one path."""

from __future__ import annotations

from pathlib import Path

from strata.doctor import probe_tools
from strata.globmatch import match, normalize
from strata.load import always_rules
from strata.project import _codex_roots, matching_profiles, profile_rule_path


def explain_path(config: dict, rel_path: str) -> str:
    rel = normalize(rel_path)
    root: Path = config["root"]
    lines = [f"file: {rel}", "always:"]
    always_where = ["AGENTS.md"]
    if "cursor" in (config.get("agents") or []):
        always_where.append(".cursor/rules/strata-baseline.mdc")
    always_target = ", ".join(always_where)
    for rule_id, _text in always_rules(config["catalog"]):
        lines.append(f"  - {rule_id} -> {always_target}")
    lines.append("profiles:")
    matched = matching_profiles(config, rel)
    if matched:
        for profile_id, profile in matched:
            lines.append(f"  - {profile_id} -> {_location(config, profile_id, rel)}")
            for rule_id in profile["rules"]:
                lines.append(f"    rule: {rule_id}")
    else:
        near = _directory_without_language(config, rel)
        if near:
            lines.append(
                "  - none; path is under "
                + ", ".join(near)
                + " but the language does not match"
            )
        else:
            lines.append("  - none")
    lines.append("skills:")
    if config["skills"]:
        for skill_id in config["skills"]:
            lines.append(f"  - {skill_id} (available, not auto-injected)")
    else:
        lines.append("  - none")
    lines.append("tools:")
    active = {profile_id for profile_id, _profile in matched}
    for probe in probe_tools(config):
        spec = config["tools"][probe.tool_id]
        required = sorted(set(spec.get("required_for") or []) & active)
        suffix = f" required_for={','.join(required)}" if required and probe.status != "ready" else ""
        lines.append(f"  - {probe.tool_id}: {probe.status}{suffix}")
        if probe.detail and probe.status != "skipped":
            lines.append(f"    {probe.detail}")
    if not (root / rel).exists():
        lines.append("note: path is not in the tree; matching uses the globs only")
    return "\n".join(lines) + "\n"


def _location(config: dict, profile_id: str, rel: str) -> str:
    profile = config["profiles"][profile_id]
    agents = list(config.get("agents") or [])
    places: list[str] = []
    if "codex" in agents:
        roots = _codex_roots(config["root"], profile)
        file_path = Path(rel)
        best: Path | None = None
        for directory in roots:
            dir_rel = directory.relative_to(config["root"])
            if dir_rel == file_path or dir_rel in file_path.parents:
                if best is None or len(dir_rel.parts) > len(best.relative_to(config["root"]).parts):
                    best = directory
        if best is not None:
            places.append(f"{best.relative_to(config['root']).as_posix()}/AGENTS.md")
    if "cursor" in agents:
        places.append(profile_rule_path("cursor", profile_id))
    if "claude" in agents:
        places.append(profile_rule_path("claude", profile_id))
    if "opencode" in agents:
        places.append(profile_rule_path("opencode", profile_id))
    return ", ".join(places) if places else "not written for the configured agents"


def _directory_without_language(config: dict, rel: str) -> list[str]:
    found = []
    for profile_id, profile in config["profiles"].items():
        if not profile["enabled"]:
            continue
        if any(match(rel, pattern) for pattern in profile["exclude"]):
            continue
        if any(match(rel, pattern) for pattern in profile["include"]):
            found.append(profile_id)
    return found
