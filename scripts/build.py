"""Validate the public data and build a self-contained Pages artifact."""
import ipaddress
import json
import re
import shutil
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def unique_keys(items):
    result = {}
    for k, v in items:
        if k in result:
            raise ValueError(f"Repeated JSON key: {k}")
        result[k] = v
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_keys)


def collect():
    catalog = {**read(ROOT / "catalog.json"), "sources": [], "entries": []}
    for path in sorted((ROOT / "data").glob("*.json")):
        part = read(path)
        if set(part) != {"sources", "entries"}:
            raise ValueError(f"{path.name}: unexpected keys")
        for key in part:
            catalog[key].extend(part[key])
    for e in catalog["entries"]:
        if "normalizedName" in e:
            raise ValueError("normalizedName is derived, not edited")
        e["normalizedName"] = normal(e["name"])
    for key in ["sources", "entries"]:
        catalog[key].sort(key=lambda x: x["id"])
    return catalog


def normal(value):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", value or "").casefold())


def public_url(url):
    u = urlsplit(url)
    host = u.hostname or ""
    if (u.scheme != "https" or u.username is not None or u.port not in (None, 443)
            or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host)
            or host.endswith((".local", ".internal", ".localhost", ".test", ".invalid"))
            or "\\" in url or re.search(r"(?i)[?&](token|access_token|key|signature|x-amz-signature)=", url)):
        raise ValueError(f"Non-public or unsafe URL at {host}")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return
    raise ValueError("IP literal in URL")


def photo(pic):
    public_url(pic["rightsUrl"])
    path = ROOT / "site" / pic["path"]
    if path.is_symlink() or path.resolve().parent != ROOT / "site/photos":
        raise ValueError(f"Bad photo path {path}")
    if path.stat().st_size > 6_000_000:
        raise ValueError(f"Oversize {path}")
    with Image.open(path) as im:
        if (im.format not in ("JPEG", "PNG", "WEBP") or im.getexif() or im.info.get("xmp")
                or im.info.get("comment") or getattr(im, "is_animated", False)):
            raise ValueError(f"Remove metadata or convert {path}")
        im.verify()
    if re.search(r"unknown|pending|unverified", pic["license"], re.I):
        raise ValueError("Photo rights unresolved")


def validate(catalog):
    schema = read(ROOT / "schema.json")
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = list(validator.iter_errors(catalog))
    if errors:
        raise ValueError("\n".join(f"{e.json_path}: {e.message[:200]}" for e in errors[:15]))
    for key in ("entries", "sources"):
        dup = [i for i, n in Counter(x["id"] for x in catalog[key]).items() if n > 1]
        if dup:
            raise ValueError(f"Duplicate {key}: {dup}")
    sources = {s["id"]: s for s in catalog["sources"]}
    for s in sources.values():
        public_url(s["url"])
    names, photos = {}, set()
    for e in catalog["entries"]:
        uid = e["id"]
        if e["normalizedName"] != normal(e["name"]):
            raise ValueError(f"{uid}: inconsistent lookup key")
        key = tuple(normal(e[k]) for k in ("manufacturer", "product", "kind", "name"))
        if key in names:
            raise ValueError(f"Duplicate classification: {uid} and {names[key]}")
        names[key] = uid
        refs = set(e["sources"])
        if refs - sources.keys():
            raise ValueError(f"{uid}: unknown source {refs - sources.keys()}")
        sets = set()
        for r in e["releases"]:
            identity = (r["year"], normal(r["set"]))
            if identity in sets or not set(r["sources"]) <= refs:
                raise ValueError(f"{uid}: conflicting or unsourced release {identity}")
            sets.add(identity)
        for link in e["examples"]:
            public_url(link["url"])
            if "sectionUrl" in link:
                public_url(link["sectionUrl"])
            if "previewUrl" in link:
                preview = link["previewUrl"]
                public_url(preview)
                origin = "https://beckett-www.s3.amazonaws.com/news/news-content/uploads/"
                if (e["status"] == "review" or link["source"] != "sundo"
                        or link.get("check") == "conflict" or not link.get("sectionUrl")
                        or not preview.startswith(origin)
                        or not re.fullmatch(r"[a-zA-Z0-9_/-]+[.](?:jpg|jpeg|webp|png)", preview[len(origin):], re.I)
                        or link["url"] != "https://web.archive.org/web/20241207111450im_/" + preview):
                    raise ValueError(f"{uid}: invalid guide preview")
            if link["source"] not in refs:
                raise ValueError(f"{uid}: example needs provenance")
        for pic in e["images"]:
            if e["status"] == "review" or pic["source"] not in refs or pic["path"] in photos:
                raise ValueError(f"{uid}: ambiguous image assignment")
            photo(pic)
            photos.add(pic["path"])
    if any(p.name.startswith(".") or p.is_symlink() for p in (ROOT/"site/photos").iterdir()):
        raise ValueError("Unexpected file in photos")
    return photos


def build():
    catalog = collect()
    photos = validate(catalog)
    if DIST.is_symlink():
        raise ValueError("Unsafe output directory")
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for item in ("index.html", "app.js", "styles.css", "mark.svg", *sorted(photos)):
        dest = DIST / item
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "site" / item, dest)
    shutil.copyfile(ROOT / "schema.json", DIST / "schema.json")
    (DIST / "reference.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(catalog['entries'])} entries, {len(photos)} photos, {len(catalog['sources'])} sources")


if __name__ == "__main__":
    build()
