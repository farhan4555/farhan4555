#!/usr/bin/env python3
"""Scan every public Content Rewards campaign and rank the ones worth clipping today.

Reads the public campaign sitemap and each campaign's Markdown page (contentrewards.com/c/campaigns/<id>.md),
no login. Writes campaigns.csv (all campaigns) and prints the top picks.

Score (higher is better), for CPM clipping campaigns that are accepting clips:
  - rate per 1K views (best platform)
  - budget left in dollars and as a share of total
  - low minimum payout (fewer views needed before a clip earns anything)
  - fresh launch (early campaigns are less crowded)
  - fit with our niches (podcasts/business/finance/tech/gaming launches)
"""
import concurrent.futures as cf
import csv
import datetime as dt
import re
import sys
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (campaign-scanner)"}
NICHE = {"Podcasts": 1.0, "Business": 1.0, "Finance": 1.0, "Technology": 0.8, "Education": 0.8,
         "Gaming": 0.7, "Entertainment": 0.5, "Apps": 0.6, "Sports": 0.5, "Lifestyle": 0.4}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def money(s):
    m = re.search(r"\$([\d,]+(?:\.\d+)?)", s or "")
    return float(m.group(1).replace(",", "")) if m else None


def field(md, name):
    m = re.search(rf"^- {re.escape(name)}: (.+)$", md, re.M)
    return m.group(1).strip() if m else ""


def parse(url, md):
    title = field(md, "Campaign")
    rates = re.findall(r"^- (TikTok|Instagram|YouTube|X|Facebook): \$([\d.]+) per 1,000 views; min payout \$([\d.]+)(?:; max payout \$([\d,.]+))?", md, re.M)
    best = max(rates, key=lambda r: float(r[1])) if rates else None
    launched = field(md, "Launched")
    try:
        ld = dt.datetime.strptime(launched, "%b %d, %Y").date()
    except ValueError:
        ld = None
    return {
        "title": title,
        "brand": re.sub(r"\[([^\]]+)\].*", r"\1", field(md, "Brand")),
        "status": field(md, "Status"),
        "model": field(md, "Payout model"),
        "platforms": field(md, "Platforms"),
        "categories": field(md, "Categories"),
        "rate": float(best[1]) if best else None,
        "min_payout": float(best[2]) if best else None,
        "max_payout": float(best[3].replace(",", "")) if best and best[3] else None,
        "budget": money(field(md, "Budget")),
        "budget_left": money(field(md, "Budget left (estimate)")),
        "launched": ld.isoformat() if ld else "",
        "apply": "yes" if re.search(r"appl(y|ication)", md, re.I) else "",
        "countries": field(md, "Countries") or field(md, "Eligible countries"),
        "url": url.replace(".md", ""),
    }


def score(c, today):
    if not c["rate"] or "accepting" not in c["status"].lower() or "1,000 views" not in c["model"]:
        return 0.0
    left = c["budget_left"] or 0
    share = left / c["budget"] if c["budget"] else 0
    if left < 1000:
        return 0.0
    age = (today - dt.date.fromisoformat(c["launched"])).days if c["launched"] else 30
    views_needed = (c["min_payout"] or 2.5) / c["rate"] * 1000
    niche = max([NICHE.get(x.strip(), 0.3) for x in c["categories"].split(",")] or [0.3])
    s = (min(c["rate"], 3) * 20                # $1 -> 20, capped at $3 (higher rates are mostly on-camera UGC)
         + min(left, 20000) / 20000 * 20        # up to 20 for budget depth
         + share * 15                           # up to 15 for unspent share
         + max(0, 15 - age) * 1.0               # up to 15 for launches in the last 2 weeks
         + max(0, 3000 - views_needed) / 3000 * 15  # up to 15 for a low payout threshold
         + niche * 20)                          # up to 20 for niche fit
    return round(s, 1)


def main():
    today = dt.date.today()
    sm = get("https://contentrewards.com/sitemap-campaigns.xml")
    urls = sorted(set(re.findall(r"<loc>(https://contentrewards\.com/c/campaigns/[0-9a-f-]{36})</loc>", sm)))
    print(f"{len(urls)} campaigns in sitemap", file=sys.stderr)
    rows = []
    with cf.ThreadPoolExecutor(8) as ex:
        futs = {ex.submit(get, u + ".md"): u for u in urls}
        for f in cf.as_completed(futs):
            try:
                rows.append(parse(futs[f], f.result()))
            except Exception as e:  # noqa: BLE001
                print("skip", futs[f], e, file=sys.stderr)
    for r in rows:
        r["score"] = score(r, today)
    rows.sort(key=lambda r: r["score"], reverse=True)
    out = sys.argv[1] if len(sys.argv) > 1 else "campaigns.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"{'score':>5}  {'rate':>5}  {'left':>8}  {'min$':>5}  {'launched':10}  category / campaign")
    for r in rows[:25]:
        print(f"{r['score']:5}  {r['rate'] or 0:5.2f}  {r['budget_left'] or 0:8.0f}  {r['min_payout'] or 0:5.2f}  {r['launched']:10}  {r['categories'][:22]:22} | {r['title'][:60]}")


if __name__ == "__main__":
    main()
