import os, pathlib, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import downloads_archaeologist as da

class Logic(unittest.TestCase):
    def test_normalized_stem_catches_copies(self):
        self.assertEqual(da.normalized_stem("final_v2_REAL (1).pdf"),
                         da.normalized_stem("final_v2_REAL.pdf"))

    def test_categories(self):
        self.assertEqual(da.category(pathlib.Path("zoom.pkg")), "installers")
        self.assertEqual(da.category(pathlib.Path("Screenshot 1.png")), "screenshots")

    def test_demo_finds_duplicates_and_finals(self):
        r = da.analyze(da._demo())
        self.assertEqual(r["duplicate_groups"], 1)
        self.assertEqual(r["finals"], 4)
        self.assertGreater(r["reclaimable"], 0)

    def test_empty_folder(self):
        self.assertIn("Empty", da.analyze([])["verdict"])

class Scan(unittest.TestCase):
    def test_scan_real_folder_and_hash_dupes(self):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, "a.txt").write_text("same content")
            pathlib.Path(d, "b.txt").write_text("same content")
            pathlib.Path(d, "setup.exe").write_bytes(b"x" * 100)
            entries = da.scan(pathlib.Path(d), hash_dupes=True)
            r = da.analyze(entries)
            self.assertEqual(r["files"], 3)
            self.assertEqual(r["duplicate_groups"], 1)

class Safety(unittest.TestCase):
    def test_deletes_nothing_and_no_network(self):
        src = pathlib.Path(da.__file__).read_text()
        for banned in ("os.remove", "os.unlink", ".unlink(", "shutil.rmtree",
                       "socket", "urllib", "requests"):
            self.assertNotIn(banned, src, f"safety promise broken: {banned}")

if __name__ == "__main__":
    unittest.main()
