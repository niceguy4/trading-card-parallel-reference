# Trading Card Parallel Reference · Parallel Index

[Browse](https://niceguy4.github.io/trading-card-parallel-reference/) · [Download JSON](https://niceguy4.github.io/trading-card-parallel-reference/reference.json) · [Schema](schema.json) · [Contribute](CONTRIBUTING.md)

A one-page visual index of trading card parallels, patterns, colors and related variations. Identify the release first. Search for a label such as **Green RayWave**, or combine a year with a stamped denominator, e.g. **2024 /75 Blue Wave**. Tap a card to enlarge it. Choose **Load 128 Beckett images** to see additional examples from the archived guide; the browser remembers your choice. A number is not a universal identifier.

[Sundocollectables’ visual guide, archived December 7, 2024](https://web.archive.org/web/20241207111450/https://sundocollectables.com/resources/the-complete-guide-to-types-of-parallels-refractors-and-holographic-hologram-trading-cards/) is the foundational reference. We independently index its labels and link to examples; we do not mirror its prose or pictures. See the [inventory](docs/guide-audit.md), [Topps research](docs/research.md) and [rights register](docs/rights-search.md). This is an independent project, not endorsed by any manufacturer.

## First edition · December 13, 2026

- 338 catalog records, including **305 parallel labels** across **143 manufacturer/product/family groups**. The other 33 records distinguish related materials, motifs, base cards, inserts and variations. A group is not necessarily a distinct optical process.
- 172 parallel labels trace to the guide and 133 are additional. The 305 include 179 Topps, 69 Panini, 56 Leaf and one Upper Deck. These figures count colors separately, not each release.
- Another 31 research leads, including 20 possible parallels, are marked **review**. The full 369-record export includes them for auditing; they are excluded from normal browsing. Filter them out before building a lookup index.
- Eight public-domain US scans show front/back pairs of four historical T206 **variations**. There are also 128 external image references for 125 entries, matched to the original Beckett URLs in the Sundocollectables archive. These optional images load directly from the publisher. No modern card scans are hosted or licensed by this repository. The name-only list covers the remaining entries; it has no color approximations or generated card art.

Coverage is selective, especially outside Topps baseball. The current research window does not imply a comprehensive checklist or a discovery date. Missing values mean unknown or not recorded, not absent.

## Local build

Use Python 3.11+ in a virtual environment. From this repository:

~~~sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/build.py
python -m http.server --directory dist 8000
~~~

Open the server in a browser. No API, credentials, tracker, external font, or hosted inference service is needed. External images require connectivity to the publisher. Rebuilding replaces the generated dist/ directory. The optional browser regression suite requires Playwright and Chromium:

~~~sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py https://niceguy4.github.io/trading-card-parallel-reference/
~~~

[Data contract](docs/schema.md) · [Weekly discovery and deployment](docs/maintenance.md) · [Changelog](CHANGELOG.md)

## Licensing

[MIT](LICENSE) for original software and documentation. [CC BY 4.0](LICENSE-DATA.md) for independently authored database contributions. Images and third-party reference works have separate rights. See [image provenance](docs/rights-search.md) before reuse.
