"""Save the complete ConquestCapped Ranger leveling guide to docs/.

Fetches the article HTML and the data behind its embedded widgets (skills by level,
ascendancy order, passive tree codes, gear sets, six-act campaign checklist) and
renders a single Markdown document with all tables, tabs, FAQ and decoded widget data.

  python -I F:/JAVA/POE2/scripts/save_ranger_leveling_guide.py
"""
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup

URL = "https://conquestcapped.com/guides/path-of-exile-2/ranger-leveling/"
TOOLS = "https://wowforevertools.vercel.app"
ROOT = Path("F:/JAVA/POE2")
CACHE = ROOT / ".cache" / "guide_ranger_leveling"
OUT = ROOT / "docs" / "ranger_leveling_conquestcapped.md"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

SLOT_NAMES = {
    "w1": "Weapon 1", "o1": "Offhand 1", "helm": "Helmet", "body": "Body Armour",
    "glov": "Gloves", "boot": "Boots", "belt": "Belt", "amu": "Amulet",
    "r1": "Ring 1", "r2": "Ring 2",
    "j1": "Jewel 1", "j2": "Jewel 2", "j3": "Jewel 3",
}
EL_NAMES = {"fire": "Fire", "cold": "Cold", "lightning": "Lightning", "chaos": "Chaos"}
GEM_NAMES = {"skill": "Uncut Skill Gem", "support": "Uncut Support Gem",
             "spirit": "Uncut Spirit Gem"}


def fetch(url):
    CACHE.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", url.split("://", 1)[1])[-180:]
    path = CACHE / name
    if not path.exists():
        import gzip
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            if r.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == bytes([0x1f, 0x8b]):
                try:
                    raw = gzip.decompress(raw)
                except OSError:
                    pass
            path.write_bytes(raw)
    return path.read_text(encoding="utf-8")


def collapse(s):
    return re.sub(r"[ \t\r\n]+", " ", s).strip()


def inline(node, base=URL):
    """Render an HTML fragment as inline Markdown."""
    if isinstance(node, str):
        return node
    name = node.name
    if name in ("script", "style", "svg", "button"):
        return ""
    if name == "br":
        return " "
    if name == "a":
        text = collapse(node.get_text(" ", strip=True))
        href = node.get("href")
        if href and not href.startswith("#"):
            return f"[{text}]({urllib.parse.urljoin(base, href)})"
        return text
    if name in ("b", "strong"):
        text = collapse("".join(inline(c, base) for c in node.children))
        return f"**{text}**" if text else ""
    if name in ("i", "em"):
        text = collapse("".join(inline(c, base) for c in node.children))
        return f"*{text}*" if text else ""
    if name == "code":
        return f"`{collapse(node.get_text())}`"
    return "".join(inline(c, base) for c in node.children)


def cell_md(td, base):
    s = collapse(inline(td, base))
    return s.replace("|", "\\|")


def table_md(table, base):
    rows = table.find_all("tr")
    if not rows:
        return []
    out = []
    header = None
    body_rows = []
    for tr in rows:
        cells = tr.find_all(["th", "td"], recursive=False)
        vals = [cell_md(c, base) for c in cells]
        if tr.find_parent("thead") or (header is None and tr.find("th") and not tr.find("td")):
            header = vals
        else:
            body_rows.append(vals)
    if header is None:
        header = body_rows.pop(0) if body_rows else []
    ncol = len(header)
    out.append("| " + " | ".join(header) + " |")
    out.append("| " + " | ".join(["---"] * ncol) + " |")
    for vals in body_rows:
        vals = vals + [""] * (ncol - len(vals))
        out.append("| " + " | ".join(vals[:ncol]) + " |")
    return ["", *out, ""]


