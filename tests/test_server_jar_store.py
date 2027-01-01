"""Only immutable library inputs may share protected file data."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from servers import forge, jar_store


class ServerJarStore(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pool = self.root / "pool"
        self.src = self.root / "library.jar"
        self.src.write_bytes(b"first version")

    def stage(self, name, source=None):
        target = self.root / name
        jar_store.copy_library(source or self.src, target, pool=self.pool)
        return target

    @unittest.skipUnless(os.name == "nt", "requires Windows file ACLs")
    def test_immutable_links_are_separate_from_updatable_source(self):
        a, b = self.stage("a.jar"), self.stage("b.jar")
        self.assertTrue(a.samefile(b))
        self.assertFalse(self.src.samefile(a))
        self.assertTrue(jar_store.protected(a))
        with self.assertRaises(PermissionError):
            a.write_bytes(b"overwrite")
        with self.assertRaises(PermissionError):
            with b.open("ab") as stream:
                stream.write(b"append")
        self.src.write_bytes(b"second version")
        c = self.stage("c.jar")
        self.assertFalse(a.samefile(c))
        self.assertEqual(c.read_bytes(), b"second version")
        a.unlink()
        self.assertEqual(b.read_bytes(), b"first version")

    def test_arguments_remain_writable_and_never_link(self):
        args = self.root / "win_args.txt"
        args.write_bytes(self.src.read_bytes())
        out = self.stage("staged.txt", args)
        self.assertFalse(out.samefile(args))
        out.write_text("local")
        self.assertEqual(args.read_bytes(), self.src.read_bytes())
        self.assertFalse(self.pool.exists())

    def test_bad_or_writable_entry_falls_back_to_private_file(self):
        self.pool.mkdir()
        entry = self.pool / jar_store.sha256(self.src)
        for index, data in enumerate([b"wrong version", self.src.read_bytes()]):
            entry.write_bytes(data)
            out = self.stage(f"{index}.jar")
            self.assertFalse(out.samefile(entry))
            self.assertEqual(out.read_bytes(), self.src.read_bytes())
            self.assertEqual(entry.read_bytes(), data)

    def test_unsupported_link_falls_back_without_overwriting(self):
        with patch.object(os, "link", side_effect=OSError("not supported")):
            out = self.stage("new.jar")
            self.assertEqual(out.read_bytes(), self.src.read_bytes())
            out.write_bytes(b"local")
            with self.assertRaises(FileExistsError):
                self.stage("new.jar")
            self.assertEqual(out.read_bytes(), b"local")

    def test_cleanup_is_limited_to_temporary_files_in_the_run(self):
        run = self.root / "server-runs" / "batch" / "session"
        tmp = run / "tmp"
        tmp.mkdir(parents=True)
        (tmp / "scratch").write_bytes(b"data")
        (run / "server.properties").write_bytes(b"settings")
        (self.root / "tmp").mkdir()
        with patch.object(forge, "LOCAL", self.root):
            forge.clean_temporary_files(self.root)
            forge.clean_temporary_files(run)
        self.assertTrue((self.root / "tmp").is_dir())
        self.assertFalse(tmp.exists())
        self.assertEqual((run / "server.properties").read_bytes(), b"settings")
