#!/usr/bin/env python3
"""Moodboard finder: Pinterest board -> style searches -> deduplicated resale digest.

  finder.py pins BOARD_URL [--file feed.rss]   list pins not seen before (JSON)
  finder.py digest candidates.json             write digest.html with new finds only

It never requests pages from the resale shops: their terms prohibit scraping.
Candidates come from web search; shop links are for a person to open.
"""
import argparse, html, json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from urllib.parse import quote, quote_plus, urlparse

HERE = Path(__file__).resolve().parent
SHOPS = {
    "Depop": ("depop.com", lambda q, m: f"https://www.depop.com/search/?q={quote_plus(q)}&sort=newlyListed" + (f"&priceMax={m:g}" if m else "")),
    "Poshmark": ("poshmark.com", lambda q, m: f"https://poshmark.com/search?query={quote_plus(q)}&department=Women&sort_by=added_desc&availability=available"),
    "ThredUp": ("thredup.com", lambda q, m: f"https://www.thredup.com/search/{quote(re.sub(r'[^a-z0-9]+', '-', q.lower()).strip('-'))}?sort=newest_first"),
    "The RealReal": ("therealreal.com", lambda q, m: f"https://www.therealreal.com/products?keywords={quote_plus(q)}"),
}

def load(name, default):
    p = HERE / name
    return json.loads(p.read_text()) if p.exists() else default

def save(name, data):
    (HERE / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

def feed_url(board):
    u = urlparse(board)
    parts = [p for p in u.path.split("/") if p]
    host = u.hostname or ""
    if u.scheme != "https" or not re.search(r"(^|\.)pinterest\.[a-z.]+$", host) or len(parts) < 2:
        raise SystemExit("Need a full board link like https://www.pinterest.com/you/board-name/")
    return f"https://www.pinterest.com/{parts[0]}/{parts[1].removesuffix('.rss')}.rss"

def parse_feed(raw):
    pins = []
    for item in ET.fromstring(raw).iter("item"):
        desc = item.findtext("description") or ""
        img = re.search(r'<img[^>]+src="([^"]+)"', desc)
        text = html.unescape(re.sub(r"<[^>]+>", " ", desc)).strip()
        pins.append({"url": item.findtext("link") or "", "title": (item.findtext("title") or "").strip(),
                     "text": text, "image": html.unescape(img[1]) if img else ""})
    return pins

def parse_page(raw):
    """Pins embedded in a public board page, for boards whose feed comes back blank."""
    pins = []
    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "BoardFeedResource":
                    collect(v)
                else:
                    walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    def collect(node):
        if isinstance(node, dict):
            images = node.get("images")
            if node.get("type") == "pin" and isinstance(images, dict):
                img = next((images[s]["url"] for s in ("474x", "736x", "236x", "orig") if images.get(s)), "")
                pins.append({"url": f"https://www.pinterest.com/pin/{node.get('id')}/", "title": node.get("title") or "",
                             "text": node.get("description") or "", "image": img})
            else:
                for v in node.values():
                    collect(v)
        elif isinstance(node, list):
            for v in node:
                collect(v)
    for block in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', raw.decode("utf-8", "replace"), re.S):
        try:
            walk(json.loads(block))
        except ValueError:
            continue
    return pins

def shop_for(url):
    u = urlparse(url)
    host = u.hostname or ""
    if u.scheme != "https":
        return None
    return next((n for n, (d, _) in SHOPS.items() if host == d or host.endswith("." + d)), None)

def key(url):
    """Same listing, whatever tracking parameters the link carries."""
    u = urlparse(url)
    return (u.hostname or "").removeprefix("www.") + u.path.rstrip("/")

def pick(candidates, seen, max_price=None):
    out, taken = [], set(seen)
    for c in candidates:
        k, price = key(c["url"]), c.get("price")
        if not shop_for(c["url"]) or c.get("sold") or not c.get("available") or k in taken:
            continue
        if max_price is not None and (price is None or price > max_price):
            continue
        taken.add(k)
        out.append(c)
    return out

def render(profiles, finds, max_price=None):
    e = html.escape
    body = []
    for p in profiles:
        cards = []
        for c in (c for c in finds if c.get("profile") == p["name"]):
            price = f"${c['price']:,.2f}" if c.get("price") is not None else "Price not shown"
            meta = " · ".join(x for x in (shop_for(c["url"]), price, c.get("size")) if x)
            cards.append(f'<li><a href="{e(c["url"])}" target="_blank" rel="noopener">{e(c["title"])}</a>'
                         f'<span>{e(meta)}</span><p>{e(c.get("why", ""))}</p></li>')
        rows = "".join("<tr><th>" + e(q) + "</th>" + "".join(
            f'<td><a href="{e(f(q, max_price))}" target="_blank" rel="noopener">{n}</a></td>' for n, (_, f) in SHOPS.items())
            + "</tr>" for q in p["queries"])
        body.append(f'<section><h2>{e(p["name"])}</h2><p>{e(p.get("style", ""))}</p>'
                    + (f"<ul>{''.join(cards)}</ul>" if cards else "")
                    + f'<h3>See what is for sale now</h3><div class="t"><table>{rows}</table></div></section>')
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Moodboard finds</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:auto;padding:1.5rem}}
ul{{list-style:none;padding:0;display:grid;gap:1rem;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr))}}
li{{border:1px solid #8886;border-radius:8px;padding:1rem}}li a{{font-weight:600}}li span{{display:block;opacity:.75}}
section{{margin:2.5rem 0}}.t{{overflow-x:auto}}th{{text-align:left;font-weight:500}}td,th{{padding:.5rem 1rem .5rem 0}}
@media(max-width:600px){{tr{{display:flex;flex-wrap:wrap;column-gap:1rem;padding:.4rem 0}}th{{flex-basis:100%}}td,th{{padding:.15rem 0}}}}
</style></head><body><h1>Moodboard finds</h1><p>{date.today():%B %-d, %Y}. Links open each shop with its current listings.</p>
{''.join(body)}</body></html>"""

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("pins"); a.add_argument("board"); a.add_argument("--file")
    b = sub.add_parser("digest"); b.add_argument("candidates"); b.add_argument("--max-price", type=float)
    args = ap.parse_args()
    seen = load("seen.json", {"pins": [], "listings": []})
    if args.cmd == "pins":
        url = feed_url(args.board)
        raw = Path(args.file).read_bytes() if args.file else urllib.request.urlopen(url, timeout=30).read()
        found = parse_feed(raw)
        if not args.file and not any(p["image"] for p in found):
            found = parse_page(urllib.request.urlopen(url.removesuffix(".rss") + "/", timeout=30).read())
        if not any(p["image"] for p in found):
            raise SystemExit("No pins could be read: is the board public?")
        pins = [p for p in found if p["image"] and p["image"] not in seen["pins"]]
        seen["pins"] += [p["image"] for p in pins]
        json.dump(pins, sys.stdout, indent=2, ensure_ascii=False); print()
    else:
        profiles = load("profiles.json", [])
        if not profiles:
            raise SystemExit("profiles.json is missing: build it from the boards first")
        finds = pick(json.loads(Path(args.candidates).read_text()), seen["listings"], args.max_price)
        (HERE / "digest.html").write_text(render(profiles, finds, args.max_price))
        seen["listings"] += [key(c["url"]) for c in finds]
        print(f"{len(finds)} new finds -> {HERE / 'digest.html'}")
    save("seen.json", seen)

if __name__ == "__main__":
    main()
