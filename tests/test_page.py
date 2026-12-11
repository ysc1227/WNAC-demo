"""Check the paper page's assets and audio-control hooks without a browser."""

from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]


class PageParser(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class PageTests(unittest.TestCase):
    def setUp(self):
        self.page = PageParser((ROOT / "index.html").read_text())

    def test_ids_and_navigation_targets(self):
        ids = [attrs["id"] for _, attrs in self.page.tags if "id" in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        for tag, attrs in self.page.tags:
            if tag == "a" and attrs.get("href", "").startswith("#"):
                self.assertIn(attrs["href"][1:], ids)

    def test_audio_controls_remain_available(self):
        by_id = {attrs["id"]: (tag, attrs) for tag, attrs in self.page.tags if "id" in attrs}
        for section in ("reconstruction", "generation"):
            for suffix in ("content", "rate", "count"):
                self.assertIn(f"{section}-{suffix}", by_id)
            buttons = [attrs for tag, attrs in self.page.tags
                       if tag == "button" and attrs.get("data-section") == section]
            self.assertEqual({attrs["data-domain"] for attrs in buttons},
                             {"all", "speech", "music", "environment"})
        self.assertIn("checked", by_id["sync-position"][1])

    def test_assets_are_local_and_exist(self):
        for tag, attrs in self.page.tags:
            attribute = "src" if tag in ("img", "script") else "href" if tag == "link" else None
            if attribute and attrs.get(attribute):
                path = attrs[attribute]
                self.assertFalse(urlsplit(path).scheme)
                self.assertTrue((ROOT / path).is_file(), path)

    def test_paper_link_is_hidden_until_configured(self):
        paper = next(attrs for _, attrs in self.page.tags if attrs.get("id") == "paper-link")
        self.assertIn("hidden", paper)
        self.assertNotIn("href", paper)

    def test_title_and_audio_sections_are_labelled(self):
        self.assertEqual(sum(tag == "h1" for tag, _ in self.page.tags), 1)
        ids = {attrs["id"] for _, attrs in self.page.tags if "id" in attrs}
        for tag, attrs in self.page.tags:
            if tag == "section":
                self.assertIn(attrs["id"], ("reconstruction", "generation"))
                self.assertIn(attrs["aria-labelledby"], ids)


if __name__ == "__main__":
    unittest.main()
