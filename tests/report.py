"""Verify a batch or merge independently collected shards of the same frozen plan."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import json
import re

from artifacts import digest, fingerprint
from mc_project import read_state, write_json
from verify_v2_jars import require


def inventory(root):
    files = {}
    for path in sorted(root.rglob("*")):
        require(path == path.resolve(), "Link in evidence tree")
        if path.is_file() and path != root / "result.json":
            data = path.read_bytes()
            files[path.relative_to(root).as_posix()] = {"size": len(data), "sha256": digest(data)}
    return files


def check_evidence(root, row, task, plan_id, network=None):
    require(re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{8}", row["session_id"]), "Invalid session identifier")
    folder = root / "evidence" / task["task_id"] / row["case_id"] / str(row["attempt"])
    require(folder.resolve() == folder, "Invalid evidence path")
    require(row.get("files") and inventory(folder) == row["files"], "Missing or changed evidence")
    require(read_state(folder / "result.json") == row, "Evidence/result mismatch")
    session = read_state(folder / "session.json")
    for key in ("plan_id", "task_id", "case_id", "attempt", "session_id"):
        require(session[key] == row[key], f"Session mismatch: {key}")
    require(session["plan_id"] == plan_id and session["task"] == task, "Wrong evidence task")
    require(session.get("node") == row.get("node"), "Wrong execution node")
    actual = read_state(folder / "observed.json")
    require(actual["exit_code"] == 0 and actual["sha256"] == task["sha256"] and task["status"] == "READY",
            "Missing clean exit or release identity")
    case = row["case_id"]
    if task["layer"] == "L2" and "sessions" in task:
        from clients.forge import verify_session
        group = next(g for g in task["sessions"] if case in g)
        cases = actual["session_cases"]
        require(session["session_cases"] == cases and (cases == group or cases == [case]),
                "Unplanned client session")
        if cases != group:
            failed = read_state(folder.parents[1] / group[0] / str(row["attempt"]) / "result.json")
            require(failed["status"] == "FAIL" and failed["plan_id"] == plan_id
                    and failed["session_id"] != row["session_id"], "No failed group for isolated fallback")
        require(actual["anchor"] == cases[0], "Invalid client evidence anchor")
        anchor = folder.parents[1] / cases[0] / str(row["attempt"])
        first = read_state(anchor / "result.json")
        require(first["status"] == "PASS" and first["session_id"] == row["session_id"]
                and first["plan_id"] == plan_id and first.get("node") == row.get("node")
                and first["attempt"] == row["attempt"] and read_state(anchor / "observed.json") == actual,
                "Mixed client sessions or attempts")
        if network is None or anchor not in network:
            require(anchor.resolve() == anchor and inventory(anchor) == first["files"], "Changed client evidence")
            verify_session(task, anchor / "client" / row["session_id"], actual, cases)
            if network is not None:
                network[anchor] = True
        return None
    if task["layer"] == "L3":
        server = read_state(folder / "server/server.json")
        steps = ["startup", "list"]
        if case == "S01":
            steps.extend(["create-marker", "write-marker"])
        steps.extend(["read-marker", "stop"])
        require(server == actual and actual["step"] == "complete" and actual["restart"] == (case == "S02")
                and actual["control"] is False and actual["status"]["name"] == task["runtime_mc"]
                and [item["type"] for item in actual["events"]] == steps
                and actual["status"]["protocol"] == 763 and actual["java"] == task["java"]
                and actual["loader"] == task["server_build"] and len(actual["classes"]) == 2
                and "server/console.log" in row["files"] and "server/classes.log" in row["files"],
                "Incomplete server evidence")
        if task.get("authentication") == "offline":
            require(actual["authentication"] == "offline" and actual["bind"] == "127.0.0.1"
                    and actual["released"] is True and re.fullmatch(r"ci-world-[a-f0-9]{12}", actual["world"]),
                    "Unverified offline server")
            return actual["world"], actual["marker"]
        return actual["marker"]
    if task["layer"] == "L2":
        from clients.forge import validate_steps
        from mc_cache import attachment_result, history_result
        from frames import verify_media
        evidence = folder / "client" / row["session_id"]
        log = evidence / f"smoke-{case}.log"
        text = log.read_text(encoding="utf-8", errors="replace")
        runtime = (f"CHATIMAGE_RELEASE {row['session_id']} {task['sha256']} "
                   f"{task['runtime_mc']} {task['loader_version']} {task['java']}")
        require(actual["driver_sha256"] == task["driver_sha256"] and runtime == actual["runtime"]
                and text.count(runtime) == 1, "Missing runtime evidence")
        require(any(evidence.glob("*.png")), "No client frames")
        if case in ("history", "attachment"):
            replay = (history_result(evidence, 0, text) if case == "history"
                      else attachment_result(evidence, 0, log, text))
            require(replay["passed"] and read_state(evidence / f"{case}.json")["passed"], "Cache evidence failed")
        else:
            validate_steps(evidence, case, text)
            if case in ("media", "gif", "commands"):
                manifest = read_state(evidence / "fixtures.json")
                require(manifest["case_id"] == case and manifest["seed"] == row["session_id"][-8:],
                        "Fixtures belong to another case or session")
                require(verify_media(evidence)["passed"] and read_state(evidence / "media.json")["passed"],
                        "Playback evidence failed")
            if case == "commands":
                from mc_smoke import command_result
                prefix = re.search(r"http://127\.0\.0\.1:\d+/" + row["session_id"][-8:] + "-", text)
                require(prefix and command_result(evidence, text, prefix[0], save=False)
                        and read_state(evidence / "commands.json")["passed"], "Command evidence failed")
        return None
    if task["layer"] == "L4":
        import multiplayer
        first = "N01" if case in multiplayer.NETWORK else case
        through = max(k for k in task["cases"] if k in multiplayer.NETWORK) if first == "N01" else case
        require(first in ("N01", "R01") and actual["anchor"] == first and actual["through"] == through
                and actual["authentication"] == task["authentication"] == "offline"
                and session["roles"] == {"A": "local", "B": "local", "server": "local"},
                "Unexpected offline network session")
        directory = root / "evidence" / task["task_id"] / first / str(row["attempt"]) / "network"
        require(directory.resolve() == directory, "Invalid shared network evidence path")
        anchor = read_state(directory.parent / "result.json")
        require(anchor["status"] == "PASS" and anchor["session_id"] == row["session_id"]
                and anchor["plan_id"] == plan_id and anchor["attempt"] == row["attempt"],
                "Network result does not belong to this attempt")
        if network is None:
            network = {}
        if directory not in network:
            proof = multiplayer.validate(directory, task, dict(row, lease_id=actual["lease_id"]), through)
            require(fingerprint(proof) == fingerprint(read_state(directory / "verified.json")),
                    "Network observations differ from evidence")
            network[directory] = proof, actual["lease_id"]
        verified, lease = network[directory]
        require(lease == actual["lease_id"] and case in verified["cases"]
                and fingerprint(verified) == actual["verified"], "Mixed network attempts")
        return None
    raise ValueError("Unknown evidence layer")


def merge(batch, shards, *, partial=False):
    plan = batch["frozen"]
    plan_id = batch["plan_id"]
    require(fingerprint(plan) == plan_id, "Plan fingerprint mismatch")
    expected = {(task["task_id"], c): task for task in plan["tasks"] for c in task["cases"]}
    require(len(expected) == sum(len(t["cases"]) for t in plan["tasks"]), "Duplicate planned case")
    require(all(re.fullmatch(r"L[234]-[a-f0-9]+", task) and re.fullmatch(r"[A-Za-z0-9-]+", case)
                for task, case in expected), "Invalid evidence identifier")
    records, markers, network = defaultdict(dict), {}, {}
    for root, report in shards:
        require(report["plan_id"] == plan_id, "Cannot merge results from a different plan")
        for row in report["results"]:
            key = row["task_id"], row["case_id"]
            number = row["attempt"]
            require(row["plan_id"] == plan_id and key in expected, "Unexpected task or plan")
            require(type(number) is int and number > 0 and number not in records[key], "Invalid or duplicate attempt")
            task = expected[key]
            status = row["status"]
            require(status in ("PASS", "FAIL", "BLOCKED", "N/A", "NO_STABLE", "NOT_RUN"), "Invalid result")
            if status == "PASS":
                require(key[1] not in task["exempt"], "Inapplicable case marked PASS")
                marker = check_evidence(root.resolve(), row, task, plan_id, network)
                if task["layer"] == "L3":
                    identity = (key[0], number, row["session_id"])
                    markers[identity, key[1]] = marker
            elif status in ("N/A", "NO_STABLE"):
                require(task["status"] == status or (status == "N/A" and key[1] in task["exempt"]),
                        "Unproven exemption")
            records[key][number] = status
    missing = expected.keys() - records.keys()
    require(partial or not missing, f"Missing {len(missing)} case(s): {sorted(missing)[:3]}")
    for (identity, case), marker in markers.items():
        if case == "S02":
            require(marker and markers.get((identity, "S01")) == marker, "Restart missing original world evidence")
    counts, unstable, dimensions = Counter(), [], {}
    for key, history in records.items():
        result = history[max(history)]
        if "FAIL" in history.values():
            if result == "PASS":
                unstable.append(list(key))
            result = "FAIL"
        counts[result] += 1
        task = expected[key]
        for field, value in (("case", key[1]), ("layer", task["layer"]), ("target", task["target"]),
                             ("runtime_mc", task["runtime_mc"]), ("profile", task["profile"]),
                             ("loader_version", task["loader_version"]), ("server", task["server"]),
                             ("server_build", task["server_build"]), ("task_id", key[0])):
            if value is not None:
                dimensions.setdefault(field, {}).setdefault(value, Counter())[result] += 1
    valid = counts["PASS"] > 0 and not (counts["FAIL"] or counts["BLOCKED"] or counts["NOT_RUN"]
                                         or plan.get("publication_mismatches"))
    return {"plan_id": plan_id, "counts": dict(counts), "unstable": unstable, "selected_passed": valid and not missing,
            "incomplete": len(missing), "shard_passed": valid,
            "by": dimensions, "expected": len(expected), "attempts": sum(map(len, records.values()))}


def finish(folder, batch, report):
    summary = merge(batch, [(folder, report)], partial=bool(batch.get("shard")))
    report.update(summary)
    kind = batch["frozen"]["kind"]
    write_json(folder / f"{kind}-report.json", report)
    title = "ChatImage acceptance checks" if kind == "check" else f"ChatImage {kind} checks"
    lines = [f"# {title}", "", f"Plan `{summary['plan_id']}`", "",
             "| Result | Cases |", "|---|---:|"]
    lines.extend(f"| {key} | {value} |" for key, value in sorted(summary["counts"].items()))
    lines.extend(["", "This summary covers the selected cases only.", ""])
    if "wall_seconds" in report:
        lines.extend([f"Mode `{batch['frozen']['mode']}` · {report['wall_seconds']} s elapsed", ""])
    if batch.get("scope", {}).get("unimplemented"):
        lines.extend(["Missing drivers for " + ", ".join(batch["scope"]["unimplemented"]), ""])
    lines.extend(["| Task | Case | Node | Session | Result | Evidence |", "|---|---|---|---|---|---|"])
    for row in report["results"]:
        task, case = row["task_id"], row["case_id"]
        path = f"evidence/{task}/{case}/{row['attempt']}/result.json"
        lines.append(f"| {task} | {case} | {row.get('node', 'local')} | {row['session_id']} | {row['status']} | [result]({path}) |")
    (folder / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("reports", nargs="+", type=Path)
    args = cli.parse_args()
    try:
        output = merge(read_state(args.plan), [(p.parent, read_state(p)) for p in args.reports])
        print(json.dumps(output, indent=2))
        raise SystemExit(int(not output["selected_passed"]))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        cli.error(str(exc))
