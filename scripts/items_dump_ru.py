"""Parse a Russian PoE2 Ctrl+C item dump (multiple items separated by blank lines).

Writes reports/items_ru_parsed.json, reports/items_ru_summary.txt, reports/items_ru_templates.txt.
"""
import json
import re
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "F:/JAVA/POE2/docs/items.txt"
OUT = sys.argv[2] if len(sys.argv) > 2 else "F:/JAVA/POE2/reports/items_ru_parsed.json"

raw = open(SRC, encoding="utf-8").read().replace("\r\n", "\n")
blocks = re.split(r"\n\s*\n(?=Класс предмета:)", raw)

items = []
for b in blocks:
    lines = [l.rstrip() for l in b.strip().split("\n")]
    if not lines or not lines[0].startswith("Класс предмета:"):
        continue
    it = {"class": "", "rarity": "", "name": "", "base": "", "ilvl": None, "req": "",
          "quality": None, "sockets": None, "props": [], "implicits": [], "mods": [],
          "granted": [], "meta": []}
    phase = "head"
    name_lines = []
    cur_kind = None
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if s.startswith("--------"):
            if phase == "head":
                phase = "props"
            continue
        if phase == "head":
            if s.startswith("Класс предмета:"):
                it["class"] = s.split(":", 1)[1].strip()
            elif s.startswith("Редкость:"):
                it["rarity"] = s.split(":", 1)[1].strip()
            elif s:
                name_lines.append(s)
            continue
        if s.startswith("Требуется:"):
            it["req"] = s.split(":", 1)[1].strip()
            continue
        if s.startswith("Уровень предмета:"):
            it["ilvl"] = int(s.split(":", 1)[1].strip())
            continue
        if s.startswith("Качество:"):
            m = re.search(r"([+-]?\d+)%", s)
            if m:
                it["quality"] = int(m.group(1))
            it["props"].append(s)
            continue
        if s.startswith("Гнёзда:"):
            it["sockets"] = s.split(":", 1)[1].strip()
            it["props"].append(s)
            continue
        if s.startswith("{"):
            if s.startswith("{ Собственное свойство"):
                cur_kind = "implicit"
            else:
                cur_kind = "mod"
                it["meta"].append(s)
            continue
        if s.startswith("Дарует умение") or s.startswith("Дарует:"):
            it["granted"].append(s)
            cur_kind = None
            continue
        if it["ilvl"] is None:
            it["props"].append(s)
            continue
        if cur_kind == "implicit":
            it["implicits"].append(s)
        else:
            it["mods"].append(s)
    if len(name_lines) >= 2:
        it["name"], it["base"] = name_lines[0], name_lines[1]
    elif name_lines:
        it["name"] = name_lines[0]
        it["base"] = name_lines[0]
    items.append(it)

NUM = re.compile(r"\d+(?:\.\d+)?(?:\(\d+(?:\.\d+)?-\d+(?:\.\d+)?\))?")


def norm(t):
    return NUM.sub("#", t)


skels = {}
for it in items:
    for t in it["mods"] + it["implicits"]:
        skels[norm(t)] = skels.get(norm(t), 0) + 1

json.dump(items, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open("F:/JAVA/POE2/reports/items_ru_templates.txt", "w", encoding="utf-8") as fh:
    for k, v in sorted(skels.items(), key=lambda kv: (-kv[1], kv[0])):
        fh.write(f"{v:>3}  {k}\n")
with open("F:/JAVA/POE2/reports/items_ru_summary.txt", "w", encoding="utf-8") as fh:
    for i, it in enumerate(items):
        fh.write(f"#{i:<2} [{it['rarity']}] {it['name']} | {it['base']} | {it['class']} | ilvl {it['ilvl']} | {it['req']}\n")
        for p in it["props"]:
            fh.write(f"      prop: {p}\n")
        for l in it["implicits"]:
            fh.write(f"      imp: {l}\n")
        for g in it["granted"]:
            fh.write(f"      granted: {g}\n")
        for m in it["mods"]:
            fh.write(f"      {m}\n")
print("items", len(items))
