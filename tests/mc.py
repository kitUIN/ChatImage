"""Prepare, build and run isolated ChatImage projects from a Git checkout."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import mc_eula
import acceptance
import node_pool
from mc_env import (ROOT, LOCAL, LOADERS, affected, changed_files, generator_java, gradle_env,
                    gradle_home, installed_jdks, mod_targets, projects)
from mc_project import INSTANCES, SCENARIOS, prepare, reserve, reset, unique_id, write_json
from mc_run import start, status, stop, wrapper


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    acceptance.register(commands)
    node_pool.register(commands)
    commands.add_parser("list", help="List module names")
    eula = commands.add_parser("eula", allow_abbrev=False, help="Manage local test server EULA consent",
                               description=f"Review the Minecraft EULA at {mc_eula.URL} before opting in.")
    consent = eula.add_mutually_exclusive_group()
    consent.add_argument("--accept", dest="consent", action="store_const", const="accept",
                         help="Accept the Minecraft EULA for test servers in this checkout")
    consent.add_argument("--revoke", dest="consent", action="store_const", const="revoke",
                         help="Disable local reuse and remove generated EULA files")
    consent.add_argument("--status", dest="consent", action="store_const", const="status",
                         help="Show the current local opt-in (default)")
    commands.add_parser("status", help="Show managed game jobs")
    commands.add_parser("stop", help="Request a normal shutdown").add_argument("id", nargs="?")
    clean = commands.add_parser("reset", help="Back up run directories and start fresh next time")
    clean.add_argument("target")
    clean.add_argument("--instance", choices=INSTANCES)
    commands.add_parser("affected", help="List targets affected by Git changes").add_argument(
        "--base", default="HEAD", help="Include commits since the merge base with this local ref")
    for action in ("doctor", "prepare", "build", "test", "client", "server", "network"):
        cmd = commands.add_parser(action)
        cmd.add_argument("target", nargs="?" if action in ("doctor", "build", "test") else None)
        cmd.add_argument("--java", help="Generator Java executable")
        cmd.add_argument("--jdk", help="Override the Gradle JDK directory")
        if action in ("doctor", "prepare"):
            cmd.add_argument("--json", action="store_true")
        if action == "prepare":
            cmd.add_argument("--instance", choices=INSTANCES)
        if action in ("build", "test"):
            selection = cmd.add_mutually_exclusive_group()
            selection.add_argument("--all", action="store_true", help="All active targets")
            selection.add_argument("--affected", action="store_true", help="Targets affected by Git changes")
            cmd.add_argument("--base", default="HEAD")
            cmd.add_argument("--prepare-only", action="store_true", help="Validate generation without Gradle")
            cmd.add_argument("--jobs", type=int, default=1, help="Maximum simultaneous workers")
            if action == "test":
                cmd.add_argument("--scenario", nargs="+", choices=SCENARIOS,
                                 help="Run in-game scenarios using a supported test driver")
                cmd.add_argument("--timeout", type=int, default=900, help="Time limit per game in seconds")
        if action not in ("doctor", "prepare"):
            cmd.add_argument("--offline", action="store_true", help="Pass --offline to Gradle")
        if action in ("client", "server", "network"):
            cmd.add_argument("--detach", action="store_true", help="Start a background job")
            cmd.add_argument("--timeout", type=int, default=900, help="Startup deadline in seconds per game")
            cmd.add_argument("--job", help=argparse.SUPPRESS)
            cmd.set_defaults(port=None, instance="server" if action == "server" else "client-a")
            if action == "client":
                cmd.add_argument("--second", dest="instance", action="store_const", const="client-b")
            else:
                cmd.add_argument("--port", type=int, help="Loopback port for a new server configuration")
    return cli


def doctor(args, targets, jdks):
    selected = [args.target] if args.target else targets
    jars = list((ROOT / "tool").glob("ModMultiVersionTool*.jar"))
    result = dict(python=sys.version.split()[0], git=shutil.which("git"), jdks={k: str(v) for k, v in jdks.items()},
                  generator=str(jars[0]) if len(jars) == 1 else None, local=str(LOCAL),
                  psutil=find_spec("psutil") is not None, pillow=find_spec("PIL") is not None,
                  targets={}, errors=[])
    if not result["generator"]:
        result["errors"].append("Expected one ModMultiVersionTool jar in tool/")
    try:
        result["java"] = generator_java(args.java, jdks)
    except ValueError as exc:
        result["errors"].append(str(exc))
    for target in selected:
        try:
            result["targets"][target] = str(gradle_home(target, args.jdk, jdks))
        except ValueError as exc:
            result["errors"].append(str(exc))
    if not result["psutil"]:
        result["errors"].append("Game supervision needs psutil. Run python -m pip install psutil")
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Python", result["python"], "| Git", result["git"], "| Generator", result.get("java"))
        print("psutil", result["psutil"], "| Pillow (media, history, attachment)", result["pillow"], "| Local", LOCAL)
        for home in sorted(set(result["targets"].values())):
            print(home, "->", ", ".join(k for k, v in result["targets"].items() if v == home))
        for problem in result["errors"]:
            print(problem)
    return int(bool(result["errors"]))


def batch(args, targets, java, jdks, *, folder=None):
    if sum(map(bool, [args.target, args.all, args.affected])) != 1:
        raise ValueError("Choose a target, --all, or --affected")
    selected = affected(targets, changed_files(args.base)) if args.affected else (
        [args.target] if args.target else list(targets))
    if not selected:
        print("No affected Minecraft targets. No builds run.")
        return 0
    scenarios = getattr(args, "scenario", None)
    if args.jobs < 1 or (scenarios and (args.prepare_only or args.timeout <= 0)):
        raise ValueError("Use positive --jobs and --timeout. Scenarios cannot use --prepare-only.")
    folder = folder or LOCAL / "reports" / unique_id()
    folder.mkdir(parents=True)
    report = {}
    print("Report:", folder / "report.json", flush=True)

    def run(target, scenario):
        record = {"stage": scenario or "generate"}
        try:
            if scenario:
                from mc_smoke import check_game
                evidence = folder / target / scenario / unique_id()
                record["evidence"] = str(evidence)
                home = gradle_home(target, args.jdk, jdks)
                record["jdk"] = str(home)
                record.update(check_game(target, targets[target], scenario, evidence, java, home,
                                         args.offline, args.timeout))
            else:
                with reserve(target, "build"):
                    build(target, record)
            record["ok"] = True
            print(target, record["stage"], "OK", flush=True)
        except (OSError, subprocess.SubprocessError, ValueError, SystemExit, ImportError, KeyError,
                zipfile.BadZipFile) as exc:
            record.update(ok=False, error=str(exc))
            print(target, record["stage"], exc, file=sys.stderr)
        return record

    def build(target, record):
        info = prepare(target, targets[target], "build", java)
        record.update(info)
        print(target, "MC", info["minecraft_version"], flush=True)
        if not args.prepare_only:
            record["stage"] = "build"
            home = gradle_home(target, args.jdk, jdks)
            module = Path(info["module"])
            record["jdk"] = str(home)
            log = folder / (target + ".log")
            with log.open("wb") as stream:
                code = subprocess.call(wrapper(module, "build", args.offline), cwd=module,
                                       env=gradle_env(home), stdout=stream, stderr=subprocess.STDOUT)
            if code:
                # A UTF-8 compiler diagnostic must not mask the build failure on a legacy console.
                tail = log.read_text(encoding="utf-8", errors="replace")[-2000:]
                encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
                print(tail.encode(encoding, "backslashreplace").decode(encoding))
                raise ValueError(f"Gradle exited {code}. See {log}")
            from artifacts import freeze
            record["artifact"] = freeze(folder, target, record, targets[target])

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(run, target, scenario): target + ("-" + scenario if scenario else "")
                   for target in selected for scenario in dict.fromkeys(scenarios or [None])}
        for future in as_completed(pending):
            report[pending[future]] = future.result()
            write_json(folder / "report.json", report)
    if not scenarios and not args.prepare_only:
        from artifacts import manifest
        manifest(folder, report)
        print("Artifacts:", folder / "artifacts.json", flush=True)
    return int(not all(row["ok"] for row in report.values()))


def build_selection(args, names):
    """Build only selected game inputs and bind the run to this exact manifest."""
    targets = projects()
    jdks = installed_jdks()
    folder = LOCAL / "reports" / unique_id()
    build_args = argparse.Namespace(target=None, all=True, affected=False, prepare_only=False,
                                    jobs=args.jobs, offline=args.offline, jdk=None)
    batch(build_args, {name: targets[name] for name in names}, generator_java(None, jdks), jdks, folder=folder)
    return folder / "artifacts.json"


def main():
    args = parser().parse_args()
    if args.action in ("client-test", "server-test", "check"):
        return acceptance.main(args, build_selection)
    if args.action in ("worker", "node-info", "pool-key"):
        return node_pool.main(args)
    if args.action == "eula":
        mc_eula.command(args.consent)
        return 0
    if args.action == "status":
        print(json.dumps(list(status()), indent=2))
        return 0
    if args.action == "stop":
        return stop(args.id)
    targets = projects()
    if args.action in ("list", "affected"):
        selected = targets if args.action == "list" else affected(targets, changed_files(args.base))
        for target in selected:
            print(target)
        return 0
    if args.target and args.target not in targets:
        raise ValueError("Unknown target. Use list to see available modules.")
    if args.action in ("client", "server", "network") or getattr(args, "scenario", None):
        targets = {name: targets[name] for name in mod_targets(targets)}
        if args.target and args.target not in targets:
            raise ValueError(f"{args.target} is a server plugin. Use build and install the JAR in plugins/.")
    if args.action == "reset":
        print(json.dumps(reset(args.target, [args.instance] if args.instance else INSTANCES)))
        return 0
    jdks = installed_jdks()
    if args.action == "doctor":
        return doctor(args, targets, jdks)
    java = generator_java(args.java, jdks)
    if args.action in ("test", "build"):
        return batch(args, targets, java, jdks)
    if args.action == "prepare":
        if args.instance is None:
            args.instance = "client-a" if args.target.split("-")[0] in LOADERS else "build"
        with reserve(args.target, args.instance):
            info = prepare(args.target, targets[args.target], args.instance, java)
            if args.instance == "server":
                mc_eula.check_server(Path(info["module"]) / "run", required=False)
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(args.target, "| Minecraft", info["minecraft_version"], "|", args.instance)
            print(info["module"])
        return 0
    if args.timeout <= 0 or (args.port is not None and not 1 <= args.port <= 65535):
        raise ValueError("Invalid startup timeout or server port")
    return start(args, targets[args.target], gradle_home(args.target, args.jdk, jdks), java)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        sys.exit(str(exc))