def reward_label(r):
    k = r.get("k")
    if k == "pp":
        return f"+{r['n']} Passive Points"
    if k == "res":
        return f"+{r['n']}% {EL_NAMES.get(r.get('el'), r.get('el', ''))} Res"
    if k == "spirit":
        return f"+{r['n']} Spirit"
    if k == "life":
        return f"+{r['n']}{'%' if r.get('pct') else ''} Life"
    if k == "mana":
        return f"+{r['n']}% Mana"
    if k == "charm":
        return f"+{r['n']} Charm Slot" + ("s" if r["n"] != 1 else "")
    if k == "gem":
        s = GEM_NAMES.get(r.get("g"), str(r.get("g", "Gem")))
        if r.get("lvl"):
            s += f" Lv{r['lvl']}"
        if r.get("first"):
            s += " (first kill)"
        return s
    s = r.get("t") or r.get("k") or ""
    if k == "choice":
        s += " (choice)"
    return s


def rich(text):
    text = re.sub(r"\{(\w+):([^}]+)\}", lambda m: m.group(2), text)
    return text


def summary_line(zones):
    total = {"pp": 0, "spirit": 0, "life": 0, "lifePct": 0, "mana": 0, "charm": 0,
             "choice": 0, "gem": 0}
    res = {}
    asc = []
    for z in zones:
        for s in z.get("steps", []):
            for r in s.get("rewards", []):
                k = r.get("k")
                if k == "res":
                    res[r["el"]] = res.get(r["el"], 0) + r["n"]
                elif k in ("choice", "gem"):
                    total[k] += 1
                elif k == "asc":
                    if r.get("pts"):
                        asc.append(r["t"])
                elif k == "life" and r.get("pct"):
                    total["lifePct"] += r["n"]
                elif k in total:
                    total[k] += r["n"]
    bits = []
    if total["pp"]:
        bits.append(f"+{total['pp']} Passive Points")
    for el in ("fire", "cold", "lightning", "chaos"):
        if res.get(el):
            bits.append(f"+{res[el]}% {EL_NAMES[el]} Res")
    for k, label in (("spirit", "Spirit"), ("life", "Life"), ("mana", "% Mana"),
                     ("charm", "Charm Slot")):
        if total[k]:
            bits.append(f"+{total[k]} {label}")
    if total["lifePct"]:
        bits.append(f"+{total['lifePct']}% Life")
    if total["choice"]:
        bits.append(f"{total['choice']} choice reward" + ("s" if total["choice"] > 1 else ""))
    if total["gem"]:
        bits.append(f"{total['gem']} uncut gem" + ("s" if total["gem"] > 1 else ""))
    bits += asc
    return "; ".join(bits)


def skills_md(state):
    parts = [p.strip() for p in state.split(" | ")]
    items = []
    stages = []
    for p in parts:
        if p.startswith("Priority:"):
            items.append(("priority", p))
        elif "~" in p:
            title, first = p.split("~", 1)
            items.append(("stage", title, [first]))
        elif items:
            last = items[-1]
            if last[0] != "stage":
                items.append(("stage", "Notes", [p]))
            else:
                last[2].append(p)
        else:
            items.append(("note", p))
    out = []
    for it in items:
        if it[0] == "priority":
            out += ["", f"**{it[1]}**", ""]
        elif it[0] == "note":
            out += ["", f"**{it[1]}**", ""]
        else:
            _, title, entries = it
            out += ["", f"#### {title}"]
            for e in entries:
                if ": " in e:
                    skill, supp = e.split(": ", 1)
                    out.append(f"- **{skill}**: {supp}")
                else:
                    out.append(f"- {e}")
            out.append("")
    return out


def ascendancy_md(state):
    q = dict(urllib.parse.parse_qsl(state))
    asc = q.get("asc", "")
    order = [x.strip() for x in q.get("order", "").split(",") if x.strip()]
    out = [f"**Ascendancy:** {asc}", ""]
    for i, n in enumerate(order, 1):
        out.append(f"{i}. {n}")
    return out


def tree_md(state):
    out = []
    for stage in state.split("|"):
        if "~" not in stage:
            continue
        title, code = stage.split("~", 1)
        out += [f"#### {title}", "", "```", code.strip(), "```", ""]
    return out


