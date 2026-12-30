"""Negative controls for full V2 endpoint evidence, independent of Minecraft and the core."""
from copy import deepcopy
from hashlib import sha256
import unittest

from v2_events import verify_events, verify_reuse


def mark(rows, endpoint):
    # Deliberately different clocks and generations across endpoints.
    for i, row in enumerate(rows):
        row.update(endpoint=endpoint, case_id="N03", generation=7 if endpoint == "A" else 2,
                   seq=i + 1, monotonic_ns=(90000 if endpoint == "A" else 100) + i)
    return rows


def trace(blob, ref, upload, transfer_id, chunk):
    meta = dict(size=len(blob), sha256=sha256(blob).hexdigest())
    setup = dict(chunk_size=chunk, start=0)
    events = ([dict(type="PUT", **meta), dict(type="ACCEPT", **setup)] if upload else
              [dict(type="GET", ref=ref), dict(type="META", ref=ref, **setup, **meta), dict(type="ACK", next=0)])
    for i, offset in enumerate(range(0, len(blob), chunk)):
        piece = blob[offset:offset + chunk]
        events.append(dict(type="DATA", index=i, raw_len=len(piece), codec=0,
                           wire_len=len(piece), sha256=sha256(piece).hexdigest()))
    events.extend([dict(type="ACK", next=i + 1), dict(type="FIN"),
                   dict(type="STORED", ref=ref, **meta) if upload else dict(type="RECEIVED")])
    return [dict(event, transfer_id=transfer_id) for event in events]


def session():
    return [dict(type=kind, features=5, max_chunk=24576, max_file=1 << 20) for kind in ("HELLO", "WELCOME")]


class EndpointEvidence(unittest.TestCase):
    def setUp(self):
        self.blob = b"a" * 24576 + b"tail"
        self.ref = "ci://" + "a" * 32 + ".gif"
        self.other = "ci://" + "a" * 31 + "b.gif"
        self.sender = session() + trace(self.blob, self.ref, True, "1" * 32, 24576)
        self.sender.append(dict(type="CHAT_SENT", message=self.ref))
        self.receiver = session() + [dict(type="CHAT_RECEIVED", message=self.ref),
                                     dict(type="HOVER", ref=self.ref), dict(type="CONFIRM", ref=self.ref)]
        self.receiver.extend(trace(self.blob, self.ref, False, "2" * 32, 12288))

    def check(self, **kwargs):
        return verify_events(mark(self.sender, "A"), mark(self.receiver, "B"), [self.blob],
                             {self.ref: self.blob}, confirm=True, multi=[0], **kwargs)

    def test_two_and_three_chunks_and_independent_clocks(self):
        result = self.check()[0]
        self.assertEqual((result["upload"]["chunks"], result["download"]["chunks"]), (2, 3))
        self.receiver[8], self.receiver[9] = self.receiver[9], self.receiver[8]
        self.receiver.insert(9, deepcopy(self.receiver[8]))
        self.assertEqual(self.check()[0]["download"]["duplicates"], 1)
        self.receiver[9]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "content"):
            self.check()

    def test_independent_file_limits(self):
        for row in self.sender[:2] + self.receiver[:2]:
            row["features"] |= 16
        self.sender[0]["max_file"] = self.receiver[1]["max_file"] = len(self.blob) - 1
        self.check()
        for field in (self.sender[1], self.receiver[0]):
            field["max_file"] = len(self.blob) - 1
            with self.assertRaisesRegex(ValueError, "file length"):
                self.check()
            field["max_file"] = 1 << 20
        self.sender[1]["features"] &= ~16
        with self.assertRaisesRegex(ValueError, "negotiated limits"):
            self.check()

    def test_all_attachments_stored_before_one_chat(self):
        extra = b"x" * 24576
        up = self.sender[:-1] + trace(extra, self.other, True, "3" * 32, 24576)
        up.append(dict(type="CHAT_SENT", message=self.ref + " " + self.other))
        down = self.receiver + [dict(type="HOVER", ref=self.other)]
        down.extend(trace(extra, self.other, False, "4" * 32, 4096))
        down[2]["message"] = up[-1]["message"]

        def check():
            return verify_events(mark(up, "A"), mark(down, "B"), [self.blob, extra],
                                 {self.ref: self.blob, self.other: extra})

        self.assertEqual(check()[1]["upload"]["chunks"], 1)
        up[-1], up[-2] = up[-2], up[-1]
        with self.assertRaisesRegex(ValueError, "before all STORED"):
            check()
        up.pop()
        with self.assertRaisesRegex(ValueError, "STORED"):
            check()

    def test_invalid_data_terminal_and_connection_evidence(self):
        self.check()
        for label, i, changes in (
                ("old generation", 8, {"generation": 1}),
                ("early request", 5, {"seq": 2}),
                ("short ID", 8, {"transfer_id": "2" * 8}),
                ("wrong ref", 5, {"ref": self.other}),
                ("codec not offered", 8, {"codec": 2, "wire_len": 100}),
                ("empty tail", 10, {"raw_len": 0}),
                ("missing chunk", 9, {"index": 0}),
                ("wrong META", 6, {"sha256": "0" * 64}),
                ("ACK only", -1, {"type": "ACK", "next": 3})):
            with self.subTest(label=label), self.assertRaises(ValueError):
                down = deepcopy(self.receiver)
                down[i].update(**changes)
                verify_events(self.sender, down, [self.blob], {self.ref: self.blob}, confirm=True)
        with self.assertRaisesRegex(ValueError, "Recovered"):
            verify_events(self.sender, self.receiver, [self.blob], {self.ref: self.blob[::-1]})

    def test_early_requests_duplicate_chat_and_suggestion_leaks(self):
        self.receiver.insert(4, self.receiver.pop(5))
        with self.assertRaisesRegex(ValueError, "confirmation"):
            self.check()
        self.receiver.insert(3, self.receiver.pop(4))
        with self.assertRaisesRegex(ValueError, "hover"):
            self.check()
        self.sender.append(deepcopy(self.sender[-1]))
        with self.assertRaisesRegex(ValueError, "CHAT_SENT"):
            self.check()
        for message in ("file:///hidden.png", "D:/secret.png", "ci-draft://123.gif", "/tmp/hidden.gif"):
            self.sender[-1] = dict(type="SUGGEST", message=message)
            with self.assertRaisesRegex(ValueError, "Local URI"):
                self.check()

    def test_only_replayed_fin_can_repeat_the_same_result(self):
        self.sender[-1:-1] = deepcopy(self.sender[-3:-1])
        with self.assertRaises(ValueError):
            self.check()
        self.check(replay=True)
        self.sender[-2]["ref"] = self.other
        with self.assertRaisesRegex(ValueError, "replay changed"):
            self.check(replay=True)

    def test_same_session_reuse_needs_negotiation_and_fresh_reference(self):
        second = trace(self.blob, self.other, True, "3" * 32, 24576)
        up = mark(self.sender + [second[0], second[-1], dict(type="CHAT_SENT", message=self.other)], "A")
        self.assertTrue(verify_reuse(up, self.blob))
        up[1]["features"] = 1
        with self.assertRaisesRegex(ValueError, "not negotiated"):
            verify_reuse(up, self.blob)
        up[1]["features"] = 5
        up[-2]["ref"] = self.ref
        with self.assertRaisesRegex(ValueError, "new reference"):
            verify_reuse(up, self.blob)
