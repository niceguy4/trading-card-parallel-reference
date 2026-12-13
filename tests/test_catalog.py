import copy
import unittest

from bs4 import BeautifulSoup

from scripts.build import collect, public_url, validate
from scripts.discover import classify, extract, official, titles


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = collect()
        cls.index = {e["id"]: e for e in cls.catalog["entries"]}

    def sample(self):
        return {**self.catalog, "entries": [copy.deepcopy(self.index["g-topps-chrome-blue-wave-refractor"])]}

    def test_complete_catalog(self):
        validate(self.catalog)

    def test_archive_coverage(self):
        examples = [x for e in self.catalog["entries"] for x in e["examples"] if x["source"] == "sundo"]
        self.assertEqual(len(set(x["url"] for x in examples)), 170)
        self.assertTrue(all(x["sectionUrl"].startswith("https://web.archive.org/") for x in examples))

    def test_separate_numbering(self):
        e = self.sample()["entries"][0]
        runs = {r["year"]: r["serial"] for r in e["releases"] if r["set"] == "Topps Chrome Baseball"}
        self.assertEqual((runs[2024], runs[2026]), (75, 150))
        self.assertNotIn("serial", e)

    def test_color_is_not_family(self):
        e = self.index["m-chrome-green-raywave-refractor"]
        self.assertEqual((e["color"], e["family"]), ("Green", "RayWave Refractor"))

    def test_ambiguous_release_rejected(self):
        c = self.sample()
        rows = c["entries"][0]["releases"]
        rows.append({**rows[0], "serial": 999})
        with self.assertRaisesRegex(ValueError, "conflicting"):
            validate(c)

    def test_broken_source_rejected(self):
        c = self.sample()
        c["entries"][0]["sources"].append("not-a-source")
        with self.assertRaisesRegex(ValueError, "unknown source"):
            validate(c)

    def test_unsafe_links(self):
        for url in ("javascript:alert(1)", "https://localhost/x", "https://id@example.org/", "https://example.org/?token=x"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                public_url(url)

    def test_no_duplicate_label(self):
        c = self.sample()
        c["entries"].append({**c["entries"][0], "id": "different-id"})
        with self.assertRaisesRegex(ValueError, "Duplicate classification"):
            validate(c)

    def test_review_has_no_published_images(self):
        c = self.sample()
        c["entries"] = [{**self.index["p-t206-cobb-green"], "status": "review"}]
        with self.assertRaisesRegex(ValueError, "ambiguous image"):
            validate(c)

    def test_no_image_path_escape(self):
        c = self.sample()
        entry = copy.deepcopy(self.index["p-t206-cobb-green"])
        entry["images"][0]["path"] = "../picture.jpg"
        c["entries"] = [entry]
        with self.assertRaises(ValueError):
            validate(c)

    def test_no_inferred_cues(self):
        c = self.sample()
        c["entries"][0]["cues"] = ["Unsupported observation"]
        with self.assertRaises(ValueError):
            validate(c)

    def test_wrong_preview_rejected(self):
        c = self.sample()
        link = next(x for x in c["entries"][0]["examples"] if x.get("previewUrl"))
        link["previewUrl"] = "https://beckett-www.s3.amazonaws.com/news/news-content/uploads/different.jpg"
        with self.assertRaisesRegex(ValueError, "invalid guide preview"):
            validate(c)

    def test_review_not_previewed(self):
        c = self.sample()
        c["entries"][0]["status"] = "review"
        with self.assertRaisesRegex(ValueError, "invalid guide preview"):
            validate(c)

    def test_no_missing_credit(self):
        c = self.sample()
        entry = copy.deepcopy(self.index["p-t206-cobb-green"])
        del entry["images"][0]["credit"]
        c["entries"] = [entry]
        with self.assertRaises(ValueError):
            validate(c)


class DiscoveryTests(unittest.TestCase):
    def test_skip_insert_lists_and_estimates(self):
        soup = BeautifulSoup('''<h2 id="Parallels">Parallels</h2>
          <ul><li>Blue (serial-numbered to 75 copies)</li><li>Red (estimated 300 copies)</li></ul>
          <h3>Other</h3><ul><li>Gold</li></ul>''', "html.parser")
        self.assertEqual(extract(soup), [{"name":"Blue","serial":75},{"name":"Red","serial":None}])

    def test_conservative_link_selection(self):
        soup = BeautifulSoup('''<div class="mw-parser-output">
        <a href="/index.php/2026_Topps_Chrome">Chrome</a>
        <a href="/index.php/2026_Topps/../../other">Other</a>
        <a href="https://example.org/1">2026 Mystery Baseball</a>
        <a href="/cards.pdf">2026 Topps® Baseball</a></div>''', "html.parser")
        self.assertEqual(list(titles(soup, 2026)), ["2026 Topps Chrome"])
        self.assertEqual(official(soup, 2026), {"2026 Topps Baseball": "https://www.topps.com/cards.pdf"})

    def test_mismatched_denominator(self):
        rows = collect()["entries"]
        result = classify({"name":"Blue Wave Refractor","serial":75}, "2026 Topps Chrome", rows)
        self.assertEqual(result["reason"], "serial-check")
        self.assertEqual(result["matches"], ["g-topps-chrome-blue-wave-refractor"])

    def test_missing_type_is_only_a_lead(self):
        item = {"name":"Illustrative Test","serial":None}
        result = classify(item, "2026 Topps Chrome", [])
        self.assertEqual(result["reason"], "possible-new-label")
        self.assertFalse(result["matches"])
