"""Guard the MCCA release URL used by AUTO-MAS and MFAAvalonia."""

import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from import_mcc_framework import normalize_interface

REPO = "https://github.com/Airlient/MCCA"


class UpdateMetadataTest(unittest.TestCase):
    def test_release_repository(self):
        data = json.loads((ROOT / "assets/interface.json").read_text(encoding="utf-8"))
        self.assertEqual(data.get("github"), REPO)

    def test_migrate_legacy_repository(self):
        data = {"url": REPO}
        normalize_interface(data)
        self.assertNotIn("url", data)
        self.assertEqual(data.get("github"), REPO)

    def test_preserve_explicit_repository(self):
        data = {"url": "https://github.com/example/legacy", "github": REPO}
        normalize_interface(data)
        self.assertEqual(data.get("github"), REPO)


if __name__ == "__main__":
    unittest.main()
