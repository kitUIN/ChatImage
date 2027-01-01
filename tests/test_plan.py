"""No game, network or previously built jar required."""
import csv
import io
import json
import unittest
from unittest.mock import patch
import zipfile

import mc_catalog
from mc_env import ROOT
import plan


def artifact(mc="1.20.1", minecraft="[1.20,1.20.1]", loader="[47,)"):
    return dict(file="test.jar", sha256="a" * 64, build_mc=mc,
                constraints={"minecraft": minecraft, "loader": loader})


def register(catalog, version="47.2.5", server=None, build=None, mc="1.20.1", loader="forge", **kwargs):
    key = dict(mc=mc, loader=loader, loader_version=version, build=build or version)
    if server:
        key["server"] = server
    row = dict(**key, sha256="b" * 64, stability="stable", basis="Reviewed official release record",
               checked="2026-10-01", source="https://example.invalid/distribution", java=17)
    row.update(kwargs)
    lock = dict(**key, sha256=row["sha256"], dependencies={})
    if not server:
        lock["driver_sha256"] = "d" * 64
    catalog.setdefault("builds", []).append(row)
    catalog.setdefault("locks", []).append(lock)
    return row, lock


def tasks(catalog, layer="L3", server="forge", jar=None):
    matrix = plan.matrix({"forge-1.20": jar or artifact()}, catalog, targets=["forge-1.20"])
    return [j for j in matrix["tasks"] if j["layer"] == layer and j["runtime_mc"] == "1.20.1"
            and j["server"] == (None if layer == "L2" else server)]


def archive(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as out:
        for path, body in entries.items():
            out.writestr(path, body)
    return data.getvalue()


class ReleaseExpansion(unittest.TestCase):
    def test_sample_regression_independent_of_local_builds(self):
        with (ROOT / "docs/ChatImage-Server-Matrix.csv").open(encoding="utf-8-sig", newline="") as file:
            sample = list(csv.DictReader(file))
        # The archived 2.0.0 matrix predates the standalone Fabric 1.20.2 jar.
        for row in sample:
            if row["target"] == "fabric-1.20":
                if row["runtime_mc"] == "1.20.2":
                    row.update(target="fabric-1.20.2", build_mc="1.20.2",
                               publish_spec="1.20.2", basis="declared+build")
                else:
                    row["publish_spec"] = "[1.20,1.20.1]"
        matrix = plan.matrix(targets={r["target"] for r in sample}, catalog={})
        self.assertEqual([matrix["counts"][k] for k in ("targets", "minecraft", "pairs", "assessments")],
                         [45, 32, 60, 360])
        fields = ("target", "loader", "build_mc", "publish_spec", "runtime_mc", "basis")
        self.assertEqual([tuple(r[k] for k in fields) for r in matrix["candidates"]],
                         [tuple(r[k] for k in fields) for r in sample])
        self.assertTrue(all(row["status"] == "BLOCKED" for row in matrix["tasks"]))
        self.assertEqual(len(matrix["tasks"]), len({t["task_id"] for t in matrix["tasks"]}))
        self.assertFalse(any(row["server"] == "quilt" for row in matrix["assessments"]))

    def test_new_target_and_empty_selection(self):
        matrix = plan.matrix(catalog={"releases": ["27.1"]}, targets=["fabric-27.1"])
        self.assertEqual(matrix["counts"]["assessments"], 6)
        self.assertEqual(matrix["candidates"][0]["runtime_mc"], "27.1")
        with self.assertRaisesRegex(ValueError, "Empty"):
            plan.matrix(targets=[])

    def test_numeric_order_explicit_lists_and_invalid_intervals(self):
        releases = ["1.21", "1.21.9", "1.21.7", "1.21.8", "1.21.10"]
        self.assertEqual(plan.expand("[1.21.7,1.21.10]", releases), ["1.21.7", "1.21.8", "1.21.9", "1.21.10"])
        self.assertEqual(plan.expand("[1.21.0,1.21.7,1.21.10]", releases), ["1.21", "1.21.7", "1.21.10"])
        self.assertEqual(plan.expand("[1.21.0]", releases), ["1.21"])
        for spec in ("1.21-rc.1", "[1.21.9,)", "[1.21,1.21.3]", "[1.21.9,1.21]", "[]"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                plan.expand(spec, releases)

    def test_unknown_release_and_failed_build_remain_visible(self):
        result = plan.matrix({"forge-1.20": {"error": "build failed"}}, {"releases": ["1.20.1"]},
                             targets=["forge-1.20"])
        self.assertEqual({p["runtime_mc"] for p in result["candidates"]}, {"1.20", "1.20.1"})
        for row in result["candidates"]:
            self.assertIn("build failed", row["reason"])
            self.assertIn("Unknown release", row["reason"])

    def test_jar_rejection_is_a_conflict_and_explicit_metadata_adds_coverage(self):
        jar = artifact("1.20", ["1.20", "1.20.3"], ">=0.14.10")
        result = plan.matrix({"fabric-1.20": jar}, {}, targets=["fabric-1.20"])
        rows = {r["runtime_mc"]: r for r in result["candidates"]}
        self.assertEqual(rows["1.20.3"]["basis"], "metadata-only")
        self.assertEqual(rows["1.20.1"]["status"], "FAIL")
        self.assertIn("rejects", rows["1.20.1"]["reason"])
        self.assertTrue(all(t["status"] == "FAIL" for t in result["tasks"] if t["runtime_mc"] == "1.20.1"))
        self.assertNotIn("1.20.2", rows)

    def test_package_metadata_and_comparisons(self):
        toml = """
[[dependencies."chatimage"]]
modId="minecraft"
versionRange="[1.21.0,1.21.1]"
[[dependencies.chatimage]]
modId="neoforge"
versionRange="[21,)"
"""
        with zipfile.ZipFile(io.BytesIO(archive({"META-INF/neoforge.mods.toml": toml}))) as jar:
            constraints = plan.jar_constraints(jar, "neoforge")
        self.assertTrue(plan.supports(constraints["minecraft"], "1.21"))
        self.assertFalse(plan.supports(constraints["loader"], "20.9.1"))
        self.assertTrue(plan.supports("[26.4.0.34-beta,)", "26.4.0.34"))
        self.assertFalse(plan.supports("[1.20,1.21)", "1.21.0"))
        self.assertTrue(plan.supports(">=1.18.2- <1.19", "1.18.2"))
        self.assertFalse(plan.supports("[1.19.3]", "1.19.4"))
        with self.assertRaises(ValueError):
            plan.supports("~1.2", "1.2.3")
        inner = archive({"fabric.mod.json": json.dumps({"id": "base", "version": "1.2"})})
        metadata = {"depends": {"minecraft": ["1.20", "1.20.1"], "fabricloader": ">=0.14.10", "base": "*"},
                    "jars": [{"file": "api.jar"}]}
        with zipfile.ZipFile(io.BytesIO(archive({"fabric.mod.json": json.dumps(metadata), "api.jar": inner}))) as jar:
            constraints = plan.jar_constraints(jar, "fabric")
        self.assertEqual(constraints["bundled"], {"base": "1.2"})
        self.assertTrue(plan.supports(constraints["minecraft"], "1.20.1"))


class StableCatalog(unittest.TestCase):
    def test_mirrors_distinct_builds_and_independent_l3(self):
        catalog = {}
        register(catalog)
        register(catalog, "47.3.22")
        official, _ = register(catalog, server="forge", clients=["47.2.5", "47.3.22"])
        catalog["builds"].append(dict(official, source="https://example.invalid/mirror"))
        register(catalog, server="arclight", build="Trials-1.0.5", clients=["47.2.5"])
        register(catalog, "47.3.22", server="arclight", build="Trials-1.0.6", clients=["47.3.22"])
        register(catalog, "0.16.0", server="arclight", build="Trials-1.0.6", loader="fabric")
        self.assertEqual(len(tasks(catalog)), 1)
        self.assertEqual(len(tasks(catalog, "L2")), 2)
        self.assertEqual([j["status"] for j in tasks(catalog, "L4")], ["READY", "READY"])
        hybrids = tasks(catalog, server="arclight")
        self.assertEqual(len(hybrids), 2)
        self.assertEqual(hybrids[0]["control_task_ids"], [tasks(catalog)[0]["task_id"]])
        self.assertCountEqual([j["status"] for j in tasks(catalog, "L4", "arclight")],
                              ["READY", "READY", "BLOCKED", "BLOCKED"])
        del catalog["locks"][0]["driver_sha256"]
        self.assertEqual(tasks(catalog)[0]["status"], "READY")
        self.assertEqual(tasks(catalog, "L4")[0]["status"], "BLOCKED")
        self.assertIn("driver", tasks(catalog, "L4")[0]["reason"])

    def test_native_forge_fallback_keeps_release_channels_and_locks(self):
        catalog = {}
        _, client = register(catalog, "47.1.1", stability="latest")
        server, _ = register(catalog, "47.1.0-beta", server="forge", stability="preview", clients=["47.1.1"])
        self.assertEqual(tasks(catalog, "L2")[0]["channel"], "latest")
        self.assertEqual(tasks(catalog)[0]["channel"], "preview")
        network = tasks(catalog, "L4")[0]
        self.assertEqual(network["status"], "READY")
        self.assertEqual((network["client_channel"], network["server_channel"]), ("latest", "preview"))
        gap = dict(mc="1.20.1", server="forge", loader="forge", status="NO_STABLE",
                   basis="Official list contains only previews", source="https://example.invalid/", checked="2026-09-01")
        catalog["gaps"] = [gap]
        self.assertEqual(tasks(catalog)[0]["status"], "READY")
        catalog["gaps"] = [dict(gap, status="BLOCKED")]
        self.assertEqual(tasks(catalog)[0]["status"], "BLOCKED")
        catalog["gaps"] = [gap]
        del client["driver_sha256"]
        self.assertEqual(tasks(catalog, "L4")[0]["status"], "BLOCKED")
        del server["source"]
        self.assertEqual(tasks(catalog)[0]["status"], "BLOCKED")
        catalog["builds"].pop()
        catalog["locks"].pop()
        self.assertEqual(tasks(catalog)[0]["status"], "NO_STABLE")

    def test_native_fallback_is_not_stable_or_a_hybrid_override(self):
        catalog = {}
        register(catalog, "47.1.0-beta", server="forge")
        register(catalog, "47.1.0-beta", server="arclight")
        self.assertEqual(tasks(catalog)[0]["status"], "READY")
        self.assertEqual(tasks(catalog, server="arclight")[0]["status"], "BLOCKED")
        register(catalog, server="forge")
        self.assertEqual([r["loader_version"] for r in tasks(catalog)], ["47.2.5"])
        catalog["locks"].pop()
        self.assertEqual(tasks(catalog)[0]["status"], "BLOCKED")
        self.assertEqual(len(plan.matrix(catalog=catalog, targets=["forge-1.20"])["prereleases"]), 2)

    def test_neoforge_beta_only_client_and_server(self):
        catalog = {}
        version = "26.4.0.34-beta"
        for server in (None, "neoforge"):
            register(catalog, version, server=server, loader="neoforge", mc="26.4", java=25,
                     stability="preview", clients=[version])
        target = "neoforge-26.4"
        result = plan.matrix({target: artifact("26.4", "[26.4]", f"[{version},)")}, catalog, targets=[target])
        rows = [r for r in result["tasks"] if r["runtime_mc"] == "26.4" and r["server"] in (None, "neoforge")]
        self.assertCountEqual([r["layer"] for r in rows], ["L2", "L3", "L4"])
        self.assertTrue(all(r["status"] == "READY" and r["loader_version"] == version for r in rows))

    def test_unknown_stability_remains_blocked(self):
        catalog = {}
        register(catalog, server="forge", stability="unknown")
        self.assertEqual(tasks(catalog)[0]["status"], "BLOCKED")
        catalog["builds"][-1]["stability"] = "stable"
        self.assertEqual(tasks(catalog)[0]["status"], "READY")

    def test_dependency_lock_and_task_keys(self):
        catalog = {}
        build, lock = register(catalog, server="forge")
        original = tasks(catalog)[0]
        lock["dependencies"] = {"library.jar": "c" * 64}
        self.assertNotEqual(tasks(catalog)[0]["task_id"], original["task_id"])
        build["dependencies"] = {"library.jar": "e" * 64}
        self.assertIn("differs from lock", tasks(catalog)[0]["reason"])
        del build["dependencies"]
        lock["sha256"] = "a" * 64
        self.assertIn("SHA-256", tasks(catalog)[0]["reason"])
        catalog["locks"] = []
        self.assertIn("Missing dependency lock", tasks(catalog)[0]["reason"])
        catalog["builds"], catalog["locks"] = [], [lock]
        self.assertIn("no longer", tasks(catalog)[0]["reason"])

    def test_loader_constraint_and_compatibility(self):
        catalog = {}
        register(catalog, "46.0.0", server="forge")
        self.assertEqual(tasks(catalog)[0]["status"], "N/A")
        register(catalog)
        register(catalog, server="forge", incompatible_clients=["47.2.5"])
        self.assertEqual(tasks(catalog, "L4")[0]["status"], "N/A")

    def test_fabric_api_is_separate_from_minimal(self):
        catalog = {}
        row, lock = register(catalog, "0.16.0", loader="fabric", apis={"0.92": "a" * 64, "0.93": "b" * 64})
        lock["apis"] = dict(row["apis"], **{"0.93": "c" * 64})
        jar = artifact("1.20", ">=1.20", ">=0.14.10")
        result = plan.matrix({"fabric-1.20": jar}, catalog, targets=["fabric-1.20"])
        client = [t for t in result["tasks"] if t["layer"] == "L2" and t["runtime_mc"] == "1.20.1"]
        self.assertEqual([j["profile"] for j in client], ["minimal", "with-api", "with-api"])
        self.assertEqual([j["status"] for j in client], ["READY", "READY", "BLOCKED"])
        self.assertEqual(len({j["task_id"] for j in client}), 3)

    def test_refresh_keeps_lock_set_and_reports_each_change(self):
        old, new = {"releases": ["1.20.1"]}, {"releases": ["1.20.1"]}
        register(old)
        register(old, "47.3.22")
        register(new, sha256="f" * 64)
        register(new, "47.4.0")
        refreshed, changes = mc_catalog.refresh(old, new)
        self.assertEqual(refreshed["locks"], old["locks"])
        for group in changes.values():
            self.assertCountEqual([row["change"] for row in group], ["ADDED", "REMOVED", "CHANGED"])
        new["builds"].append(dict(new["builds"][0], sha256="b" * 64))
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            mc_catalog.refresh(old, new)

    def test_repeated_plans_are_read_only(self):
        with patch("subprocess.Popen", side_effect=AssertionError("external process")), \
                patch("pathlib.Path.write_text", side_effect=AssertionError("write")):
            first = plan.matrix(targets=["forge-1.20"])
            second = plan.matrix(targets=["forge-1.20"])
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
