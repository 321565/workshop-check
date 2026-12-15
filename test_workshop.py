"""Plain-text fixtures only. The checks do not download or execute a mod."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import references as refs
import workshop_check as wc
from report_view import render


class WorkshopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name).resolve()
        self.content = self.work / "library" / "steamapps" / "workshop" / "content"
        self.item = self.content / "294100" / "900004"
        self.item.mkdir(parents=True)
        self.one = self.item / "about.txt"
        self.one.write_bytes(b"first")

    def make_snapshot(self):
        report = wc.save(wc.scan(self.content), self.work / "before", source=self.content)
        return report.with_name("snapshot.json")

    def reasons(self, result):
        return [e["reason"] for e in result["findings"]]

    def test_cli_real_files_and_same_size_change(self):
        mod = self.item / "Map.dll"
        mod.write_bytes(b"alpha")
        first = self.make_snapshot()
        original = mod.stat()
        mod.write_bytes(b"bravo")
        os.utime(mod, ns=(original.st_atime_ns, original.st_mtime_ns))
        (self.item / "texture.png.exe").write_bytes(b"plain text")
        (self.item / "zh.txt").write_text("小地图", encoding="utf-8")
        after = self.work / "now"
        result = subprocess.run([sys.executable, "-B", str(Path(wc.__file__).resolve()),
                                 str(self.content), "--previous", str(first), "--out", str(after)],
                                cwd=self.work, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        saved = json.loads((after / "snapshot.json").read_bytes())
        self.assertEqual(saved["changes"]["294100/900004/Map.dll"], "modified")
        self.assertEqual(len(saved["changes"]), 3)
        self.assertIn("changed_code", self.reasons(saved))
        self.assertIn("disguise", self.reasons(saved))
        self.assertNotIn("zh.txt", str(saved["findings"]))
        self.assertNotIn(str(self.work), json.dumps(saved, ensure_ascii=False))
        self.assertEqual(mod.read_bytes(), b"bravo")
        view = (after / "report.html").read_text(encoding="utf-8")
        self.assertIn("有 2 处值得看一眼", view)
        self.assertIn("2 things to check", view)
        self.assertIn("zh.txt", view)

    def test_plain_libraries_are_not_a_verdict(self):
        (self.item / "CoolFeature.dll").write_bytes(b"just text")
        (self.item / "voice.zip").write_bytes(b"not a real archive")
        d = wc.scan(self.content.parents[2])
        self.assertTrue(d["complete"])
        self.assertEqual(wc.exit_status(d), 0)
        self.assertEqual(d["sizes"]["packed"], 1)
        self.assertEqual(d["sizes"]["code"], 1)
        self.assertIn("CoolFeature.dll", render(d))
        self.assertEqual(d["scope"], wc.scan(self.content)["scope"])
        self.assertEqual(wc.scan(self.item)["items"], ["294100/900004"])

    def test_published_item_ids_are_scoped_to_one_game(self):
        for game in ["108600", "294100"]:
            p = self.content / game / "3681934105"
            p.mkdir(parents=True)
            (p / "readme.txt").write_bytes(b"fixture")
        signals = wc.scan(self.content)["findings"]
        self.assertEqual([(s["reason"], s["path"]) for s in signals], [("item", "108600/3681934105")])

    def test_matching_uses_bytes_not_a_filename(self):
        known = hashlib.md5(b"first", usedforsecurity=False).hexdigest()
        with patch.object(refs, "WALLPAPER_MD5", {known}):
            self.assertEqual(self.reasons(wc.scan(self.item)), ["digest"])
            self.one.write_bytes(b"FIRST")
            self.assertFalse(self.reasons(wc.scan(self.item)))

    def test_name_alone_is_not_a_digest(self):
        (self.item / "MetroLineExtensions.DLL").write_bytes(b"only text")
        found = wc.scan(self.item)["findings"]
        self.assertEqual([(f["reason"], f["level"]) for f in found], [("name", 1)])

    def test_selective_trace_check_and_escape(self):
        steam = self.work / "client"
        steam.mkdir()
        for n in ("steam.exe", "steam_real.exe"):
            (steam / n).write_bytes(b"placeholder")
        self.assertEqual(wc.scan(self.content)["extra"]["client"], "off")
        data = wc.scan(self.content, steam=steam)
        self.assertEqual(self.reasons(data), ["trace"])
        data["findings"][0]["path"] = '1/2/<img src=x onerror="bad">_\u202etxt'
        view = render(data)
        self.assertNotIn("<img", view)
        self.assertIn("&lt;img", view)
        self.assertIn("\\u202e", view)
        self.assertNotIn("\u202e", view)
        self.assertNotIn("<script", view)
        self.assertIn("script-src 'none'", view)
        self.assertNotIn(str(self.work), view)

    @unittest.skipUnless(os.name == "nt", "Windows location")
    def test_optional_profile_lookup_is_scoped(self):
        p = self.work / "SteamAlertDemo" / "Application Frame Host.exe"
        p.parent.mkdir()
        p.write_bytes(b"placeholder")
        with patch.dict(os.environ, {"LOCALAPPDATA": str(self.work)}):
            self.assertEqual(wc.scan(self.item)["extra"]["profile"], "off")
            self.assertEqual(wc.scan(self.item, local_alert=True)["extra"]["profile"], "found")

    def test_skip_is_not_a_deletion(self):
        (self.item / "game.dll").write_bytes(b"ordinary")
        baseline = self.make_snapshot()
        with patch.object(wc, "MAX_FILE", 5):
            d = wc.scan(self.content, baseline)
        self.assertFalse(d["complete"])
        self.assertFalse(d["changes"])
        self.assertEqual(wc.exit_status(d), 2)
        self.assertIn("size", [x["reason"] for x in d["gaps"]])
        (self.item / "game.dll").unlink()
        gone = wc.scan(self.content, baseline)
        self.assertEqual(self.reasons(gone), ["removed_code"])

    def test_read_error_keeps_name_signal_and_marks_gap(self):
        self.one.rename(self.item / "SteamAlertCore.dat")
        with patch.object(wc, "read_file", side_effect=OSError("busy")):
            data = wc.scan(self.content)
        self.assertEqual(self.reasons(data), ["name"])
        self.assertEqual(wc.exit_status(data), 2)
        self.assertTrue(any(g["reason"] == "read" for g in data["gaps"]))

    def test_no_previous_must_not_hide_missing_files(self):
        self.one.unlink()
        d = wc.scan(self.content)
        self.assertFalse(d["complete"])
        self.assertEqual(wc.exit_status(d), 2)
        self.assertNotIn("No matches in the files read", render(d))

    def test_refuse_partial_wrong_or_duplicate_snapshot_fields(self):
        prev = self.make_snapshot()
        with self.assertRaises(wc.CheckError):
            wc.scan(self.item, prev)
        data = json.loads(prev.read_bytes())
        data["complete"] = False
        prev.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(wc.CheckError):
            wc.scan(self.content, prev)
        prev.write_text('{"x":1,"x":2}', encoding="utf-8")
        with self.assertRaises(wc.CheckError):
            wc.scan(self.content, prev)

    def test_refuse_overwrite_and_internal_output(self):
        d = wc.scan(self.item)
        for dest in (self.content / "reports", self.item / "a", self.work):
            with self.assertRaises(wc.CheckError):
                wc.save(d, dest, source=self.item)
        self.assertEqual(list(self.item.iterdir()), [self.one])

    def test_demo_does_not_need_a_connected_game_drive(self):
        # The desktop window may still show a missing library from a previous check.
        offline = self.work / "offline" / "steamapps" / "workshop" / "content"
        data = wc.demo()
        report = wc.save(data, self.work / "example", source=offline)
        self.assertTrue(report.is_file())
        self.assertTrue(json.loads(report.with_name("snapshot.json").read_bytes())["demo"])
        self.assertFalse(offline.exists())
        with self.assertRaises((OSError, wc.CheckError)):
            wc.scan(offline)
        # A demo still cannot write to the user's Workshop tree, even if the
        # item previously selected in the window is no longer installed.
        removed = self.item.parent / "123456"
        for selected in (self.item, removed):
            with self.assertRaises(wc.CheckError):
                wc.save(data, self.content / "no-report-here", source=selected)
        self.assertFalse((self.content / "no-report-here").exists())

    def test_handle_and_path_times_may_differ_but_drift_is_rejected(self):
        actual = os.fstat
        def changed(offset):
            def stat_file(fd):
                st = actual(fd)
                return SimpleNamespace(st_ctime_ns=st.st_ctime_ns + next(offset), st_dev=st.st_dev,
                                       st_ino=st.st_ino, st_mode=st.st_mode,
                                       st_mtime_ns=st.st_mtime_ns, st_size=st.st_size)
            return stat_file
        st = self.one.lstat()
        with patch.object(os, "fstat", changed(iter([1, 1]))):
            self.assertEqual(wc.read_file(self.one, st)[0], hashlib.sha256(b"first").hexdigest())
        with patch.object(os, "fstat", changed(iter([1, 2]))):
            with self.assertRaises(OSError):
                wc.read_file(self.one, st)

    def test_no_follow(self):
        outside = self.work / "outside"
        outside.mkdir()
        (outside / "ignored.cmd").write_bytes(b"plain")
        try:
            (self.item / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("OS requires permission to create a symlink")
        data = wc.scan(self.content)
        self.assertFalse(data["complete"])
        self.assertEqual(len(data["files"]), 1)
        self.assertEqual([r["reason"] for r in data["gaps"]], ["link"])
        with self.assertRaises(wc.CheckError):
            wc.scope_of(self.item / "link")

    def test_demo_cannot_become_a_personal_snapshot(self):
        data = wc.demo()
        self.assertTrue(data["demo"] and data["complete"])
        self.assertIn("Demo · synthetic files", render(data))
        data["scope"] = wc.scope_of(self.content)[2]
        prev = self.work / "fixture.json"
        prev.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(wc.CheckError):
            wc.scan(self.content, prev)


if __name__ == "__main__":
    unittest.main()