def gear_item_md(key, item):
    slot = SLOT_NAMES.get(key, key)
    if "u" in item:
        return f"- **{slot}:** {item['u']} *(unique)*"
    line = f"- **{slot}:**"
    if item.get("n"):
        line += f" {item['n']}"
    meta = []
    if item.get("r"):
        meta.append(item["r"])
    if item.get("b"):
        meta.append(f"base: {item['b']}")
    if item.get("d"):
        meta.append(f"defence: {item['d']}")
    if item.get("k"):
        meta.append(f"type: {item['k']}")
    if meta:
        line += f" *({', '.join(meta)})*"
    mods = item.get("m") or []
    if mods:
        line += " — " + "; ".join(mods)
    return line


def gear_md(state):
    if state.startswith("G"):
        state = state[1:]
    state = state.lstrip("0123456789")
    state += "=" * (-len(state) % 4)
    import base64
    data = json.loads(base64.urlsafe_b64decode(state))
    active = data.get("a")
    head = f"**Gear plan:** {data.get('t', '')}"
    if active is not None:
        head += f" (active stage index: {active})"
    out = [head]
    for st in data.get("st", []):
        out += ["", f"#### {st.get('l', '')}"]
        for key, item in st.get("s", {}).items():
            out.append(gear_item_md(key, item))
    return out


def leveling_md():
    index = json.loads(fetch(f"{TOOLS}/data/poe2/leveling.json"))
    out = [
        "Данные встроенного чек-листа кампании (`poe2-leveling`), акты 1–6. "
        "Это общий чек-лист кампании PoE 2, подключённый на странице гайда.",
    ]
    for a in index.get("acts", []):
        if a.get("soon"):
            continue
        n = a["act"]
        data = json.loads(fetch(f"{TOOLS}/data/poe2/leveling/act{n}.json"))
        zones_total = len(data.get("zones", []))
        steps_total = sum(len(z.get("steps", [])) for z in data.get("zones", []))
        out += ["", f"### Act {n} — {data.get('region', '')}",
                f"*{zones_total} zones, {steps_total} steps*"]
        summ = summary_line(data.get("zones", []))
        if summ:
            out += ["", f"**Act total:** {summ}"]
        for z in data.get("zones", []):
            flags = []
            if z.get("wp"):
                flags.append("Waypoint")
            if z.get("town"):
                flags.append("Town")
            if z.get("opt"):
                flags.append("Optional")
            if z.get("visit"):
                flags.append(f"visited {z['visit']}x")
            lvl = f" — lvl {z['lvl']}" if z.get("lvl") else ""
            fl = f" *({', '.join(flags)})*" if flags else ""
            out += ["", f"#### {z['zone']}{lvl}{fl}"]
            for s in z.get("steps", []):
                tags = []
                if s.get("opt"):
                    tags.append("optional")
                if s.get("town"):
                    tags.append("town")
                prefix = f"[{', '.join(tags)}] " if tags else ""
                line = f"- {prefix}{rich(s.get('t', ''))}"
                rewards = [reward_label(r) for r in s.get("rewards", [])]
                extra = []
                if s.get("cue"):
                    extra.append("Hint: " + rich(s["cue"]).rstrip("."))
                if rewards:
                    extra.append("Rewards: " + "; ".join(rewards))
                if extra:
                    line += " — " + ". ".join(extra) + "."
                out.append(line)
    return out


