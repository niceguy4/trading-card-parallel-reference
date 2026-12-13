# Catalog contract · 1.1.0

[JSON Schema 2020-12](../schema.json) describes the published **reference.json**, assembled from catalog.json and the sources/entries arrays in data/*.json. Fetch a tagged checkout for reproducibility or cache the live export with its HTTP ETag. Photos are relative to the export URL. Unknown future major versions require review; minor versions can add fields; patch versions clarify compatible semantics. Data revisions need not change the schema.

- **schemaVersion** is the contract version, **asOf** the research cutoff. **sources** is an ID registry (title, URL and kind). Source IDs in a release or photo must also occur in the parent entry.
- **id** is an opaque, stable slug. Never parse its prefix, recycle it or change it for a spelling correction. The gallery uses one document, with no detail or comparison routes.
- **manufacturer** is the company or historical issuer; **product** the line. A generic pattern can have neither. **name** is the official label when supported or the documented collector/guide label otherwise. **normalizedName** is derived at build time (NFKD, casefold, keep ASCII letters and digits); it is not unique. **aliases** are search hints, not universal synonyms. Preserve punctuation and original scripts in the display name.
- **family** is the normalized, usually color-independent designation within a product. When counting groups use (manufacturer, product, normalized family). A named event can include a color in its designation. **color**, **finish**, **pattern** are independent nullable strings. **cues** is reserved and must be empty. No generated or paraphrased identification copy. A pattern can recur across brands without implying identical stock or process.
- **kind** separates parallel, base, insert, variation, error, pattern, material and other. Optional **variationType** identifies e.g. background, pose, image or border when supported. Use a specific release set/subset to describe a parallel of an insert or variation.
- **releases** is a list of positive observations. **year** is the starting year, **set** includes the relevant series or subset, **serial** the positive stamped denominator or null, **sources** the evidence IDs, **scopeNote** an optional limitation. Do not treat a blank list as universal applicability or null as unnumbered. A stamp of 2/25 maps to 25 only for that release. Negative or unusual stamps are not squeezed into the positive field. A 1/1 uses 1. Check scope notes before machine use.
- **status**: verified = primary or institutional evidence for identity, not every individual claim; documented = secondary evidence; review = unresolved lead, never a trusted match. Examples do not inherit verification. Use release-level sources for numbering.
- **images** contains only reviewed, redistributable media: path, alt, view, credit, license or rights basis, rightsUrl, and source. An empty array means no approved picture. **examples** are third-party pointers only (url, label, source), not licensed assets. Optional sectionUrl leads to the archive context. Optional check: image = HTTP image response, unavailable = failed at check, conflict = metadata contradicts label. Absent means unchecked. None indicates photo identification. Optional **previewUrl** is the original publisher URL for a visually reviewed guide example. It must be identical to the URL inside its archive pointer. It may be requested by visitors who elect to load external images. It is not a permission grant. Do not auto-fetch these for training.
- No sport or card number is assumed by the key. Product and set names can cover non-sport and international lines. A manufacturer may change terminology or numbering between releases.

~~~python
import json
from urllib.request import urlopen

url = "https://niceguy4.github.io/trading-card-parallel-reference/reference.json"
with urlopen(url, timeout=20) as response:
    catalog = json.load(response)
assert catalog["schemaVersion"].split(".")[0] == "1"
for row in catalog["entries"]:
    if row["status"] == "review" or row["kind"] != "parallel":
        continue
    if row["product"] == "Topps Chrome" and row["family"] == "RayWave Refractor":
        print(row["id"], row["color"], [(r["year"], r["set"], r["serial"])
              for r in row["releases"] if not r.get("scopeNote")])
~~~
