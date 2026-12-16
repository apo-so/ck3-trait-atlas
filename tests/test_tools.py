"""Exercise failure paths and a genuine one-field update in disposable directories."""

import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.pipeline import ROOT, save, load, json_file, sha, build, unpack, convert
from tools.check import check_data, verify
from tools.accept_update import BASE, EXTRA, review, install


class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="atlas-check-")
        cls.addClassCleanup(temp.cleanup)
        cls.live = Path(temp.name).resolve() / "previous"
        cls.stage = cls.live.parent / "candidate"
        cfg = load(ROOT / "atlas.json")
        cls.cfg = cfg
        cls.names = sorted(BASE | (EXTRA if cfg["has_special_view"] else set()))
        for folder in [cls.live, cls.stage]:
            for name in cls.names:
                save(folder / name, (ROOT / name).read_bytes())
        group = next(iter(cfg["collections"]))
        data = load(cls.stage / "data/atlas.json")
        sample = next(iter(data[group].values()))
        sample["n"] += "（测试）"
        json_file(cls.stage / "data/atlas.json", data)
        cls.dist = cls.stage / "dist"
        manifest = build(cls.stage, cls.dist)
        cls.report = {
            "prior_build": cfg["game_build"],
            "source_build": str(cfg["game_build"]),
            "counts": cfg["collections"],
            "dist": manifest,
            "files": {
                name: {
                    "before": sha((cls.live / name).read_bytes()),
                    "after": sha((cls.stage / name).read_bytes()),
                }
                for name in cls.names
            },
        }
        json_file(cls.stage / "report.json", cls.report)
        cls.group = group

    def test_applied_change_survives_compression(self):
        edits = review(self.live, self.stage)
        self.assertEqual([n for n, b, a in edits], ["data/atlas.json"])
        path = self.live / "data/atlas.json"
        before = path.read_bytes()
        try:
            backup = install(self.live, edits)
            self.assertEqual((backup / "data/atlas.json").read_bytes(), before)
            self.assertEqual(path.read_bytes(), (self.stage / "data/atlas.json").read_bytes())
            with self.assertRaisesRegex(ValueError, "Source or candidate changed"):
                review(self.live, self.stage)
            full = (self.dist / self.cfg["full_file"]).read_text(encoding="utf8")
            light = convert(full, self.live)
            self.assertEqual(light.encode(), (self.dist / self.cfg["file"]).read_bytes())
            self.assertTrue(
                next(iter(unpack(light)[0]["data"][self.group].values()))["n"].endswith("（测试）")
            )
        finally:
            save(path, before)

    def test_build_label_follows_candidate_metadata(self):
        from tools.pipeline import bind_game_build
        label = "<footer>Build 1234</footer>"
        previous = {"version": "v0.1.1", "game_build": 5678}
        fresh = {"version": "v0.1.2", "game_build": 5678}
        self.assertEqual(bind_game_build(label, previous), label)
        self.assertEqual(bind_game_build(label, fresh), "<footer>Build 5678</footer>")
        for key in ("file", "full_file"):
            html = (self.dist / self.cfg[key]).read_text(encoding="utf8")
            expected = str(self.cfg["game_build"])
            self.assertIn("Build " + expected, html)
            if self.cfg["has_special_view"]:
                embedded = unpack(html)[0]["extra"]
                self.assertIn("Build " + expected, embedded)
                self.assertIn('const D={"build":"' + expected + '"', embedded)

    def test_missing_entry(self):
        data = load(self.stage / "data/atlas.json")
        data[self.group].pop(next(iter(data[self.group])))
        with self.assertRaisesRegex(ValueError, "Wrong group size"):
            check_data(self.cfg, {"data": data})

    def test_corrupt_art(self):
        f = self.stage / "assets/webp.json"
        before = f.read_bytes()
        try:
            a = load(f)
            a[0] = a[1]
            json_file(f, a)
            with self.assertRaisesRegex(ValueError, "Artwork checksum"):
                verify(self.stage, self.dist)
        finally:
            save(f, before)

    def test_unexpected_path(self):
        f = self.stage / "report.json"
        try:
            json_file(f, dict(self.report, files={**self.report["files"], "../outside": {}}))
            with self.assertRaisesRegex(ValueError, "file list"):
                review(self.live, self.stage)
        finally:
            json_file(f, self.report)

    def test_stale_page(self):
        f = self.dist / self.cfg["full_file"]
        before = f.read_bytes()
        try:
            save(f, before + b" ")
            with self.assertRaisesRegex(ValueError, "template"):
                verify(self.stage, self.dist)
        finally:
            save(f, before)

    def test_wrong_hash_list(self):
        f = self.dist / "SHA256SUMS.txt"
        before = f.read_bytes()
        try:
            save(f, b"")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                verify(self.stage, self.dist)
        finally:
            save(f, before)

    def test_concurrent_edit_does_not_get_overwritten(self):
        a, b = self.names[:2]
        old_a = (self.live / a).read_bytes()
        old_b = (self.live / b).read_bytes()
        try:
            save(self.live / b, b"new unrelated edit")
            with self.assertRaisesRegex(ValueError, "Changed since review"):
                install(self.live, [(a, old_a, b"changed"), (b, old_b, b"should not be applied")])
            self.assertEqual((self.live / a).read_bytes(), old_a)
            self.assertEqual((self.live / b).read_bytes(), b"new unrelated edit")
        finally:
            save(self.live / a, old_a)
            save(self.live / b, old_b)


if __name__ == "__main__":
    unittest.main(verbosity=2)
