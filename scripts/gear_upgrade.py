"""Find live trade2 upgrades for the latest synced character and measure them in PoB2.

The workflow this script automates:
  1. read the latest synced character snapshot (reports/ninja_sync.json + ninja_charN.xml);
  2. load it in headless PoB2 on the requested main skill with campaign config;
  3. search live Trade2 under the user's remaining currency budget (ex/regal/alch),
     optionally filtered by --stat / --base / --unique;
  4. pre-rank listings heuristically, then measure the shortlist with PoB2 what-if;
  5. print/save the measured upgrades with direct trade links to each listing.

Run with the project venv, e.g.:
  POE2BRAIN_CACHE_DIR=".cache" \
  uv run --project <POE2BRAIN_HOME> python -I scripts/gear_upgrade.py \
    --budget "7regal,6alch" --equip Belt --objective res --stat "res>=30"

  # if no slot is given, a sensible list of slots is scanned for the chosen objective
  ... gear_upgrade.py --budget "3ex" --objective dps

League, paths, default slot and main skill come from `poe2_config` (`.env`).
"""
import argparse
import base64
import datetime as dt
import gzip
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_config as C  # noqa: E402
import sniper_lib as L  # noqa: E402
import sniper_stages as S  # noqa: E402
from trade_pacer import (  # noqa: E402
    DEFAULT_RATE_LIMITS,
    TradeSearchPacer,
    parse_rate_windows,
)
from trade_find import flat_stats, resolve_stat, item_category, SLOT_CATEGORY  # noqa: E402
from poe2brain.trade.link_builder import build_trade_link  # noqa: E402
from poe2brain.trade.trade2_client import Trade2Client, build_trade_url  # noqa: E402

ROOT = C.root()
REPORTS = C.reports_dir()
CURRENCIES = ("exalted", "chaos", "regal", "alch")

SLOT_ALIASES = {
    "helmet": "Helmet", "helm": "Helmet", "шлем": "Helmet", "шапка": "Helmet",
    "body armour": "Body Armour", "body armor": "Body Armour", "body": "Body Armour",
    "chest": "Body Armour", "броня": "Body Armour", "нагрудник": "Body Armour",
    "gloves": "Gloves", "перчатки": "Gloves",
    "boots": "Boots", "сапоги": "Boots",
    "belt": "Belt", "пояс": "Belt",
    "amulet": "Amulet", "амулет": "Amulet",
    "weapon 1": "Weapon 1", "bow": "Weapon 1", "лук": "Weapon 1",
    "weapon 2": "Weapon 2", "quiver": "Weapon 2", "колчан": "Weapon 2",
    "ring 1": "Ring 1", "ring": "Ring 1", "кольцо": "Ring 1", "кольцо 1": "Ring 1",
    "ring 2": "Ring 2", "кольцо 2": "Ring 2",
    "flask 1": "Flask 1", "flask": "Flask 1", "фласк": "Flask 1",
}

DEFAULT_SLOTS = {
    "dps": ["Weapon 1", "Weapon 2", "Gloves", "Ring 1", "Ring 2", "Amulet"],
    "mana": ["Ring 1", "Ring 2", "Amulet", "Helmet", "Belt", "Boots"],
    "res": ["Helmet", "Body Armour", "Gloves", "Boots", "Belt", "Amulet", "Ring 1", "Ring 2"],
    "ehp": ["Helmet", "Body Armour", "Gloves", "Boots", "Belt", "Amulet", "Ring 1", "Ring 2"],
    "balanced": ["Helmet", "Body Armour", "Gloves", "Boots", "Belt", "Amulet", "Ring 1", "Ring 2"],
}

STAT_KEYS = (
    "total_dps", "total_ehp", "life", "energy_shield", "evasion", "evade_chance",
    "fire_resist", "cold_resist", "lightning_resist", "chaos_resist",
    "fire_resist_overcap", "cold_resist_overcap", "lightning_resist_overcap",
    "mana", "mana_net_sustain", "mana_sustainable", "spirit_total", "spirit_reserved",
    "attributes_met", "str_total", "dex_total", "int_total", "req_str", "req_dex", "req_int",
    "attack_cast_speed", "crit_chance", "crit_multiplier", "movement_speed_mod",
    "phys_max_hit", "fire_max_hit", "cold_max_hit", "lightning_max_hit", "chaos_max_hit",
)


def log(*a):
    print(*a, flush=True)


def extract(a):
    return {k: a.get(k) for k in STAT_KEYS}


