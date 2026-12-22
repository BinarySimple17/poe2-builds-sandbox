"""Portable configuration for the PoE2 toolkit scripts.

Settings are resolved in this order: CLI argument > process environment >
`.env` file > default.  The `.env` file is read at import time (before any
`poe2brain` import) and its values are placed into `os.environ` only when the
variable is not already defined, so real environment variables always win.

The root directory is the parent of this script directory (repo root in the
canonical tree, copied `poe2-toolkit/` root in a bundled copy), unless
`POE2_ROOT` overrides it.  Relative paths are resolved against that root.
`POE2_ENV_FILE` can point to a `.env` file outside the root.

Secret values (`POE_NINJA_COOKIE`, `POESESSID`) are never printed by this
module; callers must not log or report them either.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent.parent
SECRET_KEYS = ("POE_NINJA_COOKIE", "POESESSID")

# Keys shown by poe2_doctor.py (values are never printed for any of them).
DOC_KEYS = (
    "POE2_ROOT",
    "POE2BRAIN_HOME",
    "POE2BRAIN_CACHE_DIR",
    "POE2_REPORTS_DIR",
    "POE2_ITEMS_DIR",
    "POE2_BUILDS_DIR",
    "POE2_DOCS_DIR",
    "POE2_LEAGUE",
    "POE2_SLOT",
    "POE2_MAIN_SKILL",
    "POE2_REQUEST_DELAY",
    "POE_NINJA_ACCOUNT",
    "POE_NINJA_LEAGUE",
    "POE_NINJA_CHARACTER",
    "POE_NINJA_COOKIE",
)


def read_env_file(path: str | os.PathLike[str] | None) -> dict[str, str]:
    """Parse ``KEY=VALUE`` lines from a .env file (comments, export, quotes)."""
    data: dict[str, str] = {}
    if not path:
        return data
    p = Path(path)
    if not p.is_file():
        return data
    try:
        raw_text = p.read_text(encoding="utf-8-sig")
    except OSError:
        return data
    for raw in raw_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            data[key] = value
    return data


def _abs_path(raw: str | os.PathLike[str], base: Path | None = None) -> Path:
    p = Path(os.path.expandvars(os.path.expanduser(str(raw))))
    if not p.is_absolute():
        p = (base or ROOT) / p
    return p.resolve()


def _bootstrap_root() -> Path:
    raw = os.environ.get("POE2_ROOT")
    if not raw:
        return SCRIPT_ROOT
    p = Path(os.path.expandvars(os.path.expanduser(raw)))
    if not p.is_absolute():
        p = SCRIPT_ROOT / p
    return p.resolve()


def _bootstrap_env_file(root: Path) -> Path:
    raw = os.environ.get("POE2_ENV_FILE")
    if raw:
        return _abs_path(raw, root)
    return root / ".env"


_BOOT_ROOT = _bootstrap_root()
ENV_FILE = _bootstrap_env_file(_BOOT_ROOT)
FILE_ENV = read_env_file(ENV_FILE)
for _key, _value in FILE_ENV.items():
    os.environ.setdefault(_key, _value)

# The root may also be supplied by the .env file itself.
_raw_root = os.environ.get("POE2_ROOT")
if _raw_root:
    ROOT = _abs_path(_raw_root, SCRIPT_ROOT)
else:
    ROOT = _BOOT_ROOT

# Keep the PoB2/PoE2 cache inside the toolkit/project by default and normalize
# relative values before poe2brain ever imports its config module.
CACHE_DIR = Path(
    os.environ.get("POE2BRAIN_CACHE_DIR") or (ROOT / ".cache").as_posix()
)
if not CACHE_DIR.is_absolute():
    CACHE_DIR = (ROOT / CACHE_DIR).resolve()
else:
    CACHE_DIR = CACHE_DIR.resolve()
os.environ["POE2BRAIN_CACHE_DIR"] = str(CACHE_DIR)


def setting(key: str, cli_value=None, default=None):
    """Resolve one setting: CLI > environment > .env > default.

    `.env` values were already copied into `os.environ` at import time with
    `setdefault`, so the process environment is checked first here.
    """
    if cli_value is not None and cli_value != "":
        return cli_value
    value = os.environ.get(key)
    if value is not None and value != "":
        return value
    return default


def resolve_path(raw: str | os.PathLike[str], base: Path | None = None) -> Path:
    return _abs_path(raw, base or ROOT)


def root() -> Path:
    return ROOT


def scripts_dir() -> Path:
    return Path(__file__).resolve().parent


def _dir_setting(key: str, default_name: str) -> Path:
    raw = setting(key)
    if raw:
        return resolve_path(raw)
    return (ROOT / default_name).resolve()


def cache_dir() -> Path:
    return CACHE_DIR


def reports_dir() -> Path:
    return _dir_setting("POE2_REPORTS_DIR", "reports")


def items_dir() -> Path:
    return _dir_setting("POE2_ITEMS_DIR", "items")


def builds_dir() -> Path:
    return _dir_setting("POE2_BUILDS_DIR", "builds")


def docs_dir() -> Path:
    return _dir_setting("POE2_DOCS_DIR", "docs")


def poe2brain_home() -> Path | None:
    raw = setting("POE2BRAIN_HOME")
    if raw:
        return resolve_path(raw)
    candidate = ROOT / "poe2brain"
    return candidate.resolve() if candidate.is_dir() else None


def _add_poe2brain_source_path() -> None:
    home = poe2brain_home()
    if home and (home / "src").is_dir():
        src = str((home / "src").resolve())
        if src not in sys.path:
            sys.path.insert(0, src)


_add_poe2brain_source_path()


def _find_installed_package_dir() -> Path | None:
    try:
        spec = importlib.util.find_spec("poe2brain")
    except (ImportError, ValueError):
        return None
    if not spec:
        return None
    locations = spec.submodule_search_locations
    if locations:
        return Path(next(iter(locations)))
    if spec.origin:
        return Path(spec.origin).resolve().parent
    return None


def gamedata_db() -> Path:
    """Locate the PoE2 SQLite gamedata database (local clone or installed wheel)."""
    candidates: list[Path] = []
    home = poe2brain_home()
    if home:
        candidates += [
            home / "data" / "poe2.sqlite",
            home / "src" / "poe2brain" / "_data" / "poe2.sqlite",
        ]
    pkg = _find_installed_package_dir()
    if pkg:
        candidates += [
            pkg / "_data" / "poe2.sqlite",
            pkg.parent.parent / "data" / "poe2.sqlite",
        ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    if candidates:
        return candidates[0].resolve()
    return (ROOT / "poe2brain" / "data" / "poe2.sqlite").resolve()


def db_uri() -> str:
    return "file:" + gamedata_db().as_posix() + "?mode=ro"


def pob2_dir() -> Path:
    return cache_dir() / "pob2"


def pob2_repo_dir() -> Path:
    return pob2_dir() / "PathOfBuilding-PoE2"


def pob2_src_dir() -> Path:
    return pob2_repo_dir() / "src"


def gems_lua() -> Path:
    return pob2_src_dir() / "Data" / "Gems.lua"


def pob2_skills_dir() -> Path:
    return pob2_src_dir() / "Data" / "Skills"


def pob2_slots_dir() -> Path:
    return cache_dir() / "pob_slots"


def league(cli_value=None) -> str:
    """Trade2/PoB2 league name (e.g. ``Conquerors of Wraeclast``)."""
    value = setting("POE2_LEAGUE", cli_value)
    if value:
        return str(value)
    env_league = os.environ.get("POE2BRAIN_LEAGUE")
    if env_league:
        return env_league
    try:
        from poe2brain.config import DEFAULT_LEAGUE

        if DEFAULT_LEAGUE:
            return str(DEFAULT_LEAGUE)
    except Exception:  # noqa: BLE001 - doctor must work before poe2brain is installed
        pass
    return "Conquerors of Wraeclast"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(text or "").lower())


def ninja_league(cli_value=None) -> str:
    """poe.ninja league slug (default: slug derived from POE2_LEAGUE)."""
    value = setting("POE_NINJA_LEAGUE", cli_value)
    if value:
        return str(value)
    return _slug(league())


def ninja_account(cli_value=None):
    return setting("POE_NINJA_ACCOUNT", cli_value)


def ninja_character(cli_value=None):
    return setting("POE_NINJA_CHARACTER", cli_value)


def ninja_cookie() -> str:
    """Return the optional poe.ninja cookie. Never print or log the result."""
    return str(setting("POE_NINJA_COOKIE") or "").strip()


def poe2_slot(cli_value=None):
    return setting("POE2_SLOT", cli_value)


def request_delay(cli_value=None) -> float:
    value = setting("POE2_REQUEST_DELAY", cli_value, 0.3)
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return 0.3


def last_sync_data() -> dict:
    path = reports_dir() / "ninja_sync.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def default_main_skill(cli_value=None, sync_data: dict | None = None):
    """CLI > POE2_MAIN_SKILL > main_skill in reports/ninja_sync.json."""
    value = setting("POE2_MAIN_SKILL", cli_value)
    if value:
        return str(value)
    data = sync_data if isinstance(sync_data, dict) else last_sync_data()
    for key in ("main_skill_requested", "main_skill"):
        if data.get(key):
            return str(data[key])
    return None


def env_key_status(keys=DOC_KEYS) -> dict[str, bool]:
    """Presence map only (True/False); safe to print, contains no values."""
    return {key: bool(os.environ.get(key)) for key in keys}


if __name__ == "__main__":
    import argparse

    argparse.ArgumentParser(description=__doc__).parse_args()
