"""Manifest safety regression tests; fixtures are not listening examples."""

import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest
import wave


SPEC = importlib.util.spec_from_file_location("demo_validate", Path(__file__).resolve().parents[1] / "tools" / "validate.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
validate = MODULE.validate


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / "audio").mkdir()
        # Tiny PCM fixture is created only inside this temporary test directory.
        with wave.open(str(self.root / "audio" / "fixture.wav"), "wb") as fixture:
            fixture.setnchannels(1)
            fixture.setsampwidth(2)
            fixture.setframerate(8000)
            fixture.writeframes(b"\x00\x00" * 80)
        self.data = {
            "version": 1, "paper_url": None, "generation": [],
            "reconstruction": [{
                "id": "fixture-01", "title": "Test fixture", "domain": "speech",
                "bitrate_kbps": 8.0,
                "audio": {"reference": "audio/fixture.wav", "wnac": "audio/fixture.wav"},
            }],
        }

    def test_valid_manifest(self):
        self.assertEqual(validate(self.data, self.root), {"reconstruction": 1, "generation": 0})

    def test_empty_page_allowed_but_release_requires_audio(self):
        self.data["reconstruction"] = []
        self.assertEqual(sum(validate(self.data, self.root).values()), 0)
        with self.assertRaisesRegex(ValueError, "No audio"):
            validate(self.data, self.root, require_audio=True)

    def test_duplicate_ids_rejected(self):
        self.data["reconstruction"] *= 2
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            validate(self.data, self.root)

    def test_paths_are_local(self):
        for path in ("../secret.wav", "audio/../secret.wav", "audio//fixture.wav", "https://example.com/a.wav", "audio/a%20b.wav"):
            with self.subTest(path=path):
                self.data["reconstruction"][0]["audio"]["wnac"] = path
                with self.assertRaises(ValueError):
                    validate(self.data, self.root)

    def test_missing_audio_rejected(self):
        self.data["reconstruction"][0]["audio"]["wnac"] = "audio/missing.wav"
        with self.assertRaisesRegex(ValueError, "missing"):
            validate(self.data, self.root)

    def test_symlinks_rejected(self):
        (self.root / "audio" / "link.wav").symlink_to(self.root / "audio" / "fixture.wav")
        self.data["reconstruction"][0]["audio"]["wnac"] = "audio/link.wav"
        with self.assertRaisesRegex(ValueError, "Symlink"):
            validate(self.data, self.root)

    def test_generation_requires_actual_settings(self):
        row = copy.deepcopy(self.data["reconstruction"][0])
        row["audio"]["balanced"] = row["audio"].pop("wnac")
        self.data["generation"] = [row]
        with self.assertRaisesRegex(ValueError, "settings"):
            validate(self.data, self.root)
        row["settings"] = "Test fixture settings"
        self.assertEqual(validate(self.data, self.root)["generation"], 1)

    def test_paper_url_rejects_non_https_and_credentials(self):
        for url in ("javascript:alert(1)", "http://example.com/paper", "https://name:secret@example.com/paper"):
            with self.subTest(url=url):
                self.data["paper_url"] = url
                with self.assertRaises(ValueError):
                    validate(self.data, self.root)

    def test_invalid_rate_and_unknown_method(self):
        self.data["reconstruction"][0]["bitrate_kbps"] = True
        with self.assertRaisesRegex(ValueError, "bitrate"):
            validate(self.data, self.root)
        self.data["reconstruction"][0]["bitrate_kbps"] = 8.0
        self.data["reconstruction"][0]["audio"]["unknown"] = "audio/fixture.wav"
        with self.assertRaisesRegex(ValueError, "Unknown method"):
            validate(self.data, self.root)


if __name__ == "__main__":
    unittest.main()