def norm_cur(word):
    w = word.lower().replace("ё", "е")
    if w in ("ex", "exa", "exalted", "exalts", "возвышение", "возвышения", "возвышений",
             "экзальт", "экзальты", "екз"):
        return "exalted"
    if w in ("chaos", "c", "chaoses", "хаос", "хаоса", "хаосов"):
        return "chaos"
    if w in ("regal", "reg", "regals", "царь", "царя", "царей", "регал", "регалы", "рег"):
        return "regal"
    if w in ("alch", "alchemy", "alchs", "алхимия", "алхимии", "алхимий", "алх"):
        return "alch"
    return None


def parse_budget(args):
    budgets = {c: 0.0 for c in CURRENCIES}
    if args.budget:
        found = False
        for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*([A-Za-zА-Яа-яЁё]+)", args.budget):
            amount = float(m.group(1).replace(",", "."))
            cur = norm_cur(m.group(2))
            if cur is None:
                raise SystemExit(f"unknown currency in --budget: {m.group(0)!r}")
            budgets[cur] += amount
            found = True
        if not found:
            raise SystemExit("could not parse --budget; use e.g. '7regal,6alch'")
    for attr, cur in (("ex", "exalted"), ("chaos", "chaos"), ("regal", "regal"), ("alch", "alch")):
        val = getattr(args, attr)
        if val is not None:
            budgets[cur] = float(val)
    result = {c: v for c, v in budgets.items() if v > 0}
    if not result:
        raise SystemExit("budget is empty: pass --budget '7regal,6alch' or --ex/--regal/--alch")
    return result


def canonical_slot(raw):
    if not raw:
        return None
    key = raw.strip().lower()
    return SLOT_ALIASES.get(key, raw.strip())


def parse_equip_args(raw_values):
    slots = []
    for raw in raw_values or []:
        for part in str(raw).split(","):
            part = part.strip()
            if not part or part.lower() == "any":
                continue
            slot = canonical_slot(part)
            if slot and slot not in slots:
                slots.append(slot)
    return slots


def format_price(amount, cur):
    if abs(amount - round(amount)) < 1e-9:
        return f"{int(round(amount))} {cur}"
    return f"{amount:g} {cur}"


