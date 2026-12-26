import unittest

from publish import SOURCE, pin, version_number


def render(version="0.16.0", commit="a" * 40, source=SOURCE, previous=None):
    return pin(version, commit, f'[package]\nname="layerwork"\nversion="{version}"',
               f"## {version} · 2026-12-26",
               f'  url "{source}.git", tag: "{version}"\n', previous)


class PublishingTests(unittest.TestCase):
    def test_stable_versions(self):
        for invalid in ("", "01.2.3", "1.2", "1.2.3-beta", "v1.2.3", "main", "1.2.3\nHEAD"):
            with self.assertRaises(ValueError):
                version_number(invalid)

    def test_upgrade_and_retry(self):
        current = render(previous=render("0.15.0"))
        self.assertIn('revision: "' + "a" * 40 + '"', current)
        self.assertEqual(current, render(previous=current))

    def test_renamed_source(self):
        old = "https://github.com/mahaker1219/layerwork"
        self.assertIn(SOURCE, render("0.15.0", source=old))
        with self.assertRaises(ValueError):
            render(source=old)

    def test_no_rollback_or_replacement(self):
        for previous in (render("0.20.0"), render(commit="b" * 40), "bad"):
            with self.assertRaises(ValueError):
                render(previous=previous)

    def test_mismatched_release_metadata(self):
        manifest = '[package]\nname="layerwork"\nversion="0.17.0"'
        for version in ("0.16.0", "0.17.0"):
            with self.assertRaises(ValueError):
                pin(version, "a" * 40, manifest, "## 0.16.0 · 2026-12-26",
                    f'  url "{SOURCE}.git", tag: "{version}"', None)
