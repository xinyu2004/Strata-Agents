"""Show profiles, the rules inside them, and skills. Rule files are not installed one by one."""

from __future__ import annotations


def format_listing(catalog: dict, project: dict | None = None) -> str:
    lines = [
        "Rules are grouped. You do not install the .md files one by one.",
        "Supported agents: cursor, codex, claude, opencode.",
        "",
        "Always, every file:",
    ]
    for rule_id, spec in catalog["rules"].items():
        if spec.get("scope") == "always":
            summary = spec.get("summary") or ""
            lines.append(f"  {rule_id:<22} {summary}".rstrip())
    lines += ["", "Profiles:"]
    for profile_id, spec in catalog["profiles"].items():
        shown = spec
        if project is None:
            state = "off"
        else:
            item = project["profiles"].get(profile_id)
            state = "on" if item and item["enabled"] else "off"
            if item and item["enabled"]:
                shown = {
                    "include": item["include"],
                    "rules": item["rules"],
                }
        places = " ".join(_shorten(pattern) for pattern in shown["include"])
        rules = ", ".join(shown["rules"])
        lines.append(f"  {state:<3} {profile_id:<18} {places}")
        lines.append(f"      rules: {rules}")
    lines += ["", "Agents (apply writes files only for names that are on):"]
    selected_agents = [] if project is None else list(project.get("agents") or [])
    for name in ("cursor", "codex", "claude", "opencode"):
        state = "off" if project is None else ("on" if name in selected_agents else "off")
        lines.append(f"  {state:<3} {name}")
    lines += ["", "Skills (opened when the task matches, not on every edit):"]
    enabled_skills = None if project is None else set(project["skills"])
    for skill_id in catalog["skills"]:
        if enabled_skills is None:
            state = "off"
        else:
            state = "on" if skill_id in enabled_skills else "off"
        lines.append(f"  {state:<3} {skill_id}")
    lines.append("")
    if project is None:
        lines.append("Rules and skills stay off until you name them.")
        lines.append("Agents:      strata init --agents cursor")
        lines.append("Rules only:  strata init --rules kernel,bsp-driver")
        lines.append("Skills only: strata init --skills static-check")
        lines.append("Clear one side: strata init --rules reset")
        lines.append("Start over: strata init --reset")
        lines.append("The six always-on rules above are included on apply, with or without --rules.")
    else:
        if project.get("agents"):
            lines.append("These groups are what the agent reads after strata apply.")
            lines.append("Turn a profile or skill on in strata.yaml, then run strata apply again.")
        else:
            lines.append("apply will not write files until an agent is on.")
            lines.append("Set one with: strata init --agents cursor")
    return "\n".join(lines) + "\n"


def _shorten(pattern: str) -> str:
    text = pattern.strip().strip("/")
    if text.startswith("**/"):
        text = text[3:]
    if text.endswith("/**"):
        text = text[:-3]
    return text + "/"