def latest_snapshot():
    """Return (slot, xml_path, sync_data) for the latest synced character."""
    sync_path = REPORTS / "ninja_sync.json"
    sync_data = {}
    if sync_path.exists():
        try:
            sync_data = json.loads(sync_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            sync_data = {}
    slot = ((sync_data.get("snapshot") or {}).get("slot")
            or sync_data.get("slot"))
    if slot:
        p = REPORTS / f"{slot}.xml"
        if p.exists():
            return slot, p, sync_data
    snaps = sorted(
        REPORTS.glob("ninja_char*.xml"),
        key=lambda p: int(m.group(1)) if (m := re.search(r"ninja_char(\d+)", p.name)) else -1,
    )
    if not snaps:
        raise SystemExit("no character snapshot found in reports/; run scripts/ninja_sync.py first")
    p = snaps[-1]
    return p.stem, p, sync_data


def level_from_xml(xml_text):
    root = ET.fromstring(xml_text)
    b = root.find("Build")
    if b is None:
        raise SystemExit("snapshot XML has no <Build> element")
    return int(b.get("level") or 1)


def campaign_penalty(level):
    if level <= 14:
        return 0
    if level <= 29:
        return -10
    if level <= 44:
        return -20
    if level <= 54:
        return -30
    if level <= 60:
        return -40
    if level <= 68:
        return -50
    return -60


def load_character(svc, slot, xml_text, main_skill, level):
    L.load(svc, slot, xml_text)
    initial = svc.get_stats(slot=slot)
    saved = L.summary(initial)
    groups = saved.get("skill_groups") or {}
    chosen = None
    if main_skill:
        for k, v in groups.items():
            if v == main_skill:
                chosen = int(k)
                break
        if chosen is None:
            raise SystemExit(
                f"main skill {main_skill!r} not found in snapshot groups: "
                + ", ".join(f"g{k}={v}" for k, v in groups.items())
            )
        svc.bridge.call("load_build_xml", {
            "slot": slot, "xml": xml_text, "name": slot, "skillGroup": chosen,
        })
    cfg = S.stage_config(level)
    cfg.update({
        "enemyIsBoss": "None",
        "enemyDistance": 10,
        "conditionEnemyShocked": False,
        "resistancePenalty": campaign_penalty(level),
    })
    svc.set_config(cfg, slot=slot)
    base = extract(svc.get_stats(slot=slot).model_dump(mode="json"))
    return base, cfg, chosen, groups


def resolve_equip_category(svc, slot, equip, override):
    if override:
        return override
    if equip in SLOT_CATEGORY:
        return SLOT_CATEGORY[equip]
    cat = item_category(svc, slot, equip)
    if cat:
        return cat
    # fallback by slot name
    for key, value in SLOT_CATEGORY.items():
        if key.lower() == equip.lower():
            return value
    raise SystemExit(f"cannot derive trade category for slot {equip!r}; pass --category")


def row_from_listing(l):
    return {
        "name": l.item_name or "",
        "base": l.base_type or "",
        "price_amount": l.price_amount,
        "price_currency": l.price_currency,
        "price_exalted": l.price_exalted,
        "req_level": l.required_level,
        "ilvl": l.item_level,
        "online": l.online,
        "sale_type": str(l.sale_type),
        "listing_id": l.listing_id,
        "account": l.account_name,
        "mods": list(l.mod_lines),
        "pob_text": l.pob_item_text,
    }


def parse_mods(mods):
    txt = "\n".join(mods or [])

    def num(pattern):
        return sum(float(x) for x in re.findall(pattern, txt, re.I))

    def ints(pattern):
        return [int(x) for x in re.findall(pattern, txt, re.I)]

    added = []
    for a, b in re.findall(r"Adds\s+(\d+)\s+to\s+(\d+).*?Damage to Attacks", txt, re.I):
        added.append((int(a) + int(b)) / 2.0)
    inc_dmg = num(r"(\d+)% increased .*?Damage")
    skill_levels = sum(int(x) for x in re.findall(
        r"\+(\d+) to Level of all .*? Skills", txt, re.I))
    return {
        "life": num(r"\+(\d+) to maximum Life"),
        "mana": num(r"\+(\d+) to maximum Mana"),
        "es": num(r"\+(\d+) to maximum Energy Shield") + num(r"(\d+)% increased Energy Shield") * 2,
        "evasion_flat": num(r"\+(\d+) to Evasion Rating"),
        "evasion_pct": num(r"(\d+)% increased Evasion Rating"),
        "armour": num(r"\+(\d+) to Armour") + num(r"(\d+)% increased Armour") * 2,
        "fire_res": num(r"\+(\d+)% to Fire Resistance"),
        "cold_res": num(r"\+(\d+)% to Cold Resistance"),
        "light_res": num(r"\+(\d+)% to Lightning Resistance"),
        "chaos_res": num(r"\+(\d+)% to Chaos Resistance"),
        "all_res": num(r"\+(\d+)% to all Elemental Resistances"),
        "movespeed": num(r"(\d+)% increased Movement Speed"),
        "attack_speed": num(r"(\d+)% increased Attack Speed"),
        "cast_speed": num(r"(\d+)% increased Cast Speed"),
        "crit": num(r"(\d+)% increased Critical Hit Chance") + num(r"(\d+)% increased Critical Damage Bonus"),
        "added_dmg_avg": sum(added),
        "added_dmg_lines": len(added),
        "inc_dmg": inc_dmg,
        "skill_levels": skill_levels,
        "str": num(r"\+(\d+) to Strength"),
        "dex": num(r"\+(\d+) to Dexterity"),
        "int": num(r"\+(\d+) to Intelligence"),
        "spirit": num(r"\+(\d+) to Spirit"),
        "accuracy": num(r"\+(\d+) to Accuracy Rating"),
        "regen": num(r"(\d+(?:\.\d+)?) Life Regeneration per second"),
        "mana_regen": num(r"(\d+)% increased Mana Regeneration Rate"),
        "flask_mana": num(r"(\d+)% increased Flask Mana Recovery rate")
                     + num(r"(\d+)% increased Mana Recovery from Flasks"),
        "flask_life": num(r"(\d+)% increased Flask Life Recovery rate")
                      + num(r"(\d+)% increased Life Recovery from Flasks"),
        "leech_mana": num(r"Leeches (\d+(?:\.\d+)?)% of Physical Damage as Mana"),
        "cost_reduction": num(r"(\d+)% reduced Mana Cost"),
        "res_raw": ints(r"\+(\d+)% to .*?Resistance"),
    }


def heuristic_score(h, base, objective):
    # Resistance weighted by how much it is missing on the current character.
    def res_weight(cur_res, val):
        missing = max(0.0, 75.0 - float(cur_res or 0))
        return val * (1.0 + 2.0 * missing / 75.0)

    rscore = (
        res_weight(base.get("fire_resist"), h["fire_res"] + h["all_res"])
        + res_weight(base.get("cold_resist"), h["cold_res"] + h["all_res"])
        + res_weight(base.get("lightning_resist"), h["light_res"] + h["all_res"])
        + h["chaos_res"] * 0.5
    )
    ev = h["evasion_flat"] * 0.25 + h["evasion_pct"] * 1.5
    defense = (
        h["life"] * 1.5 + rscore * 1.4 + ev * 0.8 + h["es"] * 1.1
        + h["armour"] * 0.05 + h["regen"] * 2.0 + h["movespeed"] * 0.8
        + h["spirit"] * 0.8
    )
    dmg = (
        h["added_dmg_avg"] * 1.5 + h["added_dmg_lines"] * 8.0
        + h["inc_dmg"] * 0.5 + h["attack_speed"] * 2.0 + h["cast_speed"] * 1.5
        + h["crit"] * 0.8 + h["skill_levels"] * 15.0 + h["accuracy"] * 0.05
    )
    mana = (
        h["mana"] * 0.7 + h["mana_regen"] * 2.0 + h["flask_mana"] * 2.0
        + h["leech_mana"] * 30.0 + h["cost_reduction"] * 10.0 + h["flask_life"] * 0.5
    )
    if objective == "dps":
        return dmg * 2.0 + defense * 0.25 + mana * 0.2
    if objective == "ehp":
        return defense * 2.0 + dmg * 0.1
    if objective == "res":
        return rscore * 4.0 + defense * 0.5 + dmg * 0.1
    if objective == "mana":
        return mana * 2.0 + defense * 0.6 + dmg * 0.3
    return defense + dmg * 0.8 + mana * 0.5


def encode_trade_state(query):
    """Encode a Trade2 query as the gzip+base64url state token used in web URLs."""
    raw = json.dumps(query, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return base64.urlsafe_b64encode(gzip.compress(raw, mtime=0)).decode("ascii").rstrip("=")


def make_listing_url(row, args, max_level):
    text = row.get("pob_text") or ""
    m = re.search(r"^Rarity:\s*(\w+)", text, re.M)
    rarity = (m.group(1).lower() if m else "rare")
    if rarity not in ("normal", "magic", "rare", "unique"):
        rarity = "rare"
    q = {
        "status": {"option": "securable"},
        "stats": [{"type": "and", "filters": []}],
        "filters": {
            "type_filters": {"filters": {"rarity": {"option": rarity}}},
            "req_filters": {"filters": {"lvl": {"max": max_level}}},
            "trade_filters": {"filters": {
                "price": {
                    "option": row["price_currency"],
                    "min": int(row["price_amount"]) if float(row["price_amount"]).is_integer()
                    else row["price_amount"],
                    "max": int(row["price_amount"]) if float(row["price_amount"]).is_integer()
                    else row["price_amount"],
                },
                "account": {"input": row.get("account") or ""},
            }},
        },
    }
    if rarity == "unique":
        q["name"] = row.get("name") or args.unique or ""
        if row.get("base"):
            q["type"] = row["base"]
    elif row.get("base"):
        q["type"] = row["base"]
    return build_trade_url(args.league, encode_trade_state(q))


def score_measured(v, base, objective):
    d0 = base.get("total_dps") or 1.0
    e0 = base.get("total_ehp") or 1.0
    dps_pct = ((v.get("total_dps") or 0.0) / d0 - 1.0) * 100.0
    ehp_pct = ((v.get("total_ehp") or 0.0) / e0 - 1.0) * 100.0

    def missing(a):
        return sum(max(0.0, 75.0 - float(a.get(k) or 0.0)) for k in
                   ("fire_resist", "cold_resist", "lightning_resist"))

    missing_gain = missing(base) - missing(v)
    mana_delta = float(v.get("mana_net_sustain") or 0.0) - float(base.get("mana_net_sustain") or 0.0)
    mana_max_delta = float(v.get("mana") or 0.0) - float(base.get("mana") or 0.0)
    if objective == "dps":
        score = dps_pct + 0.15 * ehp_pct
    elif objective == "ehp":
        score = ehp_pct + max(0.0, missing_gain) * 0.5
    elif objective == "res":
        score = missing_gain * 4.0 + ehp_pct * 0.2 + dps_pct * 0.1
    elif objective == "mana":
        score = mana_delta * 4.0 + mana_max_delta * 0.05 + ehp_pct * 0.25 + dps_pct * 0.25
    else:
        score = 0.4 * dps_pct + 0.6 * ehp_pct + max(0.0, missing_gain) * 0.3
    return round(score, 2), round(dps_pct, 1), round(ehp_pct, 1), missing_gain


def search_listings(client, args, category, cur, amount, stat_specs, max_level, pacer=None):
    kwargs = dict(
        league=args.league, live=False, max_price=amount, price_currency=cur,
        category=category, base_type=args.base, unique_name=args.unique,
        rarity=args.rarity, max_level=max_level,
        stats=stat_specs or None,
        min_dps=args.min_dps, min_pdps=args.min_pdps, min_aps=args.min_aps,
        min_ev=args.min_ev, min_es=args.min_es, min_sockets=args.min_sockets,
    )
    kwargs = {k: v for k, v in kwargs.items() if v is not None}
    link = build_trade_link(**kwargs)
    payload = link.trade2_query
    if args.scan == "cheap":
        sorts = [{"price": "asc"}]
    elif args.scan == "rich":
        sorts = [{"price": "desc"}]
    else:
        sorts = [{"price": "asc"}, {"price": "desc"}]
    per_side = max(1, args.fetch // len(sorts))
    ids = []
    urls = []
    totals = []
    for sort in sorts:
        try:
            if pacer is not None:
                pacer.wait()
            resp = client.search(payload, league=args.league, securable_only=True, sort=sort)
        except Exception as e:  # noqa: BLE001
            L.log(f"  search {cur} {amount:g} {sort}: ERROR {type(e).__name__}: {e}")
            continue
        totals.append(resp.total)
        urls.append(resp.trade_url)
        ids.extend(resp.result[:per_side])
    ids = list(dict.fromkeys(ids))[:args.fetch]
    if not ids:
        return [], urls, max(totals) if totals else 0
    raw = client.fetch(ids)
    listings = client.parse_listings(raw, league=args.league)
    listings.sort(key=lambda x: x.price_exalted)
    rows = [row_from_listing(l) for l in listings]
    for row in rows:
        row["heuristic"] = parse_mods(row["mods"])
    return rows, urls, max(totals) if totals else 0


def format_result_line(idx, row, base):
    v = row.get("stats") or {}
    res = (f"{round(v.get('fire_resist') or 0)}/{round(v.get('cold_resist') or 0)}/"
           f"{round(v.get('lightning_resist') or 0)}/{round(v.get('chaos_resist') or 0)}")
    head = (f"#{idx:<2} {row['name']:<24} {row['base']:<16} "
            f"{format_price(row['price_amount'], row['price_currency'])} "
            f"attrs={row.get('attrs_met')} "
            f"dps={row.get('dps')} ({row.get('dps_pct'):+.1f}%) "
            f"ehp={row.get('ehp')} ({row.get('ehp_pct'):+.1f}%) "
            f"life={row.get('life')} ev={round(v.get('evasion') or 0)} "
            f"ev%={round(v.get('evade_chance') or 0)} res={res} "
            f"mana/s={row.get('mana_s')} score={row.get('score'):+.1f}")
    return head


def write_markdown(path, meta, slots_out):
    lines = [
        f"# Gear upgrade search — {meta['character']['name']} "
        f"(lvl {meta['character']['level']})",
        "",
        f"- Снапшот: `{meta['snapshot']}` · основной скилл: `{meta['main_skill']}`",
        f"- Бюджет: {', '.join(format_price(v, k) for k, v in meta['budget'].items())}",
        f"- Цель: `{meta['objective']}` · конфиг: кампания, resistancePenalty {meta['penalty']}",
        f"- Базовые статы: DPS {round(meta['base']['total_dps'] or 0):,} · "
        f"EHP {round(meta['base']['total_ehp'] or 0):,} · life {round(meta['base']['life'] or 0)} · "
        f"evasion {round(meta['base']['evasion'] or 0)} ({round(meta['base']['evade_chance'] or 0)}%) · "
        f"res {round(meta['base']['fire_resist'] or 0)}/{round(meta['base']['cold_resist'] or 0)}/"
        f"{round(meta['base']['lightning_resist'] or 0)}/{round(meta['base']['chaos_resist'] or 0)} · "
        f"mana/s {round(meta['base']['mana_net_sustain'] or 0, 2)}",
        "",
    ]
    for slot, data in slots_out.items():
        lines.append(f"## {slot}")
        if data.get("error"):
            lines.append(f"Ошибка: {data['error']}")
            lines.append("")
            continue
        lines.append(f"Найдено в поиске: {data.get('matches', 0)}; "
                     f"кандидатов проверено в PoB2: {len(data.get('results') or [])}.")
        if not data.get("results"):
            lines.append("Подходящих кандидатов в бюджете не найдено.")
            lines.append("")
            continue
        lines.append("")
        lines.append("| # | Предмет | База | Цена | DPS | EHP | Life | Evasion | Res F/C/L/C | Mana/s | Ссылка |")
        lines.append("|---|---|---|---:|---:|---:|---:|---:|---|---:|---|")
        for i, r in enumerate(data["results"], 1):
            v = r.get("stats") or {}
            res = (f"{round(v.get('fire_resist') or 0)}/{round(v.get('cold_resist') or 0)}/"
                   f"{round(v.get('lightning_resist') or 0)}/{round(v.get('chaos_resist') or 0)}")
            price = format_price(r["price_amount"], r["price_currency"])
            lines.append(
                f"| {i} | **{r['name']}** | {r['base']} | {price} | "
                f"{r.get('dps')} ({r.get('dps_pct'):+.1f}%) | "
                f"{r.get('ehp')} ({r.get('ehp_pct'):+.1f}%) | {r.get('life')} | "
                f"{round(v.get('evasion') or 0)} ({round(v.get('evade_chance') or 0)}%) | {res} | "
                f"{r.get('mana_s')} | [открыть лот]({r.get('link')}) |"
            )
        lines.append("")
        for i, r in enumerate(data["results"], 1):
            lines.append(f"**#{i} {r['name']}** — {', '.join(r.get('mods') or [])}")
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snapshot", help="snapshot XML path (default: latest from reports/ninja_sync.json)")
    ap.add_argument("--slot", help="PoB slot name (default: snapshot stem or POE2_SLOT)")
    ap.add_argument("--skill", help="main skill group to measure (default: POE2_MAIN_SKILL or ninja_sync main_skill)")
    ap.add_argument("--league", default=None, help="trade league (default: POE2_LEAGUE)")
    ap.add_argument("--equip", action="append", default=[],
                    help="slot(s) to upgrade, repeatable/comma-separated; omit for objective-based auto slots")
    ap.add_argument("--category", default=None, help="trade2 category override")
    ap.add_argument("--base", default=None, help="base type filter, e.g. Cultist Bow")
    ap.add_argument("--unique", default=None, help="unique item name filter")
    ap.add_argument("--rarity", default="rare", choices=["normal", "magic", "rare", "unique", "nonunique"])
    ap.add_argument("--budget", default=None,
                    help="available currency, e.g. '7regal,6alch' or '4ex 13regal 7alch'")
    ap.add_argument("--ex", type=float, default=None, help="exalted budget (overrides --budget)")
    ap.add_argument("--chaos", type=float, default=None, help="chaos budget (overrides --budget)")
    ap.add_argument("--regal", type=float, default=None, help="regal budget (overrides --budget)")
    ap.add_argument("--alch", type=float, default=None, help="alch budget (overrides --budget)")
    ap.add_argument("--objective", default="balanced", choices=["balanced", "dps", "ehp", "res", "mana"])
    ap.add_argument("--stat", action="append", default=[],
                    help='trade2 stat filter, e.g. "life>=35" or "res>=30"; repeatable')
    ap.add_argument("--min-dps", type=float, default=None)
    ap.add_argument("--min-pdps", type=float, default=None)
    ap.add_argument("--min-aps", type=float, default=None)
    ap.add_argument("--min-ev", type=int, default=None)
    ap.add_argument("--min-es", type=int, default=None)
    ap.add_argument("--min-sockets", type=int, default=None)
    ap.add_argument("--max-level", type=int, default=None)
    ap.add_argument("--scan", choices=["both", "cheap", "rich"], default="both",
                    help="fetch listings from cheap and/or near-budget side (default: both)")
    ap.add_argument("--fetch", type=int, default=40, help="listings fetched per currency")
    ap.add_argument("--eval", type=int, default=12, help="shortlist size measured in PoB2 per slot")
    ap.add_argument("--limit", type=int, default=8, help="results printed per slot")
    ap.add_argument("--sort", choices=["score", "price", "dps", "ehp"], default="score")
    ap.add_argument("--allow-broken-attrs", action="store_true",
                    help="include items where attributes_met becomes false")
    ap.add_argument("--list-only", action="store_true", help="search only, skip PoB2 what-if")
    ap.add_argument("--save", default=None, help="report basename (without extension)")
    ap.add_argument("--sleep", type=float, default=None,
                    help="pause between trade searches (default: POE2_REQUEST_DELAY or 0.3)")
    ap.add_argument("--rate-limits", default=DEFAULT_RATE_LIMITS,
                    help="Trade2 search caps as comma-separated limit:seconds "
                         f"sliding windows (default: {DEFAULT_RATE_LIMITS})")
    args = ap.parse_args()

    args.league = C.league(args.league)
    args.sleep = C.request_delay(args.sleep)
    budget = parse_budget(args)
    equip_list = parse_equip_args(args.equip)
    if not equip_list:
        equip_list = list(DEFAULT_SLOTS[args.objective])

    if args.snapshot:
        xml_path = Path(args.snapshot)
        slot = args.slot or C.poe2_slot() or xml_path.stem
        sync_data = {}
    else:
        snap_slot, xml_path, sync_data = latest_snapshot()
        slot = args.slot or C.poe2_slot() or snap_slot
    xml_text = xml_path.read_text(encoding="utf-8")
    level = level_from_xml(xml_text)
    main_skill = C.default_main_skill(args.skill, sync_data or None)
    if not main_skill:
        raise SystemExit("main skill is not set: pass --skill or set POE2_MAIN_SKILL in .env")
    max_level = args.max_level or level

    svc = L.service()
    log(f"character: slot={slot} snapshot={xml_path.name} level={level} skill={main_skill!r} "
        f"budget={budget}")
    if sync_data.get("model") and sync_data.get("model", {}).get("updatedUtc"):
        log(f"character model updatedUtc={sync_data['model'].get('updatedUtc')}")
    base, cfg, chosen, groups = load_character(svc, slot, xml_text, main_skill, level)
    log(f"base: skillGroup={chosen} dps={round(base.get('total_dps') or 0, 1)} "
        f"ehp={round(base.get('total_ehp') or 0, 1)} life={round(base.get('life') or 0)} "
        f"evasion={round(base.get('evasion') or 0)} ({round(base.get('evade_chance') or 0)}%) "
        f"res={round(base.get('fire_resist') or 0)}/{round(base.get('cold_resist') or 0)}/"
        f"{round(base.get('lightning_resist') or 0)}/{round(base.get('chaos_resist') or 0)} "
        f"mana/s={round(base.get('mana_net_sustain') or 0, 2)} "
        f"attrs={base.get('attributes_met')}")

    out_slots = {}
    pacer = TradeSearchPacer(
        windows=parse_rate_windows(args.rate_limits),
        state_path=C.cache_dir() / "trade_search_pacer.json",
        log=log,
    )
    with Trade2Client() as client:
        stat_specs = []
        if args.stat:
            stat_map = flat_stats(client)
            for spec in args.stat:
                tid, lo, hi, label = resolve_stat(spec, stat_map)
                stat_specs.append((tid, lo, hi))
                log(f"stat {spec!r} -> {tid} ({label}) min={lo} max={hi}")

        for equip in equip_list:
            log(f"\n=== {equip} ===")
            data_slot = {"results": [], "queries": [], "rejected_attrs": 0, "matches": 0}
            out_slots[equip] = data_slot
            try:
                category = resolve_equip_category(svc, slot, equip, args.category)
            except Exception as e:  # noqa: BLE001
                data_slot["error"] = f"category: {e}"
                log("ERROR", data_slot["error"])
                continue
            log(f"category={category}")

            rows = []
            seen = set()
            total_matches = 0
            for cur in CURRENCIES:
                amount = budget.get(cur)
                if not amount:
                    continue
                try:
                    got, urls, matches = search_listings(
                        client, args, category, cur, amount, stat_specs, max_level,
                        pacer=pacer)
                except Exception as e:  # noqa: BLE001
                    log(f"  {cur}: ERROR {type(e).__name__}: {e}")
                    data_slot.setdefault("search_errors", []).append(f"{cur}: {e}")
                    continue
                total_matches += matches
                data_slot["queries"].append({"currency": cur, "max": amount, "total": matches,
                                             "urls": urls})
                log(f"  {cur} <= {amount:g}: matches={matches} fetched={len(got)}")
                if args.sleep > 0 and cur != CURRENCIES[-1]:
                    time.sleep(args.sleep)
                for r in got:
                    if r["listing_id"] in seen:
                        continue
                    seen.add(r["listing_id"])
                    r["link"] = make_listing_url(r, args, max_level)
                    rows.append(r)
            data_slot["matches"] = total_matches

            if not rows:
                log("no listings")
                continue

            # Pre-rank with cheap heuristic so PoB2 only measures promising listings.
            for r in rows:
                r["heuristic_score"] = heuristic_score(r["heuristic"], base, args.objective)
            rows.sort(key=lambda r: -r["heuristic_score"])
            shortlist = rows[:max(1, args.eval)] if not args.list_only else rows[:args.limit]

            if args.list_only:
                data_slot["results"] = shortlist[:args.limit]
                for i, r in enumerate(data_slot["results"], 1):
                    log(f"#{i:<2} {r['name']} ({r['base']}) "
                        f"{format_price(r['price_amount'], r['price_currency'])} "
                        f"heur={r['heuristic_score']:.1f}")
                    log(f"     mods: {'; '.join(r['mods'])}")
                    log(f"     link: {r['link']}")
                continue

            evaluated = []
            for r in shortlist:
                try:
                    rep = svc.what_if(slot=slot, equip_items={equip: r["pob_text"]},
                                      set_config=cfg)
                    d = rep.model_dump(mode="json")
                    a = d.get("after_stats") or d.get("after") or {}
                    v = extract(a)
                    if not args.allow_broken_attrs and not v.get("attributes_met"):
                        data_slot["rejected_attrs"] += 1
                        log(f"  skip {r['name']}: attributes_met=false")
                        continue
                    score, dps_pct, ehp_pct, missing_gain = score_measured(
                        v, base, args.objective)
                    r.update({
                        "stats": v,
                        "attrs_met": v.get("attributes_met"),
                        "dps": round(v.get("total_dps") or 0),
                        "dps_pct": dps_pct,
                        "ehp": round(v.get("total_ehp") or 0),
                        "ehp_pct": ehp_pct,
                        "life": round(v.get("life") or 0),
                        "mana_s": round(v.get("mana_net_sustain") or 0, 2),
                        "missing_res_gain": round(missing_gain, 1),
                        "score": score,
                    })
                    evaluated.append(r)
                except Exception as e:  # noqa: BLE001
                    log(f"  PoB ERROR {r['name']}: {type(e).__name__}: {e}")
                    data_slot.setdefault("eval_errors", []).append(
                        {"name": r["name"], "id": r["listing_id"], "error": str(e)})

            if args.sort == "price":
                evaluated.sort(key=lambda r: r["price_exalted"])
            elif args.sort == "dps":
                evaluated.sort(key=lambda r: -r["dps"])
            elif args.sort == "ehp":
                evaluated.sort(key=lambda r: -r["ehp"])
            else:
                evaluated.sort(key=lambda r: -r["score"])
            data_slot["results"] = evaluated[:args.limit]
            data_slot["evaluated"] = evaluated

            log(f"evaluated={len(evaluated)} rejected_attrs={data_slot['rejected_attrs']} "
                f"shown={len(data_slot['results'])}")
            for i, r in enumerate(data_slot["results"], 1):
                log(format_result_line(i, r, base))
                log(f"     mods: {'; '.join(r['mods'])}")
                log(f"     link: {r['link']}")

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    tag = args.save or ("gear_upgrade_" + "_".join(
        re.sub(r"[^a-z0-9]+", "_", (x or "").lower()).strip("_") for x in equip_list) + "_" + stamp)
    meta = {
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "snapshot": str(xml_path),
        "slot": slot,
        "character": {
            "name": (sync_data.get("character") or ""),
            "account": sync_data.get("account") or "",
            "level": level,
            "updatedUtc": (sync_data.get("model") or {}).get("updatedUtc"),
        },
        "main_skill": main_skill,
        "main_skill_group": chosen,
        "config": {k: cfg.get(k) for k in (
            "enemyIsBoss", "enemyDistance", "conditionEnemyShocked", "resistancePenalty")},
        "penalty": cfg.get("resistancePenalty"),
        "budget": budget,
        "objective": args.objective,
        "equip": equip_list,
        "stats_filter": args.stat,
        "max_level": max_level,
        "base": base,
        "slots": out_slots,
    }
    report_json = REPORTS / f"{tag}.json"
    report_md = REPORTS / f"{tag}.md"
    report_json.parent.mkdir(parents=True, exist_ok=True)
    report_json.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    write_markdown(report_md, meta, out_slots)
    log(f"\nsaved {report_json}")
    log(f"saved {report_md}")


if __name__ == "__main__":
    main()
