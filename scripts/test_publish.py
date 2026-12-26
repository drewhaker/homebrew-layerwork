import hashlib
from io import BytesIO
import unittest
from unittest.mock import patch

from publish import CELLARS, SOURCE, pin, release_bottles, version_number


PLATFORMS = tuple(CELLARS)
DIGESTS = {tag: hashlib.sha256(tag.encode()).hexdigest() for tag in PLATFORMS}


def render(version="0.16.0", commit="a" * 40, source=SOURCE, previous=None, bottles=DIGESTS):
    return pin(version, commit, f'[package]\nname="layerwork"\nversion="{version}"',
               f"## {version} · 2026-12-26",
               f'  url "{source}.git", tag: "{version}"\n  license "Apache-2.0"\n',
               previous, bottles)


class PublishingTests(unittest.TestCase):
    def test_stable_versions(self):
        for invalid in ("", "01.2.3", "1.2", "1.2.3-beta", "v1.2.3", "main", "1.2.3\nHEAD"):
            with self.assertRaises(ValueError):
                version_number(invalid)

    def test_upgrade_and_retry(self):
        current = render(previous=render("0.15.0"))
        self.assertIn('revision: "' + "a" * 40 + '"', current)
        self.assertEqual(current, render(previous=current))
        self.assertNotIn("bottle do", render("0.15.0"))
        self.assertIn(f'root_url "{SOURCE}/releases/download/0.16.0"', current)
        for platform, digest in DIGESTS.items():
            self.assertIn(f'sha256 cellar: "{CELLARS[platform]}", {platform}: "{digest}"', current)

    def test_missing_or_changed_bottle(self):
        with self.assertRaises(ValueError):
            render(bottles=None)
        with self.assertRaises(ValueError):
            render(bottles={PLATFORMS[0]: "e" * 64})
        with self.assertRaises(ValueError):
            render(bottles={**DIGESTS, PLATFORMS[1]: 'bad"\n  end'})
        with self.assertRaises(ValueError):
            render(previous=render(), bottles={**DIGESTS, PLATFORMS[1]: "f" * 64})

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


class BottleTests(unittest.TestCase):
    def setUp(self):
        self.manifest = "".join(
            f"{DIGESTS[tag]}  layerwork-0.16.0.{tag}.bottle.tar.gz\n" for tag in PLATFORMS
        ).encode()

    @patch("publish.urlopen")
    def test_both_bottles_must_match_the_release(self, fetch):
        fetch.side_effect = [BytesIO(self.manifest)] + [BytesIO(tag.encode()) for tag in PLATFORMS]
        self.assertEqual(release_bottles("0.16.0"), DIGESTS)
        root = f"{SOURCE}/releases/download/0.16.0"
        self.assertEqual([c.args[0] for c in fetch.call_args_list],
                         [f"{root}/SHA256SUMS"] +
                         [f"{root}/layerwork-0.16.0.{tag}.bottle.tar.gz" for tag in PLATFORMS])

    @patch("publish.urlopen")
    def test_corrupt_download(self, fetch):
        fetch.side_effect = [BytesIO(self.manifest), BytesIO(b"corrupt")]
        with self.assertRaisesRegex(ValueError, "Unexpected digest"):
            release_bottles("0.16.0")

    @patch("publish.urlopen")
    def test_reject_ambiguous_or_wrong_release(self, fetch):
        for data in (b"", b"a" * 16385, self.manifest * 2,
                     self.manifest.replace(b"0.16.0", b"0.16.1"),
                     self.manifest.replace(b"layerwork", b"../layerwork")):
            fetch.return_value = BytesIO(data)
            with self.assertRaises(ValueError):
                release_bottles("0.16.0")

    @patch("publish.urlopen")
    def test_invalid_version_never_requests_a_url(self, fetch):
        with self.assertRaises(ValueError):
            release_bottles("../latest")
        fetch.assert_not_called()
