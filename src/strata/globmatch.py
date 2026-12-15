"""Path globs with **. Segments are separated by /."""

from __future__ import annotations

import fnmatch


def normalize(path: str) -> str:
    text = path.replace("\\", "/").strip()
    while text.startswith("./"):
        text = text[2:]
    return text.strip("/")


def match(path: str, pattern: str) -> bool:
    parts = [part for part in normalize(path).split("/") if part]
    pat = [part for part in normalize(pattern).split("/") if part]
    return _match(parts, pat)


def _match(parts: list[str], pat: list[str]) -> bool:
    if pat and pat[0] == "**":
        if _match(parts, pat[1:]):
            return True
        if not parts:
            return False
        return _match(parts[1:], pat)
    if not pat:
        return not parts
    if not parts:
        return False
    if not fnmatch.fnmatchcase(parts[0], pat[0]):
        return False
    return _match(parts[1:], pat[1:])


def directory_anchor(pattern: str) -> tuple[str, str] | None:
    """Return where a directory-scoped pattern should place AGENTS.md.

    ``("name", "kernel")`` matches any directory of that name.
    ``("fixed", "bsp/mcal")`` matches that path from the repository root.
    File globs such as ``**/*.c`` return None.
    """
    parts = [part for part in normalize(pattern).split("/") if part]
    if len(parts) < 2 or parts[-1] != "**":
        return None
    body = parts[:-1]
    if body[0] == "**":
        if len(body) != 2 or body[1] == "**":
            return None
        return ("name", body[1])
    if any(part == "**" for part in body):
        return None
    return ("fixed", "/".join(body))
