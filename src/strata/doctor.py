"""Probe configured tools. This never installs or substitutes another binary."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

HINTS = {
    "clang-tidy": "Install clang-tidy from your distribution or from LLVM.",
    "cppcheck": "Install cppcheck from your distribution.",
    "clang-format": "Install clang-format from your distribution or from LLVM.",
    "lizard": "Install lizard, for example with pip install lizard.",
    "ctest": "ctest comes with CMake. An empty command skips it.",
    "checkpatch": "Point command at the kernel tree's scripts/checkpatch.pl.",
}


@dataclass(frozen=True)
class Probe:
    tool_id: str
    status: str
    command: str
    version: str
    detail: str
    hint: str


def probe_tools(config: dict) -> list[Probe]:
    root: Path = config["root"]
    results = []
    for tool_id, spec in config["tools"].items():
        results.append(_probe_one(root, tool_id, spec))
    return results


def format_probes(probes: list[Probe]) -> str:
    lines = []
    for probe in probes:
        lines.append(f"{probe.tool_id}: {probe.status}")
        if probe.command:
            lines.append(f"  command: {probe.command}")
        if probe.version:
            lines.append(f"  version: {probe.version}")
        if probe.detail:
            lines.append(f"  detail: {probe.detail}")
        if probe.hint and probe.status == "missing":
            lines.append(f"  hint: {probe.hint}")
    return "\n".join(lines) + ("\n" if lines else "")


def _probe_one(root: Path, tool_id: str, spec: dict) -> Probe:
    command = str(spec.get("command", "")).strip()
    if not command:
        return Probe(tool_id, "skipped", "", "", "command is empty", "")
    resolved = resolve_command(root, command)
    if resolved is None:
        detail = "file not found" if _is_path(command) else "not on PATH"
        return Probe(tool_id, "missing", command, "", detail, HINTS.get(tool_id, ""))
    version = _version(resolved)
    detail = ""
    if Path(resolved).name.startswith("clang-tidy") and not _has_compile_commands(root):
        detail = "compile_commands.json not found; static-check will mark clang-tidy not-run"
    return Probe(tool_id, "ready", command, version, detail, "")


def resolve_command(root: Path, command: str) -> str | None:
    """Resolve a bare name via PATH, or a path exactly. Never fall back."""
    if _is_path(command):
        candidate = Path(command)
        if not candidate.is_absolute():
            candidate = root / candidate
        if not candidate.is_file():
            return None
        if os.name != "nt" and not os.access(candidate, os.X_OK):
            if candidate.suffix.lower() not in {".pl", ".py"}:
                return None
        return str(candidate)
    found = shutil.which(command)
    return found


def _is_path(command: str) -> bool:
    return "/" in command or "\\" in command or command.startswith(".")


def _has_compile_commands(root: Path) -> bool:
    if (root / "compile_commands.json").is_file():
        return True
    return (root / "build" / "compile_commands.json").is_file()


def _version(executable: str) -> str:
    for flag in ("--version", "-v"):
        try:
            completed = subprocess.run(
                [executable, flag],
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        text = (completed.stdout or completed.stderr).strip()
        if text:
            return text.splitlines()[0]
    return "version-unknown"
