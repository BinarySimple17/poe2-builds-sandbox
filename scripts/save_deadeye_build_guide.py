"""Save the complete ConquestCapped Lightning Arrow Deadeye build guide to docs/.

Uses the live article when reachable; if the site answers Cloudflare 522, falls back
to the Wayback Machine snapshot from 12 Dec 2026. Decodes embedded widget data
(skills, ascendancy, passive tree codes, staged gear plan) via the shared renderer.

  python -I F:/JAVA/POE2/scripts/save_deadeye_build_guide.py
"""
import gzip
import sys
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup

sys.path.insert(0, "F:/JAVA/POE2/scripts")
import save_ranger_leveling_guide as G  # noqa: E402

URL = "https://conquestcapped.com/guides/path-of-exile-2/lightning-arrow-deadeye-build/"
SNAPSHOT_TIMESTAMP = "20261212201141"
SNAPSHOT_URL = ("https://web.archive.org/web/" + SNAPSHOT_TIMESTAMP + "id_/" + URL)
CACHE = G.ROOT / ".cache" / "guide_deadeye_build"
OUT = G.ROOT / "docs" / "lightning_arrow_deadeye_build_conquestcapped.md"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def download(url, cache_name):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / cache_name
    if path.exists():
        return path.read_text(encoding="utf-8")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == bytes([0x1f, 0x8b]):
            try:
                raw = gzip.decompress(raw)
            except OSError:
                pass
    path.write_bytes(raw)
    return raw.decode("utf-8")


def main():
    html = None
    snapshot_used = False
    try:
        html = download(URL, "live.html")
    except Exception as exc:  # noqa: BLE001
        print(f"live fetch failed: {exc}; falling back to Wayback snapshot")
    if not html:
        html = download(SNAPSHOT_URL, "wayback.html")
        snapshot_used = True

    soup = BeautifulSoup(html, "html.parser")
    art = soup.select_one(".article__content")
    body = art.select_one("div.article__description")
    title = G.collapse(art.select_one(".article__title").get_text(" ", strip=True))
    meta = art.select_one(".article__meta")
    meta_txt = G.collapse(meta.get_text(" ", strip=True)) if meta else ""

    out = [
        f"# {title}",
        "",
        f"> Источник: [{URL}]({URL})  ",
    ]
    if snapshot_used:
        out.append(
            "> На момент сохранения (2026-12-18) сайт отвечал Cloudflare HTTP 522; "
            f"использована копия Wayback Machine от 12 Dec 2026: "
            f"[{SNAPSHOT_TIMESTAMP}]({SNAPSHOT_URL})  "
        )
    else:
        out.append("> Страница загружена напрямую с сайта.  ")
    out += [
        f"> Автор и дата (со страницы): {meta_txt}  ",
        "> Сохранено: 2026-12-18. Полный текст статьи с таблицами, вкладками, FAQ, "
        "историей обновлений и расшифрованными данными встроенных интерактивных блоков.",
        "",
    ]
    for ch in body.children:
        G.render_block(ch, URL, out)

    hist = art.select_one("details.update-history")
    if hist:
        out += ["", "## Update history", ""]
        for li in hist.find_all("li"):
            out.append(f"- {G.collapse(li.get_text(' ', strip=True))}")
        out.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, {len(out)} lines), snapshot={snapshot_used}")


if __name__ == "__main__":
    main()
