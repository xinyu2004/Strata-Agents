"""Locate the catalog without making the user type a long path."""

from __future__ import annotations

import os
from pathlib import Path

from strata.load import ConfigError


def find_catalog(explicit: Path | None = None) -> Path:
    if explicit is not None:
        return _checked(explicit)
    env = os.environ.get("STRATA_CATALOG")
    if env:
        return _checked(Path(env))
    here = Path(__file__).resolve()
    candidates = [here.parent / "catalog", Path.cwd() / "catalog"]
    if len(here.parents) > 2:
        candidates.insert(0, here.parents[2] / "catalog")
    for candidate in candidates:
        if (candidate / "catalog.yaml").is_file():
            return candidate.resolve()
    raise ConfigError(
        ["catalog not found. Pass --catalog, or set STRATA_CATALOG to the catalog directory."]
    )


def _checked(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if not (resolved / "catalog.yaml").is_file():
        raise ConfigError([f"catalog not found: {resolved / 'catalog.yaml'}"])
    return resolved