def render_block(node, base, out):
    """Convert one block-level element to Markdown lines appended to out."""
    if isinstance(node, str):
        txt = collapse(node)
        if txt:
            out.append(txt)
        return
    name = node.name
    classes = node.get("class") or []
    if name in ("script", "style", "svg"):
        return
    if "article-banner" in classes:
        return
    if node.get("data-forever-tool"):
        tool = node["data-forever-tool"]
        state = node.get("data-state") or ""
        if tool == "poe2-skills":
            out += ["", "*[Embedded widget: Path of Exile 2 skill gems by level]*", ""]
            out += skills_md(state)
            out.append("")
        elif tool == "poe2-ascendancy":
            out += ["", "*[Embedded widget: ascendancy pick order]*", ""]
            out += ascendancy_md(state)
            out.append("")
        elif tool == "poe2-tree":
            out += ["", "*[Embedded widget: passive tree by level range — planner codes]*", ""]
            out += tree_md(state)
        elif tool == "poe2-gear":
            out += ["", "*[Embedded widget: staged gear plan]*", ""]
            out += gear_md(state)
            out.append("")
        elif tool == "poe2-leveling":
            out += ["", "*[Embedded widget: Path of Exile 2 campaign leveling checklist — "
                    "full zone-by-zone content in Appendix A below]*", ""]
        else:
            out += ["", f"*[Embedded widget: {tool} ({state})]*", ""]
        return
    if name in ("h2", "h3", "h4"):
        level = {"h2": "##", "h3": "###", "h4": "####"}[name]
        out += ["", f"{level} {collapse(inline(node, base))}", ""]
        return
    if name == "p":
        cls = node.get("class") or []
        if "tabs__title" in cls:
            return
        txt = collapse(inline(node, base))
        if not txt:
            return
        if txt.startswith('"ts:') or txt.startswith('"ts:'):
            out += ["", "```", txt, "```", ""]
        else:
            out += [txt, ""]
        return
    if name == "hr":
        out += ["---", ""]
        return
    if name == "img":
        alt = node.get("alt") or ""
        src = node.get("src") or ""
        if src:
            out += ["", f"![{alt}]({urllib.parse.urljoin(base, src)})", ""]
        return
    if name == "ul" or name == "ol":
        out.append("")
        for i, li in enumerate(node.find_all("li", recursive=False), 1):
            txt = collapse(inline(li, base))
            if txt:
                out.append(f"- {txt}")
        out.append("")
        return
    if name == "table":
        out += table_md(node, base)
        return
    if name == "details":
        summ = node.find("summary")
        q = collapse(summ.get_text(" ", strip=True)) if summ else ""
        out += ["", f"**{q}**", ""]
        for ch in node.children:
            if ch is summ:
                continue
            render_block(ch, base, out)
        return
    if "tabs" in classes:
        title = node.select_one(".tabs__title")
        if title:
            out += ["", f"*{collapse(title.get_text(' ', strip=True))}*", ""]
        labels = [b.get_text(" ", strip=True) for b in node.select(".tabs__tab")]
        panels = node.select(".tabs__panel")
        for i, panel in enumerate(panels):
            label = labels[i] if i < len(labels) else f"Tab {i + 1}"
            level = "####" if labels == ["Choices", "Skill Points", "Character Upgrades"] else "###"
            out += ["", f"{level} {label}", ""]
            render_block(panel, base, out)
        return
    if "article__description" in classes or "tabs__panel" in classes or \
            "tabs__panel-content" in classes or name == "div":
        for ch in node.children:
            render_block(ch, base, out)
        return
    txt = collapse(inline(node, base))
    if txt:
        out += [txt, ""]


def main():
    html = fetch(URL)
    soup = BeautifulSoup(html, "html.parser")
    art = soup.select_one(".article__content")
    title = collapse(art.select_one(".article__title").get_text(" ", strip=True))
    meta = art.select_one(".article__meta")
    updated = collapse(meta.get_text(" ", strip=True)) if meta else ""
    body = art.select_one("div.article__description")
    out = [
        f"# {title}",
        "",
        f"> Источник: [{URL}]({URL})  ",
        f"> Автор и дата (со страницы): {updated}  ",
        f"> Сохранено: 2026-12-18. Полный текст статьи с таблицами, вкладками, FAQ "
        f"и расшифрованными данными встроенных интерактивных блоков.",
        "",
    ]
    for ch in body.children:
        render_block(ch, URL, out)
    # update history lives just outside .article__description, inside section.article__body
    hist = art.select_one("details.update-history")
    if hist:
        out += ["", "## Update history", ""]
        for li in hist.find_all("li"):
            out.append(f"- {collapse(li.get_text(' ', strip=True))}")
        tail = [t for t in hist.stripped_strings]
        if not hist.find("ul") and not hist.find("ol"):
            out.append("- " + collapse(hist.get_text(" ", strip=True)))
        out.append("")
    out += ["", "---", "", "## Appendix A. Campaign leveling checklist (widget data)", ""]
    out += leveling_md()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {len(out)} lines)")


if __name__ == "__main__":
    main()
