"""CPU tests for the EVA catalog's operator-only publication decision."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rvc-service"))
from app.eva_catalog import approved_eva_checkpoint


class EvaCatalogTest(unittest.TestCase):
    def test_exact_weight_needs_explicit_operator_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            model = Path(tmp) / "model.pth"
            # Opaque placeholder bytes; no RVC model is executed or mounted.
            voice = b"catalog digest test fixture"
            model.write_bytes(voice)
            digest = hashlib.sha256(voice).hexdigest()
            metadata = {
                "collectionId": "eva",
                "evaAuthorized": True,
                "trained": False,
                "license": "Approved web deployment for this synthetic fixture",
                "source": "https://licenses.example/fixture",
                "modelVersion": f"sha256:{digest}",
            }
            self.assertTrue(approved_eva_checkpoint("eva-fixture", model, metadata))
            for bad in (
                {"collectionId": "trained", "tags": ["eva"]},
                {"evaAuthorized": False},
                {"evaAuthorized": "true"},
                {"trained": True},
                {"license": "unverified"},
                {"license": ""},
                {"source": "http://licenses.example/fixture"},
                {"source": "https://user:password@licenses.example/fixture"},
                {"modelVersion": digest[:40]},
                {"modelVersion": "0" * 64},
            ):
                with self.subTest(bad=bad):
                    self.assertFalse(approved_eva_checkpoint("eva-fixture", model, metadata | bad))
            self.assertFalse(approved_eva_checkpoint("trained-fixture", model, metadata))
            model.write_bytes(voice[::-1])
            self.assertFalse(approved_eva_checkpoint("eva-fixture", model, metadata))
            with model.open("wb"):
                pass
            self.assertFalse(approved_eva_checkpoint("eva-fixture", model, metadata))


if __name__ == "__main__":
    unittest.main()
