"""Write a projection and compare it with the working tree."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from strata.load import MARKER, ConfigError
from strata.project import GENERATED_PREFIX, file_sha256, project_files

MANIFEST = ".agents/strata-manifest.json"
TOOLS_JSON = ".agents/strata-tools.json"
RETIRED = (MANIFEST, TOOLS_JSON)
IGNORE_COMMENT = "# strata: local bookkeeping, not rules or skills"
YAML_IGNORE = "strata.yaml"
SKIP_SCAN = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "build", "CMakeFiles"}


def apply_project(config: dict, force: bool = False) -> list[str]:
    if not config.get("agents"):
        supported = "cursor, codex, claude, opencode"
        raise ConfigError(
            [
                f"agents is empty. Supported: {supported}",
                "Set it with: strata init --agents cursor",
            ]
        )
    root: Path = config["root"]
    files = project_files(config)
    previous = _read_manifest(root / MANIFEST)
    for rel in sorted(files):
        _ensure_writable(root / rel, rel, previous, force)
    blocked = _modified_stale(root, files, previous, force)
    if blocked:
        raise ConfigError(
            ["refusing to delete modified generated files:"]
            + blocked
            + ["run strata apply --force to delete them"]
        )
    written: list[str] = []
    for rel in sorted(files):
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(files[rel], encoding="utf-8", newline="\n")
        written.append(rel)
    for rel in _stale_paths(root, files, previous):
        _remove_owned(root, rel)
    for rel in RETIRED:
        _remove_owned(root, rel)
    if "opencode" not in (config.get("agents") or []):
        _strip_opencode(root)
    _strip_retired_gitignore(root)
    _ensure_yaml_ignored(root)
    return written


def check_project(config: dict) -> list[str]:
    root: Path = config["root"]
    files = project_files(config)
    problems: list[str] = []
    for rel, text in sorted(files.items()):
        dest = root / rel
        if not dest.is_file():
            problems.append(f"missing {rel}")
        elif dest.read_text(encoding="utf-8") != text:
            problems.append(f"differs {rel}")
    for rel in _stale_paths(root, files, {}):
        problems.append(f"stale {rel}")
    for rel in RETIRED:
        if (root / rel).exists():
            problems.append(f"stale {rel}")
    return problems


def _read_manifest(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError([f"{MANIFEST} is not valid JSON: {exc}"]) from exc
    files = data.get("files")
    if not isinstance(files, dict):
        raise ConfigError([f"{MANIFEST} has no files object"])
    return {str(key): str(value) for key, value in files.items()}


def _modified_stale(root: Path, files: dict[str, str], previous: dict[str, str], force: bool) -> list[str]:
    blocked = []
    for rel, digest in sorted(previous.items()):
        if rel in files or force or rel in RETIRED:
            continue
        stale = root / rel
        if not stale.is_file():
            continue
        current = stale.read_text(encoding="utf-8")
        if file_sha256(current) != digest:
            blocked.append(rel)
    return blocked


def _stale_paths(root: Path, files: dict[str, str], previous: dict[str, str]) -> list[str]:
    stale = [rel for rel in previous if rel not in files and rel not in RETIRED]
    for rel in _marked_files(root):
        if rel not in files and rel not in stale and rel not in RETIRED:
            stale.append(rel)
    return stale


def _marked_files(root: Path) -> list[str]:
    found: list[str] = []
    if not root.is_dir():
        return found
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if not _skip_scan(name)]
        for name in filenames:
            if name == ".gitignore":
                continue
            path = Path(dirpath) / name
            try:
                if path.stat().st_size > 1_000_000:
                    continue
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if MARKER in text:
                found.append(path.relative_to(root).as_posix())
    return found


def _skip_scan(name: str) -> bool:
    return name in SKIP_SCAN or name.startswith("build-")


def _remove_owned(root: Path, rel: str) -> None:
    path = root / rel
    if path.name == ".strata-copy" and path.is_file():
        shutil.rmtree(path.parent)
        _remove_empty_parents(root, path.parent.parent)
        return
    if path.is_file():
        path.unlink()
        _remove_empty_parents(root, path.parent)


def _strip_opencode(root: Path) -> None:
    path = root / "opencode.json"
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return
    if not isinstance(data, dict):
        return
    instructions = [
        item
        for item in data.get("instructions") or []
        if not (isinstance(item, str) and item.startswith(GENERATED_PREFIX))
    ]
    if instructions == list(data.get("instructions") or []):
        return
    if not instructions and set(data) <= {"$schema", "instructions"}:
        path.unlink()
        _remove_empty_parents(root, path.parent)
        return
    data["instructions"] = instructions
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def _ensure_yaml_ignored(root: Path) -> None:
    path = root / ".gitignore"
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    if _ignore_has(existing, YAML_IGNORE):
        return
    addition = YAML_IGNORE + "\n"
    if existing and not existing.endswith("\n"):
        existing += "\n"
    separator = "\n" if existing else ""
    path.write_text(existing + separator + addition, encoding="utf-8", newline="\n")


def _ignore_has(text: str, entry: str) -> bool:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == entry or stripped == f"/{entry}":
            return True
    return False


def _strip_retired_gitignore(root: Path) -> None:
    """Drop ignore entries for files this tool no longer writes."""
    path = root / ".gitignore"
    if not path.is_file():
        return
    retired = set(RETIRED) | {f"/{entry}" for entry in RETIRED}
    kept: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped == IGNORE_COMMENT or stripped in retired:
            continue
        kept.append(line)
    while kept and kept[-1] == "":
        kept.pop()
    new = "\n".join(kept) + "\n" if kept else ""
    original = path.read_text(encoding="utf-8")
    if new == original:
        return
    if not kept:
        path.unlink()
        return
    path.write_text(new, encoding="utf-8", newline="\n")


def _under_skill_copy(dest: Path) -> bool:
    current = dest.parent
    for _ in range(4):
        if (current / ".strata-copy").is_file():
            return True
        if current.parent == current:
            break
        current = current.parent
    return False


def _ensure_writable(dest: Path, rel: str, previous: dict[str, str], force: bool) -> None:
    if force or not dest.exists() or rel in previous:
        return
    if rel == "opencode.json":
        return
    if _under_skill_copy(dest):
        return
    text = dest.read_text(encoding="utf-8", errors="replace")
    if MARKER in text:
        return
    raise ConfigError(
        [f"refusing to overwrite {rel}; it was not generated by strata (use --force)"]
    )


def _remove_empty_parents(root: Path, directory: Path) -> None:
    current = directory
    while current != root:
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent
