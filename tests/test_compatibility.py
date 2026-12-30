"""Check compatibility case definitions and their release coverage."""
import csv
import json
from pathlib import Path
import unittest

from acceptance import case_table


def read_plan(name):
    path = Path(__file__).resolve().parents[1] / "docs" / f"ChatImage-{name}.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class CompatibilityPlan(unittest.TestCase):
    def setUp(self):
        self.rows = read_plan("Compatibility-Plan")
        self.native = {r["plan_id"]: r for r in self.rows if r["kind"] == "native"}

    def test_all_runtime_loader_pairs_keep_their_release_jar(self):
        expected = [(r["runtime_mc"], r["loader"], r["jar"]) for r in read_plan("Server-Matrix")]
        actual = [(r["runtime_mc"], r["server"].lower(), r["server_jar"]) for r in self.native.values()]
        self.assertCountEqual(actual, expected)

    def test_addon_pins_match_the_planned_server_and_runtime(self):
        path = Path(__file__).resolve().parents[1] / "docs/ChatImage-Compatibility-Addons.json"
        pins = json.loads(path.read_text(encoding="utf-8"))
        for plan_id, pin in pins.items():
            with self.subTest(plan=plan_id):
                row = self.native[plan_id]
                self.assertIn("K14", row["cases"].split("|"))
                self.assertEqual(pin["minecraft"], row["runtime_mc"])
                self.assertEqual(pin["loader"], row["server"])
                self.assertEqual(pin["target"], row["server_target"])
                self.assertRegex(pin["versionId"], r"^[A-Za-z0-9]+$")
                self.assertRegex(pin["file"], r"^[^\\/:]+\.jar$")
                self.assertRegex(pin["sha512"], r"^[0-9a-f]{128}$")
        # The older 1.21 package also lists 1.21.2, but fails its death-message injection.
        self.assertNotEqual(self.native["V17"]["server_target"], "Styled Chat 2.6.1+1.21")

    def test_retired_bridge_does_not_schedule_server_combinations(self):
        self.assertNotIn("K07", case_table("mod-compatibility"))
        for row in self.rows:
            self.assertNotIn("mcbot", " ".join(row.values()).lower())
        for plan in ("V01", "V31", "V34", "V41"):
            with self.subTest(plan=plan):
                row = self.native[plan]
                self.assertEqual(row["server_target"], "仅 ChatImage")
                self.assertEqual(row["focus"], "")
                self.assertEqual(row["cases"], "K01|K10|K11" if plan == "V41" else "K01|K02")

    def test_one_build_per_branch_and_matching_clients(self):
        self.assertEqual(len(self.rows), len({r["plan_id"] for r in self.rows}))
        seen = set()
        cases = case_table("mod-compatibility")
        for row in self.rows:
            with self.subTest(plan=row["plan_id"]):
                kind, mc = row["kind"], row["runtime_mc"]
                self.assertIn(kind, ("native", "hybrid", "plugin"))
                self.assertIn(row["screening"], ("候选", "阻塞"))
                ids = row["client_refs"].split("|")
                clients = [self.native[i] for i in ids]
                self.assertTrue(all(r["runtime_mc"] == mc for r in clients))
                branch = (mc, row["server"], row["platform"].split()[0])
                self.assertNotIn(branch, seen)
                seen.add(branch)
                selected = set(row["cases"].split("|"))
                self.assertFalse(selected - cases.keys())
                if kind == "native":
                    self.assertEqual(ids, [row["plan_id"]])
                    self.assertEqual(row["server"], row["platform"])
                    self.assertTrue(all(cases[k]["category"] == "mod" for k in selected))
                else:
                    self.assertTrue({"K15", "K16"} <= selected)
                    self.assertEqual("K18" in selected, kind == "hybrid")
                    if kind == "plugin":
                        self.assertCountEqual(ids, [k for k, r in self.native.items() if r["runtime_mc"] == mc])
                    else:
                        self.assertEqual([r["server"] for r in clients], [branch[2]])


class CompatibilityCases(unittest.TestCase):
    def test_only_mods_and_plugins_have_cases(self):
        cases = case_table("mod-compatibility")
        self.assertEqual({row["category"] for row in cases.values()}, {"mod", "plugin"})
        base = case_table("check")
        for case_id, row in cases.items():
            with self.subTest(case=case_id):
                self.assertNotIn(case_id, base)
                self.assertFalse(set(row["base_cases"].split("|")) - base.keys())
                if row["category"] == "mod":
                    self.assertEqual(row["server_type"], "")

    def test_plugin_cases_distinguish_server_types(self):
        environments = {"plugin-only", "hybrid"}
        coverage = {server: set() for server in environments}
        for case_id, row in case_table("mod-compatibility").items():
            if row["category"] != "plugin":
                continue
            with self.subTest(case=case_id):
                self.assertIn(row["layer"], {"L3", "L4"})
                servers = set(row["server_type"].split("|"))
                self.assertLessEqual(servers, environments)
                for server in servers:
                    coverage[server].add(row["applies_to"])
        for server, cases in coverage.items():
            self.assertLessEqual({"bukkit-startup", "bukkit-transfer", "chat-plugin", "no-channel"}, cases, server)
        self.assertIn("duplicate-install", coverage["hybrid"])
        self.assertNotIn("duplicate-install", coverage["plugin-only"])
