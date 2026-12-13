"""Build a review-only queue. No remote writes or image downloads."""
import argparse
import json
import re
import time
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from scripts.build import ROOT, collect, normal, public_url, validate

WIKI = "https://baseballcardpedia.com"
TOPPS = "https://www.topps.com/pages/"
PRODUCTS = {
    "Topps Chrome": ("Topps Chrome", "Topps Chrome Baseball"),
    "Topps Chrome Update": ("Topps Chrome", "Topps Chrome Update Series Baseball"),
    "Topps Heritage": ("Topps Heritage", "Topps Heritage Baseball"),
}
COLORS = "red blue green yellow orange pink black gold purple aqua silver teal white magenta".split()


def fetch(url):
    # Only fixed publisher endpoints and validated wiki titles. No cookies,
    # authentication, redirects, arbitrary document links or machine-local services.
    public_url(url)
    if not url.startswith((WIKI + "/index.php/", TOPPS)):
        raise ValueError("unexpected publisher")
    with requests.get(url, timeout=(5, 15), stream=True, allow_redirects=False,
                      headers={"User-Agent": "TradingCardParallelReference/1.0 (weekly release index)"}) as r:
        if r.status_code != 200 or "text/html" not in r.headers.get("Content-Type", ""):
            raise ValueError(f"not HTML, status {r.status_code}")
        data = bytearray()
        for chunk in r.iter_content(65536):
            data.extend(chunk)
            if len(data) > 6_000_000:
                raise ValueError("response exceeds size limit")
        return BeautifulSoup(bytes(data), "html.parser")


def official(soup, year):
    found = {}
    for a in soup.select("a[href]"):
        label = " ".join(a.stripped_strings).replace("®", "").strip()
        if not re.fullmatch(rf"{year} [\w &.,+'’/()–-]{{1,110}}", label):
            continue
        if "baseball" not in label.lower():
            continue
        url = urljoin(TOPPS, a["href"])
        host = urlsplit(url).hostname
        if not host or not (host == "topps.com" or host.endswith(".topps.com") or host == "cdn.shopify.com"):
            continue
        url = url.split("?")[0].split("#")[0]
        public_url(url)
        found[label] = url
    return dict(sorted(found.items()))


def titles(soup, year):
    found = {}
    for a in soup.select('.mw-parser-output a[href]'):
        href = a["href"]
        if re.fullmatch(rf"/index.php/{year}_(Topps|Bowman)(?:_[a-zA-Z0-9_()'-]+)*", href):
            title = href.split("/", 2)[-1].replace("_", " ")
            if len(title) < 100:
                found[title] = WIKI + href
    return dict(sorted(found.items()))


def extract(soup):
    """Only the top-level Parallels list; never borrow from inserts or autos."""
    heading = soup.select_one("h2#Parallels")
    if not heading:
        return []
    result = {}
    for node in heading.find_all_next(["ul", "h2", "h3", "h4"]):
        if node.name != "ul":
            break
        for li in node.find_all("li", recursive=False):
            if li.find(["ul", "ol"]):
                continue
            text = " ".join(li.stripped_strings)
            label = re.split(r"\s*[(\[]", text, maxsplit=1)[0].strip()
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ,&'’/-]{1,65}", label):
                continue
            if re.search(r"\b(copies|only|cards?|each|per|packs?|printed|serial|exclusive|the|available|odds)\b", label, re.I):
                continue
            hit = re.search(r"serial[- ]numbered to ([1-9]\d{0,5})(?![\d,])", text, re.I)
            serial = int(hit[1]) if hit else None
            result[(label, serial)] = dict(name=label, serial=serial)
        break
    return list(result.values())


def classify(item, title, entries):
    year, name = title.split(" ", 1)
    product, set_name = PRODUCTS.get(name, (name, None))
    label = normal(item["name"])
    pool = [e for e in entries if e["manufacturer"] == "Topps" and e["product"] == product]
    exact = [e for e in pool if label == normal(e["name"])]
    aliases = [e for e in pool if label in map(normal, e["aliases"])]
    hit = exact or aliases
    if hit:
        e = hit[0]
        release = next((r for r in e["releases"] if r["year"] == int(year)
                        and normal(r["set"]) == normal(set_name)), None)
        if len(hit) > 1 or e["status"] == "review":
            reason = "identity-review"
        elif release and item["serial"] and release["serial"] != item["serial"]:
            reason = "serial-check"
        elif not exact or e["name"] != item["name"]:
            reason = "alias-check"
        elif not release:
            reason = "release-check"
        elif not e["images"]:
            reason = "photo-needed"
        else:
            return None
    else:
        family = normal(re.sub("^(" + "|".join(COLORS) + ") ", "", item["name"], flags=re.I))
        hit = [e for e in pool if normal(e["family"]) == family]
        reason = "possible-color" if hit else "possible-new-label"
    return {**item, "reason": reason, "matches": sorted(e["id"] for e in hit),
            "imageReview": "verify identity and reuse permission"}


def run(year, slot):
    catalog = collect()
    validate(catalog)
    report = {"year": year, "status": "review-only", "official": {}, "releaseLinks": {},
              "candidates": [], "gaps": []}
    for kind in ["checklists", "odds"]:
        try:
            links = official(fetch(TOPPS + kind), year)
            if not links:
                raise ValueError("empty index")
            report["official"][kind] = links
        except (requests.RequestException, ValueError):
            report["gaps"].append(TOPPS + kind)
    try:
        available = titles(fetch(f"{WIKI}/index.php/{year}"), year)
    except (requests.RequestException, ValueError):
        available = {}
    if not available:
        report["gaps"].append(f"{WIKI}/index.php/{year}")
        if not report["official"]:
            raise RuntimeError("No readable discovery sources; review manually")
    report["releaseLinks"] = available
    core = [k for k in available if k.split(" ", 1)[1] in PRODUCTS or k == f"{year} Topps"]
    rest = [k for k in available if k not in core]
    sample = [rest[(slot*4+i) % len(rest)] for i in range(min(4, len(rest)))]
    for title in sorted(core + sample):
        url = available[title]
        time.sleep(1)
        try:
            rows = extract(fetch(url))
        except (requests.RequestException, ValueError):
            rows = []
        if not rows:
            report["gaps"].append(url)
        for item in rows:
            suggestion = classify(item, title, catalog["entries"])
            if suggestion:
                report["candidates"].append({"release": title, **suggestion})
    for url in report["gaps"]:
        print("Needs manual inspection:", url)
    if not report["candidates"]:
        raise RuntimeError("No proposed observations. Check sources and parser before treating this as a clean scan.")
    check(report, catalog)
    return report


def check(report, catalog):
    known = {e["id"] for e in catalog["entries"]}
    if report["status"] != "review-only":
        raise ValueError("Not a draft")
    for group in [report["releaseLinks"], *report["official"].values()]:
        for url in group.values():
            public_url(url)
    for c in report["candidates"]:
        if (c["release"] not in report["releaseLinks"] or set(c["matches"]) - known
                or not c["name"] or c["serial"] is not None and c["serial"] < 1):
            raise ValueError("Invalid proposed observation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    today = date.today()
    parser.add_argument("--year", type=int, default=today.year)
    parser.add_argument("--slot", type=int, default=today.isocalendar().week)
    parser.add_argument("--out", type=Path, default=ROOT / "proposals" / "weekly.json")
    args = parser.parse_args()
    queue = run(args.year, args.slot)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n")
    print(len(queue["candidates"]), "leads; no catalog files changed")
