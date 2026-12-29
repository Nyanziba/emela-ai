import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import certificate


class CertificateTests(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "proof.ndjson"
        self.append({"in": 1, "str": {"pre": 0, "str": "GridProof"}})
        self.append({"str": {"pre": 1, "str": "row_bounds"}, "in": 2})
        self.append({"in": 3, "num": {"pre": 2, "i": 0}})
        self.roots = ["GridProof.row_bounds"]

    def append(self, data):
        with self.path.open("a", encoding="utf-8") as out:
            print(" " + json.dumps(data), file=out)

    def test_selector_checks_both_manifest_and_archive(self):
        info = self.path.with_name("manifest.json")
        models = {"GridProof": {"inputs": "version-1", "theorems": self.roots}}
        info.write_text(
            json.dumps({"models": models, "sha256": sha256(self.path.read_bytes()).hexdigest()})
        )
        with (
            patch.object(certificate, "INFO", info),
            patch.object(certificate, "BLOB", self.path),
            patch.object(certificate, "inventory", return_value=(models, self.roots)),
        ):
            self.assertEqual(certificate.checked_manifest(), sha256(info.read_bytes()).hexdigest())
            models["GridProof"]["inputs"] = "version-2"
            with self.assertRaisesRegex(ValueError, "Changed library certificate"):
                certificate.checked_manifest()
            models["GridProof"]["inputs"] = "version-1"
            self.append({"thm": {"name": 2}})
            with self.assertRaisesRegex(ValueError, "Changed library certificate"):
                certificate.checked_manifest()

    def test_real_theorem_required(self):
        self.append({"def": {"name": 2}})
        self.append({"thm": {"name": 3}})
        with self.assertRaisesRegex(ValueError, "Missing theorem"):
            certificate.inspect(self.path, self.roots)
        self.append({"thm": {"name": 2}})
        self.assertEqual(certificate.inspect(self.path, self.roots), [])

    def test_unapproved_axiom_rejected_even_after_valid_declarations(self):
        self.append({"thm": {"name": 2}})
        self.append({"in": 4, "str": {"pre": 0, "str": "propext"}})
        self.append({"axiom": {"name": 4}})
        self.assertEqual(certificate.inspect(self.path, self.roots), ["propext"])
        self.append({"in": 5, "str": {"pre": 0, "str": "sorryAx"}})
        self.append({"axiom": {"name": 5}})
        with self.assertRaisesRegex(ValueError, "Unexpected axioms"):
            certificate.inspect(self.path, self.roots)

    def test_joined_identifier_does_not_supply_a_namespace(self):
        self.append({"in": 4, "str": {"pre": 0, "str": "GridProof.row_bounds"}})
        self.append({"thm": {"name": 4}})
        with self.assertRaisesRegex(ValueError, "Missing theorem"):
            certificate.inspect(self.path, self.roots)

    def test_duplicate_name_id(self):
        self.append({"in": 1, "str": {"pre": 0, "str": "Another"}})
        with self.assertRaisesRegex(ValueError, "Conflicting name"):
            certificate.inspect(self.path, self.roots)
