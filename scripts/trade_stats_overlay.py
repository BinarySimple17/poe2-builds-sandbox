"""Overlay fresh official Trade2 stat text onto the bundled EE2 lookup data.

poe2brain ships a snapshot of ``/api/trade2/data/stats`` that can lag behind
the live endpoint (new 1.0 mods are missing from it).  The HTTP cache written
by poe2brain usually has a newer copy, so merge that copy into the in-memory
bundle without touching the cloned ``poe2brain/`` tree.
"""
from __future__ import annotations

import json
from pathlib import Path

from poe2brain.trade.ee2_bundle import EE2Bundle, get_default_bundle
from poe2brain.trade.stat_matcher import _CASEFOLD_BUNDLE_CACHE

# The live stat text uses the singular "second" while the item tooltip shows
# "4 seconds"; map the tooltip spelling to the same official trade stat.
TEXT_ALIASES: dict[str, dict[str, list[str]]] = {
    "implicit": {
        "Trap Rearm time is # seconds": ["implicit.stat_3394747091"],
    },
}


def _merge_official_groups(bundle: EE2Bundle, groups: list[dict]) -> None:
    flat_seen = set(bundle.official_stats_flat)
    for grp in groups:
        dom = str(grp.get("id") or "").strip()
        if not dom:
            continue
        target = bundle.official_stats_by_domain.setdefault(dom, {})
        for ent in grp.get("entries") or []:
            eid = ent.get("id")
            text = ent.get("text")
            if not eid or not text:
                continue
            bucket = target.setdefault(text, [])
            if eid not in bucket:
                bucket.append(eid)
            row = (dom, eid, text)
            if row not in flat_seen:
                bundle.official_stats_flat.append(row)
                flat_seen.add(row)

    for dom, aliases in TEXT_ALIASES.items():
        target = bundle.official_stats_by_domain.setdefault(dom, {})
        for text, ids in aliases.items():
            bucket = target.setdefault(text, [])
            for eid in ids:
                if eid not in bucket:
                    bucket.append(eid)
                row = (dom, eid, text)
                if row not in flat_seen:
                    bundle.official_stats_flat.append(row)
                    flat_seen.add(row)


def load_bundle_with_latest_stats(cache_dir: str | Path | None = None) -> EE2Bundle:
    """Return the default EE2 bundle enriched with the newest cached official stats."""
    bundle = get_default_bundle()
    cache_root = Path(cache_dir) if cache_dir is not None else None
    http_dir = cache_root / "http" if cache_root is not None else None

    groups: list[dict] = []
    if http_dir is not None and http_dir.is_dir():
        candidates = sorted(
            http_dir.glob("*trade2_data_stats*.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        for path in candidates:
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            data = raw.get("data") if isinstance(raw, dict) else None
            if not isinstance(data, dict):
                data = raw
            found = data.get("result") if isinstance(data, dict) else None
            if isinstance(found, list) and found:
                groups = found
                break

    if groups:
        _merge_official_groups(bundle, groups)
    else:
        # Still apply the tooltip-text aliases when no live cache is available.
        _merge_official_groups(bundle, [])

    # Official stats changed after the bundle was loaded; drop any cached
    # case-folded lookup tables for this process.
    _CASEFOLD_BUNDLE_CACHE.pop(id(bundle), None)
    return bundle
