"""Import the frozen native/Bukkit 2.0.1 run. Only public fields enter the site."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "data/2.0.1/tests.mjs"
HKT = timezone(timedelta(hours=8))
STATUS = {"VERIFIED": "pass", "UNSTABLE": "retry", "FAIL": "fail"}


def checked(root, name, digest):
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Invalid input {name}")
    return path


def include_loader_tests(report, clients, plugins, bukkit):
    """Replace only the Latest/beta holds, keeping the original core and JAR constraints."""
    manifest = json.loads((report / "manifest.json").read_bytes())
    table = checked(report, "results.csv", manifest["results.csv"])
    channels = {"LATEST_ONLY", "PRERELEASE_ONLY"}
    targets = {key for key, client in clients.items() if client.get("hold") in channels}
    pending = {key for key, item in plugins.items() if item.get("hold") in channels}
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate loader test")
    for row in rows:
        key = row["id"]
        if (row["status"] != "PASS" or row["stage"] != "GAME_PASSED"
                or not re.fullmatch(r"[a-f0-9]{64}", row["receipt_sha256"])):
            raise ValueError(f"Missing verified game result for {key}")
        date = datetime.fromisoformat(row["ended"]).astimezone(HKT).date().isoformat()
        if key in plugins:
            plugin = plugins[key]
            if (plugin["mc"], plugin["server"], plugin["build"]) != (row["mc"], row["server"], row["serverBuild"]):
                raise ValueError(f"Core mismatch for {key}")
            if key not in pending:
                if plugin.get("client") or (row["jars"], row["sha256"]) != (bukkit["jar"], bukkit["sha"]):
                    raise ValueError(f"Unexpected prerequisite {key}")
                continue
            pending.remove(key)
            plugin.pop("hold")
            plugin.update(java=int(row["java"]), status="pass", date=date)
            continue
        branch = key.split(".")[0]
        if branch not in targets:
            raise ValueError(f"Unexpected loader {key}")
        client = clients[branch]
        if (client["mc"], client["loader"], client["build"]) != (row["mc"], row["loader"], row["build"]):
            raise ValueError(f"Loader mismatch for {key}")
        if row["artifact"] not in ("candidate", "release"):
            raise ValueError(f"Unknown build type for {key}")
        if "hold" in client:
            client.pop("hold")
            client.update(jar=row["jars"], sha=row["sha256"], java={}, results={})
            if row["artifact"] == "candidate":
                client["patched"] = True
        if ((client["jar"], client["sha"]) != (row["jars"], row["sha256"])
                or bool(client.get("patched")) != (row["artifact"] == "candidate")
                or not re.fullmatch(r"ChatImage-2\.0\.1\+[\d.]+\+" + client["loader"].lower() + r"\.jar", row["jars"])
                or not re.fullmatch(r"[a-f0-9]{64}", row["sha256"])):
            raise ValueError(f"Product mismatch for {key}")
        mode = {"server": "mod-server", "single": "minimal"}.get(row["case"], row["case"])
        if mode in client["results"]:
            raise ValueError(f"Duplicate scenario {key}")
        client["java"][mode] = int(row["java"])
        client["results"][mode] = [key, "pass", date]
    required = {"minimal", "mod-server", "network-full", "single-view", "single-settings", "single-life",
                "single-input", "single-attachment", *(f"R0{n}" for n in range(2, 8))}
    if pending or any(set(clients[key].get("results", {})) != required | ({"single-preview"} if key == "V36" else set())
                      for key in targets):
        raise ValueError("Incomplete loader results")
    for row in rows:
        plugin = plugins.get(row["id"])
        if not plugin or not plugin.get("client"):
            continue
        client = clients[plugin["client"]]
        hashes = row["sha256"].split("|")
        if (row["jars"].split("|") != [bukkit["jar"], client["jar"]]
                or len(hashes) != 2 or hashes[0] != bukkit["sha"] or not re.fullmatch(r"[a-f0-9]{64}", hashes[1])
                or (row["loader"], row["build"]) != (client["loader"], client["build"])):
            raise ValueError(f"Plugin client mismatch for {row['id']}")
        if hashes[1] != client["sha"]:
            if not client.get("patched") or row["artifact"] != "release":
                raise ValueError(f"Unexpected client change for {row['id']}")
            plugin["clientFile"] = dict(jar=client["jar"], sha=hashes[1])


def include_compatibility(report, clients, plugins):
    """Apply verified 2.0.1 builds by scenario, leaving other JARs and plugin tests intact."""
    builds = json.loads((report / "builds.json").read_bytes())
    if builds["version"] != "2.0.1":
        raise ValueError("Wrong compatibility release")
    products = {}
    for entry in builds["targets"].values():
        jar = checked(report, entry["file"], entry["sha256"])
        products[entry["sha256"]] = jar.name

    def table(name):
        with (report / name).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    date = "2027-01-01"
    verified = {group: json.loads((report / f"{group}-verify.json").read_bytes())
                for group in ("test", "recheck")}
    rows = table("results.csv")
    for group, proof in verified.items():
        counts = Counter(r["status"] for r in rows if r["group"] == group)
        if not proof["evidenceVerified"] or counts != proof["counts"]:
            raise ValueError(f"Inconsistent compatibility results for {group}")
    final = {}
    for row in rows:
        if row["batch"] != verified[row["group"]]["ticket"]:
            raise ValueError("Compatibility batch mismatch")
        final[row["case"]] = row
    expected = {"V32.single-view.V32", "V33.single-view.V33", "V34.single-view.V34",
                "V40.single.V40", "V40.mod-server", "V40.network-full.V40",
                "V55.single-settings.V55", "V55.single-life.V55"}
    if set(final) != expected:
        raise ValueError("Unexpected compatibility scope")
    for key, row in final.items():
        branch, case, *_ = key.split(".")
        client = clients[branch]
        if (row["status"] != "PASS" or row["stage"] != "GAME_PASSED"
                or not re.fullmatch("[a-f0-9]{64}", row["evidence"])
                or (row["game"], row["loader"], row["build"]) != (client["mc"], client["loader"], client["build"])):
            raise ValueError(f"Unverified compatibility result for {key}")
        jar = products[row["sha256"]]
        mode = "minimal" if case == "single" else case
        if branch == "V40" and "hold" in client:
            if client.pop("hold") != "CONSTRAINT_CONFLICT" or jar != "ChatImage-2.0.1+1.20.1+forge.jar":
                raise ValueError("Wrong Forge 46 build")
            client.update(jar=jar, sha=row["sha256"], java={}, results={})
        if jar != client["jar"] or (branch == "V40" and row["sha256"] != client["sha"]):
            raise ValueError(f"Unexpected JAR for {key}")
        client["results"][mode] = [key, "pass", date]
        client["java"][mode] = 21 if branch == "V55" else 17
        if client["sha"] != row["sha256"]:
            client.setdefault("shaByMode", {})[mode] = row["sha256"]

    # The Forge 47 baseline verifies individual checks, not every check in each scenario.
    proof = json.loads((report / "forge-1.20.1-verify.json").read_bytes())
    records = table("forge-1.20.1.csv")
    checks = [r["case"] for r in records if r["status"] == "PASS"]
    if (proof["status"] != "PASS" or proof["cases"] != len(records) or len(records) != len(set(checks))
            or not re.fullmatch("[a-f0-9]{64}", proof["sha256"])
            or set(checks) != {"chat", "commands", "media", "gif", "settings", "reload", "rejoin", "S01", "S02", "N01"}):
        raise ValueError("Incomplete Forge 47 results")
    clients["V41"]["coverage"] = dict(sha=proof["sha256"], date=date, checks=checks)
    # Forge 46 was tested on a native server only. Paper's own startup check is independent.
    paper = plugins["P10.K16.V40"]
    if paper.pop("hold") != "CONSTRAINT_CONFLICT":
        raise ValueError("Unexpected Paper 1.20 client record")
    paper["status"] = "missing"


def include_supplement(report, clients, plugins, bukkit, versions):
    """Update existing scenarios only, using the exact products from the verified runs."""
    manifest = json.loads((report / "manifest.json").read_bytes())

    def verified_file(name):
        return json.loads(checked(report, name, manifest[name]).read_bytes())

    baseline = verified_file("baseline.json")
    checks = baseline["checks"]
    forge = clients["V41"]
    if (baseline["verification"] != {"batchId": baseline["batchId"], "cases": 36, "status": "PASS"}
            or baseline["byLayer"] != {"L2": {"PASS": 21}, "L3": {"PASS": 2}, "L4": {"PASS": 13}}
            or (baseline["mc"], baseline["loader"], baseline["jar"]) != (forge["mc"], forge["build"], forge["jar"])
            or not re.fullmatch("[a-f0-9]{64}", baseline["sha256"]) or len(set(checks)) != 36 or len(checks) != 36):
        raise ValueError("Incomplete Forge 47 baseline")
    forge["coverage"] = dict(sha=baseline["sha256"], date=baseline["date"], checks=checks)

    # Paper #17 startup is a repeated prerequisite. Keep a single record for it.
    expected = {k for k, v in plugins.items() if v.get("hold") == "CORE" or v.get("status") == "missing"}
    expected.add("P10")
    records = verified_file("results.json")
    verifications = verified_file("verifications.json")
    if len(records) != len(expected) or {r["id"] for r in records} != expected:
        raise ValueError("Unexpected or duplicate Bukkit supplement scenarios")
    for row in records:
        key = row["id"]
        item = plugins[key]
        core = versions[key.split(".")[0]]
        proof = verifications[row["ticket"]]
        if (row["status"] != "PASS" or row["stage"] != "GAME_PASSED" or not row["verified"]
                or not proof["evidenceVerified"] or proof["ticket"] != row["ticket"]
                or row["unstable"] or not re.fullmatch("[0-9a-f]{64}", row["receipt"])
                or (row["mc"], row["server"], row["build"]) != (item["mc"], item["server"], item["build"])
                or row["coreSha256"] != core["selected_sha256"] or row["build"] != core["candidate"]
                or row["channel"] not in core["channels"].split("|")
                or (row["channel"] == "STABLE") != (core["result"] == "STABLE")):
            raise ValueError(f"Unverified Bukkit result for {key}")
        client = clients.get(item.get("client"))
        if row["files"][:1] != [bukkit] or len(row["files"]) != (2 if client else 1):
            raise ValueError(f"Unexpected Bukkit artifacts for {key}")
        if client:
            artifact = row["files"][1]
            if ((row["loader"], row["loaderVersion"], artifact["jar"]) != (client["loader"], client["build"], client["jar"])
                    or not re.fullmatch("[0-9a-f]{64}", artifact["sha"]) or row["transfers"] != 8):
                raise ValueError(f"Unverified two-client result for {key}")
            item["clientFile"] = artifact
        item.pop("hold", None)
        item.update(status="pass", java=row["java"], date=row["date"], channel=row["channel"])

    for key, item in plugins.items():
        core = versions[key.split(".")[0]]
        if core["result"] == "STABLE":
            channel = "STABLE" if core["server"] == "Paper" else "default"
            if (core["candidate"] != item["build"] or core["selected_sha256"] != core["local_core"]
                    or channel not in core["channels"].split("|")):
                raise ValueError(f"Unconfirmed stable server build for {key}")
            item["channel"] = channel


def snapshot(report, runner, channels=None, compat=None, supplement=None):
    manifest = json.loads((report / "manifest.json").read_bytes())

    def rows(name):
        path = checked(report, name, manifest[name])
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    # A ticket may span midnight. Use the selected attempt's completion time.
    attempts = {}
    for ticket in rows("tickets.csv"):
        path = ticket["state_relative_to_runner"] + "/" + ticket["summary"]
        summary = json.loads(checked(runner, path, ticket["summary_sha256"]).read_bytes())
        for task in summary["rows"]:
            if task.get("lease") and task.get("ended"):
                attempts[task["lease"]["challenge"]] = task

    evidence = rows("evidence-index.csv")
    if Counter(row["status"] for row in evidence) != Counter(VERIFIED=804, UNSTABLE=27, FAIL=6):
        raise ValueError("Unexpected run totals")
    # The installation table is checked against the actual product and environment below.
    with (report / "installations.csv").open(encoding="utf-8-sig", newline="") as stream:
        installs = {row["id"]: row for row in csv.DictReader(stream)}
    selection = {r["id"]: r["result"] for r in rows("native-versions.csv")}
    clients = {}
    for row in rows("versions.csv"):
        key = row["pair"]
        client = dict(id=key, mc=row["mc"], loader=row["loader"], build=row["build"])
        if int(row["VERSION_BLOCKED"]):
            client["hold"] = selection[key]
        else:
            client.update(jar=row["jar"], sha=row["sha256"], java={}, results={})
        clients[key] = client

    plugins = {}
    items = rows("bukkit-items.csv")
    blocked_cores = {r["id"] for r in items if not r["client"] and r["status"] == "VERSION_BLOCKED"}
    for row in items:
        key = row["id"]
        plugin = dict(id=key, mc=row["mc"], server=row["server"], build=row["build"])
        if row["client"]:
            plugin["client"] = row["client"]
        if row["status"] == "VERSION_BLOCKED":
            plugin["hold"] = "CORE" if key.split(".")[0] in blocked_cores else clients[row["client"]]["hold"]
        plugins[key] = plugin

    bukkit = None
    seen = set()
    for row in evidence:
        key = row["id"]
        attempt = attempts[row["challenge"]]
        if key in seen or attempt["id"] != key or (row["status"] != "FAIL" and attempt["stage"] != "GAME_PASSED"):
            raise ValueError(f"Missing or duplicate game evidence for {key}")
        seen.add(key)
        # .NET writes seven fractional digits. Python 3.10 accepts three or six.
        ended = re.sub(r"\.\d+(?=[+-])", "", attempt["ended"])
        date = datetime.fromisoformat(ended).astimezone(HKT).date().isoformat()
        status = STATUS[row["status"]]
        installation = installs.get(key)
        if installation and (installation["products"], installation["product_sha256"], installation["checks"]) != (
                row["artifacts"], row["product_sha256"], row["checks"]):
            raise ValueError(f"Installation mismatch for {key}")
        if row["scope"] == "bukkit":
            plugin = plugins[key]
            plugin.update(java=int(installation["java"]), status=status, date=date)
            jar, *other = row["artifacts"].split("|")
            sha, *hashes = row["product_sha256"].split("|")
            if bukkit is None:
                bukkit = dict(jar=jar, sha=sha)
            client = clients.get(plugin.get("client"))
            if (bukkit != dict(jar=jar, sha=sha) or other != ([client["jar"]] if client else [])
                    or hashes != ([client["sha"]] if client else [])):
                raise ValueError(f"Plugin product mismatch for {key}")
            continue
        client = clients[key.split(".")[0]]
        if (client["jar"], client["sha"], client["mc"], client["build"]) != (
                row["artifacts"], row["product_sha256"], row["mc"], row["build"]):
            raise ValueError(f"Native product mismatch for {key}")
        mode = installation["mode"] if installation else key.split(".")[1]
        if installation:
            client["java"][mode] = int(installation["java"])
        if mode in client["results"]:
            raise ValueError(f"Duplicate scenario {key}")
        client["results"][mode] = [key, status, date]

    if channels:
        include_loader_tests(channels.resolve(), clients, plugins, bukkit)
    if compat:
        include_compatibility(compat.resolve(), clients, plugins)
    if supplement:
        versions = {r["id"]: r for r in rows("bukkit-versions.csv") if r["id"]}
        include_supplement(supplement.resolve(), clients, plugins, bukkit, versions)

    def encode(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    lines = ["// Generated by scripts/import-201.py. Dates use Hong Kong time.",
             "export const bukkit = " + encode(bukkit)]
    for name, items in (("native", clients), ("plugins", plugins)):
        lines.extend(["", f"export const {name} = ["])
        lines.extend(f"  {encode(item)}," for item in items.values())
        lines.append("]")
    return "\n".join(lines) + "\n"


def followups(path, release=None):
    """Limit the public projection to the tested product, task ID, status and date."""
    runs = {}
    controls = {}
    seen = set()

    def record_native(client, mode, key, status, date, jar, sha):
        run = runs.setdefault(client, dict(client=client, jar=jar, sha=sha, results={}))
        if not re.fullmatch("[0-9a-f]{64}", run["sha"]) or (run["jar"], run["sha"]) != (jar, sha):
            raise ValueError(f"Mixed retest builds for {client}")
        run["results"][mode] = [key, status, date]

    if path:
        with path.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                key = row["id"]
                if key in seen or row["status"] not in ("pass", "retry") or row["date"] != "2027-01-01":
                    raise ValueError(f"Unexpected retest {key}")
                seen.add(key)
                if re.fullmatch(r"[LP]16(\.K16\.V48)?", key):
                    controls[key] = [key, row["status"], row["date"]]
                    continue
                match = re.fullmatch(r"(V(?:08|09|10|24|25))\.(single(?:-[a-z]+)?)\.\1", key)
                if not match or not re.fullmatch(r"ChatImage-2\.0\.1\+1\.\d+(?:\.\d+)?\+fabric\.jar", row["jars"]):
                    raise ValueError(f"Unexpected Fabric product for {key}")
                client, case = match.groups()
                mode = {"single-minimal": "minimal", "single": "with-api"}.get(case, case)
                record_native(client, mode, key, row["status"], row["date"], row["jars"], row["sha256"])

    if release:
        release = release.resolve()
        manifest = json.loads((release / "manifest.json").read_bytes())
        checks_path = checked(release, "checks.csv", manifest["checks.csv"])
        status_map = {"PASS": "pass", "RETRY_PASS": "pass"}
        with checks_path.open(encoding="utf-8-sig", newline="") as source:
            for row in csv.DictReader(source):
                key = row["id"]
                status = status_map.get(row["status"])
                if not status:
                    raise ValueError(f"Unexpected release status for {key}: {row['status']}")
                jars = row["jars"].split("|")
                hashes = row["sha256"].split("|")
                if len(jars) != len(hashes) or any(not re.fullmatch("[0-9a-f]{64}", h) for h in hashes):
                    raise ValueError(f"Invalid release artifacts for {key}")
                if re.fullmatch(r"[LP]\d+", key):
                    controls[key] = [key, status, "2027-01-01"]
                    continue
                if re.fullmatch(r"[LP]\d+\.K16\.V\d+", key):
                    if len(jars) != 2:
                        raise ValueError(f"Expected bukkit+client artifacts for {key}")
                    controls[key] = [key, status, "2027-01-01", jars[1], hashes[1]]
                    continue
                match = re.fullmatch(r"(V(?:08|09|10|24|25))\.(mod-server|network-full|R0[2-7])(?:\.\1)?", key)
                if not match or len(jars) != 1:
                    raise ValueError(f"Unexpected release native task {key}")
                client, mode = match.groups()
                record_native(client, mode, key, status, "2027-01-01", jars[0], hashes[0])

    data = [*runs.values(), {"items": [controls[k] for k in sorted(controls)]}]
    return "// Generated by scripts/import-201.py from the verified follow-ups.\nexport const runs = " + json.dumps(data, indent=2) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, nargs="?")
    parser.add_argument("runner", type=Path, nargs="?")
    parser.add_argument("--retests", type=Path)
    parser.add_argument("--release", type=Path)
    parser.add_argument("--channels", type=Path, help="Verified Forge Latest and NeoForge beta results")
    parser.add_argument("--compat", type=Path, help="Verified Forge 38–40, 46–47 and NeoForge 21.6 results")
    parser.add_argument("--supplement", type=Path, help="Verified Bukkit combinations and full Forge 47 baseline")
    args = parser.parse_args()
    if args.supplement and not args.compat:
        parser.error("--supplement requires --compat")
    if args.compat and not (args.channels and args.report and args.runner):
        parser.error("--compat requires --channels, report and runner")
    if args.report and args.runner:
        original = snapshot(args.report.resolve(), args.runner.resolve(), args.channels, args.compat, args.supplement)
        OUTPUT.write_text(original, encoding="utf-8")
    if args.retests or args.release:
        OUTPUT.with_name("retests.mjs").write_text(followups(args.retests, args.release), encoding="utf-8")
