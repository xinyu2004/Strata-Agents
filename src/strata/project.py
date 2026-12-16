"""Project resolved config into agent files. Nothing is written here."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from strata.globmatch import directory_anchor, normalize
from strata.load import LANG_EXTS, MARKER, ConfigError, always_rules, rule_text

GENERATED_PREFIX = ".agents/generated/"


def profile_rule_path(agent: str, profile_id: str) -> str:
    """Path of one profile file. The stem is strata-<profile>."""
    stem = f"strata-{profile_id}"
    if agent == "cursor":
        return f".cursor/rules/{stem}.mdc"
    if agent == "claude":
        return f".claude/rules/{stem}.md"
    if agent == "opencode":
        return f"{GENERATED_PREFIX}{stem}.md"
    raise ValueError(agent)
SKIP_WALK = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "build", "CMakeFiles"}


def project_files(config: dict[str, Any]) -> dict[str, str]:
    """Return repo-relative POSIX paths mapped to generated text."""
    catalog = config["catalog"]
    root: Path = config["root"]
    files: dict[str, str] = {}
    index_lines: list[str] = []
    codex_lines: list[str] = []
    version = config["catalog_version"]
    agents = set(config.get("agents") or [])

    for profile_id, profile in config["profiles"].items():
        if not profile["enabled"]:
            continue
        body = _profile_body(catalog, profile_id, profile)
        globs = _file_globs(profile)
        places: list[str] = []
        if "cursor" in agents:
            cursor_path = profile_rule_path("cursor", profile_id)
            files[cursor_path] = _with_marker(version, _cursor_rule(profile_id, globs, body))
            places.append(f"`{cursor_path}`")
        if "claude" in agents:
            claude_path = profile_rule_path("claude", profile_id)
            files[claude_path] = _with_marker(version, _claude_rule(profile_id, globs, body))
            places.append(f"`{claude_path}`")
        if "opencode" in agents:
            generated = profile_rule_path("opencode", profile_id)
            files[generated] = _with_marker(version, f"# Strata profile {profile_id}\n\n{body}")
            places.append(f"`{generated}`")
        if "codex" in agents:
            roots = _codex_roots(root, profile)
            if roots:
                for directory in roots:
                    rel_dir = directory.relative_to(root).as_posix()
                    rel = f"{rel_dir}/AGENTS.md" if rel_dir != "." else "AGENTS.md"
                    files[rel] = _nested_agents(version, profile_id, profile, body, files.get(rel))
                shown = ", ".join(f"`{path}`" for path in _agents_paths(root, roots))
                places.append(f"nested AGENTS.md: {shown}")
            else:
                codex_lines.append(
                    f"- {profile_id}: no directory matched {_pattern_list(profile)} yet. "
                    "Start Codex in that directory after it exists and run strata apply again."
                )
        if places:
            index_lines.append(f"- {profile_id}: {_pattern_list(profile)}. " + ", ".join(places) + ".")
        else:
            index_lines.append(f"- {profile_id}: {_pattern_list(profile)}.")

    if "cursor" in agents:
        files[".cursor/rules/strata-baseline.mdc"] = _with_marker(version, _cursor_baseline(catalog))
    if agents & {"codex", "claude"}:
        files["AGENTS.md"] = _root_agents(version, catalog, index_lines, codex_lines if "codex" in agents else [])
    if "claude" in agents:
        files["CLAUDE.md"] = f"<!-- {MARKER}: catalog {version} -->\n\n@AGENTS.md\n"
    if "opencode" in agents:
        _merge_opencode(files, root)
    _copy_skills(files, config)
    return files


def file_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _with_marker(version: str, text: str) -> str:
    note = f"<!-- {MARKER}: catalog {version} -->\n\n"
    if text.startswith("---\n"):
        end = text.find("\n---\n")
        if end != -1:
            head = text[: end + len("\n---\n")]
            body = text[end + len("\n---\n") :].lstrip("\n")
            return f"{head}\n{note}{body}"
    return note + text


def _profile_body(catalog: dict[str, Any], profile_id: str, profile: dict[str, Any]) -> str:
    parts = [rule_text(catalog, rule_id, profile).strip() for rule_id in profile["rules"]]
    return "\n\n".join(parts).strip() + "\n"


def _nested_agents(
    version: str,
    profile_id: str,
    profile: dict[str, Any],
    body: str,
    existing: str | None,
) -> str:
    languages = ", ".join(profile["languages"]) or "all"
    section = (
        f"## Profile {profile_id}\n\n"
        f"Applies to languages: {languages}. "
        "Always-on rules stay in the repository root AGENTS.md.\n\n"
        f"{body}"
    )
    if existing:
        return existing.rstrip() + "\n\n" + section
    return (
        f"<!-- {MARKER}: catalog {version} profiles={profile_id} -->\n\n"
        f"# Strata\n\n{section}"
    )


def _root_agents(
    version: str,
    catalog: dict[str, Any],
    index_lines: list[str],
    codex_lines: list[str],
) -> str:
    chunks = [
        f"<!-- {MARKER}: catalog {version} -->\n",
        "# Strata\n",
        "Always-on rules apply to every file.\n",
    ]
    for rule_id, text in always_rules(catalog):
        chunks.append(text.strip() + "\n")
    chunks.append("## Profile index\n")
    chunks.append("\n".join(index_lines) + "\n" if index_lines else "No profile is enabled.\n")
    if codex_lines:
        chunks.append(
            "## Codex\n\n"
            "Codex does not load Cursor, Claude, or OpenCode glob files. "
            "Those files hold the profile text until a matching directory exists.\n\n"
            + "\n".join(codex_lines)
            + "\n"
        )
    return "\n".join(chunks)


def _cursor_baseline(catalog: dict[str, Any]) -> str:
    body = "\n\n".join(text.strip() for _rule_id, text in always_rules(catalog))
    return (
        "---\n"
        "description: Strata baseline constraints\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"{body}\n"
    )


def _cursor_rule(profile_id: str, globs: list[str], body: str) -> str:
    glob_text = ",".join(globs)
    return (
        "---\n"
        f"description: Strata profile {profile_id}\n"
        f'globs: "{glob_text}"\n'
        "alwaysApply: false\n"
        "---\n\n"
        f"{body}"
    )


def _claude_rule(profile_id: str, globs: list[str], body: str) -> str:
    paths = "\n".join(f'  - "{glob}"' for glob in globs)
    return f"---\npaths:\n{paths}\n---\n\n# Strata profile {profile_id}\n\n{body}"


def _file_globs(profile: dict[str, Any]) -> list[str]:
    exts: list[str] = []
    for language in profile["languages"]:
        exts.extend(LANG_EXTS[language])
    globs: list[str] = []
    for pattern in profile["include"]:
        anchor = directory_anchor(pattern)
        if anchor is None:
            globs.append(pattern)
            continue
        prefix = pattern[: -len("/**")]
        if not exts:
            globs.append(f"{prefix}/**")
            continue
        for ext in exts:
            globs.append(f"{prefix}/**/*{ext}")
    return globs


def _pattern_list(profile: dict[str, Any]) -> str:
    return ", ".join(f"`{pattern}`" for pattern in profile["include"])


def _anchor_directories(root: Path, profile: dict[str, Any]) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    for pattern in profile["include"]:
        anchor = directory_anchor(pattern)
        if anchor is None:
            continue
        mode, value = anchor
        if mode == "fixed":
            candidate = root / value
            if candidate.is_dir() and candidate not in seen and not _excluded(root, candidate, profile):
                seen.add(candidate)
                found.append(candidate)
            continue
        for directory in _walk_dirs(root):
            if not _name_match(directory.name, value):
                continue
            if directory in seen or _excluded(root, directory, profile):
                continue
            seen.add(directory)
            found.append(directory)
    found.sort(key=lambda path: path.relative_to(root).as_posix())
    return found


def _name_match(name: str, pattern: str) -> bool:
    from fnmatch import fnmatchcase

    return fnmatchcase(name, pattern)


def _excluded(root: Path, directory: Path, profile: dict[str, Any]) -> bool:
    from strata.globmatch import match

    rel = directory.relative_to(root).as_posix()
    return any(match(rel, pattern) or match(rel + "/placeholder", pattern) for pattern in profile["exclude"])


def _walk_dirs(root: Path) -> list[Path]:
    found: list[Path] = []
    for dirpath, dirnames, _filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if not _skip_dir(name))
        for name in dirnames:
            found.append(Path(dirpath) / name)
    return found


def _skip_dir(name: str) -> bool:
    return name in SKIP_WALK or name.startswith(".") or name.startswith("build-")


def _codex_roots(root: Path, profile: dict[str, Any]) -> list[Path]:
    """One directory per source tree. A nested match is covered by its parent."""
    candidates = _anchor_directories(root, profile)
    candidate_set = set(candidates)
    kept: list[Path] = []
    for directory in candidates:
        parent = directory.parent
        covered = False
        while parent != parent.parent:
            if parent in candidate_set:
                covered = True
                break
            if parent == root:
                break
            parent = parent.parent
        if not covered:
            kept.append(directory)
    return kept


def _agents_paths(root: Path, directories: list[Path]) -> list[str]:
    paths = []
    for directory in directories:
        rel = directory.relative_to(root).as_posix()
        paths.append(f"{rel}/AGENTS.md")
    return paths


def _merge_opencode(files: dict[str, str], root: Path) -> None:
    generated = sorted(path for path in files if path.startswith(GENERATED_PREFIX))
    existing_path = root / "opencode.json"
    if existing_path.is_file():
        try:
            data = json.loads(existing_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError([f"opencode.json is not valid JSON: {exc}"]) from exc
        if not isinstance(data, dict):
            raise ConfigError(["opencode.json must be a JSON object"])
    else:
        data = {}
    instructions = [
        item
        for item in data.get("instructions") or []
        if not (isinstance(item, str) and item.startswith(GENERATED_PREFIX))
    ]
    instructions.extend(generated)
    if not generated and not existing_path.is_file():
        return
    if not generated and set(data) <= {"$schema", "instructions"} and not instructions:
        return
    data["instructions"] = instructions
    data.setdefault("$schema", "https://opencode.ai/config.json")
    files["opencode.json"] = json.dumps(data, indent=2, sort_keys=True) + "\n"


def _copy_skills(files: dict[str, str], config: dict[str, Any]) -> None:
    agents = set(config.get("agents") or [])
    destinations: list[str] = []
    if "cursor" in agents:
        destinations.append(".cursor/skills")
    if agents & {"codex", "opencode"}:
        destinations.append(".agents/skills")
    if "claude" in agents:
        destinations.append(".claude/skills")
    if not destinations:
        return
    catalog = config["catalog"]
    root = catalog["root"]
    for skill_id in config["skills"]:
        source = root / catalog["skills"][skill_id]
        for path in sorted(source.rglob("*")):
            if not path.is_file() or path.name.startswith("."):
                continue
            rel = path.relative_to(source).as_posix()
            text = path.read_text(encoding="utf-8")
            if not text.endswith("\n"):
                text += "\n"
            for dest in destinations:
                files[f"{dest}/{skill_id}/{rel}"] = text
        marker = f"<!-- {MARKER} -->\n"
        for dest in destinations:
            files[f"{dest}/{skill_id}/.strata-copy"] = marker


def matching_profiles(config: dict[str, Any], rel_path: str) -> list[tuple[str, dict[str, Any]]]:
    from strata.globmatch import match

    rel = normalize(rel_path)
    matched = []
    for profile_id, profile in config["profiles"].items():
        if not profile["enabled"]:
            continue
        if any(match(rel, pattern) for pattern in profile["exclude"]):
            continue
        if not any(match(rel, pattern) for pattern in profile["include"]):
            continue
        if not _language_matches(rel, profile["languages"]):
            continue
        matched.append((profile_id, profile))
    return matched


def _language_matches(rel: str, languages: list[str]) -> bool:
    if not languages:
        return True
    suffix = Path(rel).suffix.lower()
    allowed = {ext for language in languages for ext in LANG_EXTS[language]}
    return suffix in allowed
