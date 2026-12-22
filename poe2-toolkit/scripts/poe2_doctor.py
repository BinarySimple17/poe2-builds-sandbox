"""Check the portable PoE2 toolkit environment without revealing secrets.

Usage:
  uv run --project <POE2BRAIN_HOME> python -I scripts/poe2_doctor.py
  ... scripts/poe2_doctor.py --json
  ... scripts/poe2_doctor.py --slot <pob-slot> --network

Checks Python/uv, `.env` presence (only set/missing key names), poe2brain,
bundled gamedata, the headless PoB2 runtime in POE2BRAIN_CACHE_DIR, and the
output directories. `--network` checks unauthenticated Trade2 access;
`--slot` verifies that a saved PoB2 slot XML exists.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_config as C  # noqa: E402

TRADE2_LEAGUES_URL = "https://www.pathofexile.com/api/trade2/data/leagues"


def _check(checks, name, status, detail):
    checks.append({"name": name, "status": status, "detail": detail})


def run_checks(*, check_slot=None, check_network=False):
    checks: list[dict[str, str]] = []

    py = sys.version_info
    if py >= (3, 12):
        _check(checks, "python", "ok", f"{py.major}.{py.minor}.{py.micro}")
    else:
        _check(checks, "python", "fail", f"{py.major}.{py.minor}.{py.micro} (need >= 3.12)")

    uv = shutil.which("uv")
    if uv:
        _check(checks, "uv", "ok", "found in PATH")
    else:
        _check(checks, "uv", "warn", "not found in PATH (needed for uv run instructions)")

    env_path = C.ENV_FILE
    if env_path.is_file():
        keys = C.FILE_ENV
        if keys:
            _check(checks, "env_file", "ok", f"{env_path} ({len(keys)} keys)")
        else:
            _check(checks, "env_file", "warn", f"{env_path} exists but has no KEY=VALUE entries")
    else:
        _check(checks, "env_file", "warn",
               f"not found: {env_path} (copy .env.example to .env and fill profile values)")

    for key in C.DOC_KEYS:
        present = bool(os.environ.get(key))
        if key in C.SECRET_KEYS:
            detail = "set (value hidden)" if present else "missing"
        else:
            detail = "set" if present else "missing"
        # Missing optional settings are reported as a compact status block.
        _check(checks, f"env:{key}", "ok" if present else "info", detail)

    poe2brain = None
    try:
        import poe2brain  # noqa: PLC0415

        version = getattr(poe2brain, "__version__", "unknown")
        _check(checks, "poe2brain", "ok", f"version={version} ({poe2brain.__file__})")
    except Exception as exc:  # noqa: BLE001
        _check(checks, "poe2brain", "fail", f"import failed: {type(exc).__name__}: {exc}")

    db_path = C.gamedata_db()
    if db_path.is_file():
        _check(checks, "gamedata_db", "ok", str(db_path))
    else:
        _check(checks, "gamedata_db", "fail", f"missing: {db_path} (set POE2BRAIN_HOME or install poe2brain)")

    cache = C.cache_dir()
    if cache.exists() and cache.is_dir():
        writable = os.access(cache, os.W_OK)
        _check(checks, "cache_dir", "ok" if writable else "fail",
               f"{cache} ({'writable' if writable else 'not writable'})")
    else:
        _check(checks, "cache_dir", "warn", f"{cache} does not exist yet")

    pob_root = C.pob2_dir()
    wrapper = C.pob2_src_dir() / "HeadlessWrapper.lua"
    gems = C.gems_lua()
    manifest = pob_root / "manifest.json"
    missing = [str(p) for p in (wrapper, gems, manifest) if not p.is_file()]
    if missing:
        _check(checks, "pob2_runtime", "fail",
               "missing " + ", ".join(missing) + "; run `uv run poe2 bootstrap pob2` "
               "with POE2BRAIN_CACHE_DIR set")
    else:
        commit = None
        try:
            commit = json.loads(manifest.read_text(encoding="utf-8")).get("pob2_commit")
        except Exception:  # noqa: BLE001
            pass
        pinned = None
        try:
            from poe2brain.config import POB2_PINNED_COMMIT  # noqa: PLC0415

            pinned = POB2_PINNED_COMMIT
        except Exception:  # noqa: BLE001
            pass
        if pinned and commit and commit != pinned:
            _check(checks, "pob2_runtime", "warn",
                   f"manifest commit {commit} != pinned {pinned}")
        else:
            _check(checks, "pob2_runtime", "ok",
                   f"commit={commit or 'unknown'} src={C.pob2_src_dir()}")

    for label, path in (
        ("reports_dir", C.reports_dir()),
        ("items_dir", C.items_dir()),
        ("builds_dir", C.builds_dir()),
    ):
        if path.exists():
            writable = path.is_dir() and os.access(path, os.W_OK)
            _check(checks, label, "ok" if writable else "fail",
                   f"{path} ({'writable' if writable else 'not writable'})")
        else:
            parent = path.parent
            writable = parent.exists() and os.access(parent, os.W_OK)
            _check(checks, label, "warn" if writable else "fail",
                   f"{path} does not exist (parent {'writable' if writable else 'not writable'})")

    if check_slot:
        slot_file = C.pob2_slots_dir() / f"{check_slot}.xml"
        if slot_file.is_file():
            _check(checks, "pob2_slot", "ok", str(slot_file))
        else:
            _check(checks, "pob2_slot", "fail",
                   f"slot {check_slot!r} not found at {slot_file}")

    if check_network:
        try:
            req = urllib.request.Request(
                TRADE2_LEAGUES_URL,
                headers={"User-Agent": "poe2-toolkit-doctor/1.0", "Accept": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310
                body = resp.read().decode("utf-8", "replace")
                status = getattr(resp, "status", 200)
            data = json.loads(body)
            leagues = data.get("result") if isinstance(data, dict) else None
            if status == 200 and isinstance(leagues, list):
                _check(checks, "trade2_network", "ok",
                       f"HTTP {status}, {len(leagues)} leagues")
            else:
                _check(checks, "trade2_network", "fail",
                       f"unexpected response: HTTP {status}")
        except Exception as exc:  # noqa: BLE001
            _check(checks, "trade2_network", "fail", f"{type(exc).__name__}: {exc}")

    return checks


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--slot", default=None, help="check that a saved PoB2 slot exists")
    ap.add_argument("--network", action="store_true", help="check unauthenticated Trade2 access")
    args = ap.parse_args()

    checks = run_checks(check_slot=args.slot, check_network=args.network)
    result = {
        "ok": not any(c["status"] == "fail" for c in checks),
        "config": {
            "root": str(C.root()),
            "env_file": str(C.ENV_FILE),
            "cache_dir": str(C.cache_dir()),
            "reports_dir": str(C.reports_dir()),
            "items_dir": str(C.items_dir()),
            "builds_dir": str(C.builds_dir()),
            "league": C.league(),
        },
        "checks": checks,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        print("PoE2 toolkit doctor")
        print(f"root: {C.root()} | env: {C.ENV_FILE} | league: {C.league()}")
        marks = {"ok": "[OK]", "warn": "[WARN]", "info": "[--]", "fail": "[FAIL]"}
        for check in checks:
            print(f"{marks.get(check['status'], '[' + check['status'] + ']'):>6} "
                  f"{check['name']:<26} {check['detail']}")
        counts = {s: sum(1 for c in checks if c["status"] == s) for s in ("ok", "warn", "fail")}
        print(f"summary: {counts['ok']} ok, {counts['warn']} warn, {counts['fail']} fail")
        if counts["fail"]:
            print("environment has critical problems; fix [FAIL] items before running skills")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
