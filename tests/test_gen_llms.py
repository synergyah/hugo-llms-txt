"""Small fixture tests — no dependencies: `python3 -m unittest discover -s tests`."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gen_llms  # noqa: E402


class GenLlmsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.content = Path(self.tmp.name) / "content"
        (self.content / "blog" / "deep").mkdir(parents=True)
        (self.content / "shop").mkdir(parents=True)
        (self.content / "blog" / "_index.md").write_text("---\ntitle: Blog\n---\n", encoding="utf-8")
        (self.content / "contact.md").write_text("---\ntitle: Contact\n---\n", encoding="utf-8")
        (self.content / "about.md").write_text("---\ntitle: Hidden\ndraft: true\n---\n", encoding="utf-8")
        (self.content / "search.md").write_text("---\ntitle: Search\nnoindex: true\n---\n", encoding="utf-8")
        (self.content / "shop" / "_index.md").write_text(
            "---\ntitle: Shop\nbuild:\n  render: \"never\"\n---\n", encoding="utf-8")
        (self.content / "blog" / "old.md").write_text(
            "---\ntitle: Old\ndate: 2026-01-01\nurl: \"/old-post/\"\n---\n", encoding="utf-8")
        (self.content / "blog" / "new.md").write_text(
            "---\ntitle: New\ndate: 2026-02-01\n---\n", encoding="utf-8")
        (self.content / "blog" / "deep" / "x.md").write_text("---\ntitle: X\nslug: x-slug\n---\n",
                                                             encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_front_matter_nested_key(self):
        fm = gen_llms.front_matter('---\ntitle: A\nbuild:\n  render: "never"\n---\n')
        self.assertEqual(fm["build.render"], "never")

    def test_url_of(self):
        self.assertEqual(gen_llms.url_of({"url": "/a/"}, Path("x.md")), "/a/")
        self.assertEqual(gen_llms.url_of({"slug": "s"}, Path("x.md")), "/s/")
        self.assertEqual(gen_llms.url_of({}, Path("x.md")), "/x/")

    def test_skips_draft_noindex_and_unrendered(self):
        groups = gen_llms.collect(self.content)
        flat = [t for items in groups.values() for t, _ in items]
        self.assertIn("Contact", flat)
        self.assertIn("Blog", flat)
        self.assertNotIn("Hidden", flat)
        self.assertNotIn("Search", flat)
        self.assertNotIn("Shop", flat)

    def test_ordering_newest_first(self):
        groups = gen_llms.collect(self.content)
        blog = [t for t, _ in groups["blog"]]
        self.assertEqual(blog[0], "New")

    def test_build_contains_absolute_links(self):
        text = gen_llms.build(self.content, "https://example.com", "Example", "One line.")
        self.assertTrue(text.startswith("# Example"))
        self.assertIn("> One line.", text)
        self.assertIn("- [Contact](https://example.com/contact/)", text)
        self.assertIn("https://example.com/old-post/", text)


if __name__ == "__main__":
    unittest.main()
