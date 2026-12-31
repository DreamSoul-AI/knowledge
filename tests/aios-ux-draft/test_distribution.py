"""Check the installable directory without contacting GitHub or reading account data."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import importlib.util

ROOT = Path(__file__).resolve().parents[2] / "skills/product/aios-ux-draft"
spec = importlib.util.spec_from_file_location("draft_update", ROOT / "scripts/update.py")
updater = importlib.util.module_from_spec(spec)
spec.loader.exec_module(updater)


class Distribution(unittest.TestCase):
    def test_one_source(self):
        self.assertEqual((updater.REPO, updater.BRANCH, updater.PREFIX),
                         ("DreamSoul-AI/knowledge", "main", "skills/product/aios-ux-draft"))
        url = "https://github.com/DreamSoul-AI/knowledge/tree/main/skills/product/aios-ux-draft"
        for file in ("SKILL.md", "references/README.md", "references/README_zh.md"):
            self.assertIn(url, (ROOT/file).read_text(encoding="utf-8"))

    def test_signed_package(self):
        info = updater.local(ROOT)
        self.assertEqual(info["files"], updater.inventory(ROOT))
        for path in ("SKILL.md", "agents/openai.yaml", "references/README.md", "references/README_zh.md"):
            self.assertIn("V" + info["version"], (ROOT/path).read_text(encoding="utf-8"))
        self.assertTrue({"scripts/archive.py", "scripts/backup.py", "scripts/player.html"} <= set(info["files"]))
        fake = json.loads((ROOT/updater.MANIFEST).read_bytes())
        fake["version"] = "100.0.0"
        with self.assertRaises(ValueError):
            updater.verified(json.dumps(fake).encode())

    def test_no_private_fallback(self):
        with patch.object(updater, "run", side_effect=OSError("offline")) as attempts:
            with self.assertRaises(ConnectionError):
                updater.source(ROOT, "")
            args = str(attempts.call_args_list)
            self.assertIn("DreamSoul-AI/knowledge", args)
            self.assertNotIn("DreamSoul-AI/aios", args)
