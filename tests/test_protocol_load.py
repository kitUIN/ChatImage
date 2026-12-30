"""Check the load report math. The actual viewer load is opt-in."""
from copy import deepcopy
import unittest

from protocol_load import compare, distribution, summarize


def sample():
    rows = [dict(viewer=0, file=i, bytes=1024, startNs=i * 10, admissionNs=30, firstDataNs=40,
                 durationNs=50, status="RECEIVED") for i in range(3)]
    return dict(viewers=1, elapsed_ns=1_000_000_000, c2s_bytes=110, s2c_bytes=3100, requests=rows)


class LoadReports(unittest.TestCase):
    def test_nearest_rank_and_measurement_units(self):
        self.assertEqual(distribution(range(1, 21)), dict(n=20, median=10.5, p95=19))
        stats = summarize([sample()], 1, [1024] * 3)
        self.assertEqual(stats["peak_waiting_meta"]["median"], 3)
        self.assertEqual(stats["throughput_mib_s"]["median"], 3 / 1024)
        self.assertEqual(stats["application_bytes"]["median"], 3210)
        self.assertEqual(stats["admission_ms"]["n"], 3)
        self.assertEqual(stats["completion_ms"]["p95"], 50 / 1e6)

    def test_timeout_is_counted_and_missing_or_corrupt_requests_fail(self):
        data = sample()
        data["requests"][1]["status"] = "TIMEOUT"
        stats = summarize([data], 1, [1024] * 3)
        self.assertEqual(stats["failed"], 1)
        self.assertEqual(stats["failure_rate"]["median"], 1 / 3)
        self.assertEqual(stats["completion_ms"]["n"], 2)
        self.assertEqual(stats["throughput_mib_s"]["p95"], 2 / 1024)
        with self.assertRaises(ValueError):
            summarize([data], 1, [42] * 3)
        data["requests"].pop()
        with self.assertRaises(ValueError):
            summarize([data], 1, [1024] * 3)

    def test_compare_identical_conditions_only(self):
        first = dict(status="COMPLETE", conditions=dict(host="a", codec="raw", window=4),
                     summary={"1": summarize([sample()], 1, [1024] * 3)})
        current = deepcopy(first)
        current["summary"]["1"]["application_bytes"]["median"] += 10
        self.assertEqual(compare(current, first)["1"]["application_bytes"]["median"], 10)
        for patch in (dict(host="b"), dict(codec="gzip"), dict(window=8)):
            changed = deepcopy(first)
            changed["conditions"].update(patch)
            with self.assertRaises(ValueError):
                compare(current, changed)
        first["status"] = "FAILED"
        with self.assertRaises(ValueError):
            compare(current, first)
