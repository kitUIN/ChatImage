"""V2 transfer evidence must come from the correct endpoints and one publication."""
from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import transfer


class TransferEvidence(unittest.TestCase):
    key = "a" * 32 + ".gif"
    up = """[V2 up DATA 12345678 - 0/2 21000]
[V2 up DATA 12345678 - 1/2 1980]
[V2 up STORED 12345678 aaaaaaaa 2/2 26000]
"""
    down = """[V2 down GET 87654321 aaaaaaaa 0/0 35]
[V2 down DATA 87654321 aaaaaaaa 1/3 12000]
[V2 down DATA 87654321 aaaaaaaa 0/3 12000]
[V2 down DATA 87654321 aaaaaaaa 2/3 2000]
[V2 down RECEIVED 87654321 aaaaaaaa 3/3 26000]
"""

    def evidence(self, upload, download):
        with tempfile.TemporaryDirectory() as tmp:
            server, viewer = Path(tmp) / "server.log", Path(tmp) / "viewer.log"
            server.write_text(upload, encoding="utf-8")
            viewer.write_text(download, encoding="utf-8")
            args = ["transfer.py", str(server), str(viewer), self.key, "--multi"]
            with patch("sys.argv", args), redirect_stdout(StringIO()) as output, self.assertRaises(SystemExit) as exit:
                transfer.main()
            result = json.loads(output.getvalue())
            self.assertEqual(exit.exception.code == 0, result["chunk_evidence"])
            return result["chunk_evidence"]

    def test_independent_windows_and_codecs_with_the_same_original(self):
        self.assertTrue(self.evidence(self.up, self.down))

    def test_requires_consistent_size_complete_chunks_and_one_terminal_per_side(self):
        self.assertFalse(self.evidence(self.up, self.down.replace("26000", "27000")))
        self.assertFalse(self.evidence(self.up.replace("0/2", "1/2"), self.down))
        self.assertFalse(self.evidence(self.up, self.down + self.down.splitlines()[-1]))
        self.assertFalse(self.evidence(self.up, self.down.replace("3/3", "2/3")))

    def test_no_evidence_from_chat_or_ambiguous_short_ids(self):
        self.assertFalse(self.evidence(self.up, "[CHAT] " + self.down))
        self.assertFalse(self.evidence(self.up + self.up.replace("12345678", "33333333"), self.down))
        self.assertFalse(self.evidence(self.up, self.down.replace("aaaaaaaa", "aaaabbbb")))
        self.assertFalse(self.evidence(self.up, self.down.replace("aaaaaaaa 1/3", "- 1/3")))
        self.assertFalse(self.evidence(self.up, self.down.replace("2/3 2000", "2/3 0")))
        self.assertFalse(self.evidence(self.up.replace("26000", "90000"), self.down.replace("26000", "90000")))

    @unittest.skipUnless(find_spec("PIL"), "Pillow is needed to load the cache checker")
    def test_integrated_server_also_accepts_independent_counts(self):
        from mc_cache import attachment_result
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "source.sha256").write_text("0" * 64, encoding="ascii")
            path = folder / "smoke-attachment.log"
            key = "ci://" + self.key.replace(".gif", ".png")
            log = self.up + f"ATTACHMENT_SUBMITTED {key}\nATTACHMENT_CLEARED {key}\nATTACHMENT_REHOVER {key}\n"
            path.write_text(log + self.down, encoding="utf-8")
            result = attachment_result(folder, 0, path, log + self.down)
            self.assertTrue(result["checks"]["all_blocks_both_directions"])
            self.assertEqual((result["server_blocks"], result["client_blocks"]), (2, 3))
            self.assertFalse(result["passed"])  # No file or framebuffer evidence.
