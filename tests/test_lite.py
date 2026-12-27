#!/usr/bin/env python3
"""Tests for Blob47 Lite.  Run: python3 -I -m unittest discover -s tests"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import blob47_lite as lite  # noqa: E402


def run(*a):
    p = subprocess.run([sys.executable, "-I", str(ROOT / "blob47_lite.py"), *a], capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class TestLite(unittest.TestCase):
    def test_256_to_47(self):
        self.assertEqual(len(lite.MASKS), 47)
        self.assertEqual(len({lite.canonical(m) for m in range(256)}), 47)
        self.assertEqual(lite.canonical(lite.NE), 0)
        self.assertEqual(lite.canonical(255), 255)
        for m in range(256):
            self.assertEqual(lite.canonical(lite.canonical(m)), lite.canonical(m))

    def test_generated_sheets_verify(self):
        for s in (16, 32):
            with tempfile.TemporaryDirectory() as td:
                rc, out, _ = run("gen", "--size", str(s), "--out", td)
                self.assertEqual(rc, 0)
                f = Path(td) / str(s) / f"stone_dungeon_blob47_{s}.png"
                self.assertEqual(run("verify", str(f), "--size", str(s))[0], 0)

    def test_shipped_png_match_generator_and_verify(self):
        for s in (16, 32):
            f = ROOT / "tiles" / str(s) / f"stone_dungeon_blob47_{s}.png"
            self.assertEqual(lite.verify_png(str(f), s), [])
            w, h, rgba = lite.render_sheet(s)
            self.assertEqual(lite.png_decode(f.read_bytes())[2], bytes(rgba))

    def test_verify_detects_problems(self):
        w, h, rgba = lite.render_sheet(16)
        bad = bytearray(rgba)
        k = next(i for i in range(3, len(bad), 4) if bad[i] == 255)
        bad[k] = 100
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.png"
            p.write_bytes(lite.png_encode(w, h, bytes(bad)))
            rc, out, _ = run("verify", str(p))
            self.assertEqual(rc, 1)
            self.assertIn("non-binary alpha", out)
            wrong = Path(td) / "wrong.png"
            wrong.write_bytes(lite.png_encode(w, h, bytes(rgba)))
            self.assertEqual(run("verify", str(wrong), "--size", "32")[0], 1)   # wrong size
            self.assertEqual(run("verify", str(Path(td) / "missing.png"))[0], 2)

    def test_table_and_masks_cli(self):
        rc, out, _ = run("masks")
        self.assertEqual((rc, len(out.splitlines())), (0, 47))
        rc, out, _ = run("table")
        self.assertEqual(len(out.splitlines()), 256)
        self.assertEqual(run()[0], 2)

    def test_binary_alpha_and_outline_present(self):
        t = lite.render_tile(16, 255)
        self.assertEqual(set(t[3::4]), {255})
        iso = lite.render_tile(16, 0)
        self.assertEqual(set(iso[3::4]), {0, 255})
        self.assertIn(lite.THEME["outline"], [tuple(iso[i:i + 3]) for i in range(0, len(iso), 4) if iso[i + 3]])

    def test_no_pro_features_in_lite(self):
        src = (ROOT / "blob47_lite.py").read_text(encoding="utf-8")
        for banned in ("tileset_tres", "terrains_peering_bit", "unity_manifest", "RuleTile", "rule_for_mask", "Lava Rock", "Meadow", "brick", "plank", "panel", "tres"):
            self.assertNotIn(banned, src, banned)
        self.assertEqual({p.name for p in ROOT.glob("*.py")}, {"blob47_lite.py"})


if __name__ == "__main__":
    unittest.main()
