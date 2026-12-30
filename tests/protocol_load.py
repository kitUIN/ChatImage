"""Measure standalone V2 application traffic. Run explicitly, outside CI and Minecraft."""
import argparse
from hashlib import sha256
import json
from math import ceil, isfinite
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from unittest import SkipTest

import mc_env
from mc_project import read_state, unique_id, write_json
from test_v2_transport import classpath

DRIVER = Path(__file__).resolve().parent / "drivers/network/V2LoadCheck.java"
FILES = ("chart.png", "loop.gif", "chunks.gif")
JVM = ["-Xms32m", "-Xmx256m", "-Djava.io.tmpdir=.", "-Dchatimage.raw=false", "-Dchatimage.reuse=false"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def distribution(values):
    values = sorted(values)
    if not values:
        return {"n": 0, "median": None, "p95": None}
    if not all(isfinite(x) and x >= 0 for x in values):
        raise ValueError("Invalid metric")
    return dict(n=len(values), median=median(values), p95=values[ceil(.95 * len(values)) - 1])


def summarize(samples, viewers, sizes):
    expected = {(viewer, file) for viewer in range(viewers) for file in range(len(sizes))}
    rates, app, failures, admissions, first, completed, peaks = [], [], [], [], [], [], []
    failed_total = 0
    for sample in samples:
        requests = sample["requests"]
        if (sample["viewers"] != viewers or not expected or sample["elapsed_ns"] <= 0
                or len(requests) != len(expected) or {(r["viewer"], r["file"]) for r in requests} != expected):
            raise ValueError("Missing, repeated or unrelated requests")
        good = 0
        failed = 0
        queue = []
        for row in requests:
            queue.append((row["startNs"], 1))
            if row["admissionNs"] >= 0:
                queue.append((row["startNs"] + row["admissionNs"], -1))
            if row["status"] != "RECEIVED":
                failed += 1
                continue
            if (row["bytes"] != sizes[row["file"]] or not 0 <= row["admissionNs"] <= row["firstDataNs"]
                    <= row["durationNs"] <= sample["elapsed_ns"] - row["startNs"]):
                raise ValueError("Inconsistent completion evidence")
            good += row["bytes"]
            admissions.append(row["admissionNs"] / 1e6)
            first.append(row["firstDataNs"] / 1e6)
            completed.append(row["durationNs"] / 1e6)
        rates.append(good * 1e9 / sample["elapsed_ns"] / (1 << 20))
        app.append(sample["c2s_bytes"] + sample["s2c_bytes"])
        failures.append(failed / len(requests))
        failed_total += failed
        pending = peak = 0
        for _, change in sorted(queue):
            pending += change
            peak = max(peak, pending)
        peaks.append(peak)
    if not samples:
        raise ValueError("No load samples")
    return {"throughput_mib_s": distribution(rates), "application_bytes": distribution(app),
            "failure_rate": distribution(failures), "admission_ms": distribution(admissions),
            "first_data_ms": distribution(first), "completion_ms": distribution(completed),
            "peak_waiting_meta": distribution(peaks), "failed": failed_total, "requests": len(expected) * len(samples)}


def compare(current, baseline):
    if current["conditions"] != baseline["conditions"] or baseline["status"] != "COMPLETE":
        raise ValueError("Baseline requires an identical host, runtime, driver, workload and successful run")
    if set(current["summary"]) != set(baseline["summary"]):
        raise ValueError("Different viewer cohorts")
    deltas = {}
    for viewers, observed in current["summary"].items():
        prior = baseline["summary"][viewers]
        if prior["failed"] or prior["requests"] != observed["requests"]:
            raise ValueError("Failed or incomplete baseline")
        deltas[viewers] = {name: {k: None if metric[k] is None else metric[k] - prior[name][k]
                                  for k in ("median", "p95")}
                           for name, metric in observed.items() if isinstance(metric, dict)}
    return deltas


def execute(args):
    from fixtures import generate
    if args.samples < 1 or len(set(args.viewers)) != len(args.viewers):
        raise ValueError("Choose positive --samples and distinct viewer cohorts")
    jdks = mc_env.installed_jdks()
    if 17 not in jdks:
        raise ValueError("Install JDK 17 for the standalone load driver")
    jars = classpath()
    java = jdks[17] / "bin" / ("java" + mc_env.EXE)
    folder = mc_env.LOCAL / "reports" / unique_id() / "protocol-load"
    folder.mkdir(parents=True)
    report = folder / "load.json"
    print("Protocol load report:", report, flush=True)
    data = dict(status="FAILED", samples={}, summary={})
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            cp = os.pathsep.join(map(str, [root, *jars]))
            subprocess.run([java.with_name("javac" + mc_env.EXE), "-encoding", "UTF-8", "-proc:none",
                            "-d", root, "-cp", cp, DRIVER], timeout=60, check=True)
            assets = generate(root, "load", seed=args.seed, role="A", case_id="protocol-load")
            for name in FILES:
                assets[name].rename(root / name)
            conditions = dict(host=sha256(platform.node().encode()).hexdigest(), system=platform.platform(),
                              cpu=platform.processor(), processors=os.cpu_count(), java=digest(jdks[17] / "release"),
                              dependencies=[digest(p) for p in jars], driver=digest(DRIVER), runner=digest(Path(__file__)),
                              assets={name: digest(root / name) for name in FILES}, seed=args.seed, jvm=JVM,
                              viewers=args.viewers, repeats=args.samples, window=args.window, codec=args.codec)
            data["conditions"] = conditions
            key = sha256(json.dumps(conditions, sort_keys=True).encode()).hexdigest()
            baseline = args.baseline or (mc_env.LOCAL / "protocol-load" / (key + ".json"))
            previous = None
            if args.baseline or (not args.no_baseline and baseline.exists()):
                previous = read_state(baseline)
                if previous["conditions"] != conditions or previous["status"] != "COMPLETE":
                    raise ValueError("Mismatched or failed protocol load baseline")
            sizes = [(root / name).stat().st_size for name in FILES]
            for count in args.viewers:
                samples = data["samples"][str(count)] = []
                for _ in range(args.samples):
                    output = subprocess.run([java, *JVM, "-cp", cp, "V2LoadCheck", str(count), str(args.window),
                                             "0" if args.codec == "raw" else "1"],
                                            cwd=root, stdout=subprocess.PIPE, timeout=100, check=True)
                    samples.append(json.loads(output.stdout))
                    if any(root.rglob("*.part")):
                        raise ValueError("Unreleased transfer temporary file")
                summary = data["summary"][str(count)] = summarize(samples, count, sizes)
                print(f"{count} viewer(s), {summary['requests']} requests, {summary['failed']} failed", flush=True)
        if previous is not None:
            data["delta_from_baseline"] = compare(data, previous)
            data["baseline"] = "compared"
        if any(s["failed"] for s in data["summary"].values()):
            return 1
        data["status"] = "COMPLETE"
        if args.no_baseline:
            data["baseline"] = "disabled"
        elif previous is None:
            baseline.parent.mkdir(parents=True, exist_ok=True)
            data["baseline"] = "created"
            # Never overwrite another run's first baseline, even with simultaneous starts.
            with baseline.open("x", encoding="utf-8") as out:
                json.dump(data, out, indent=2)
        return 0
    except Exception as exc:
        data.update(status="FAILED", error=str(exc))
        raise
    finally:
        write_json(report, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--viewers", nargs="+", type=int, choices=(1, 10, 50), default=[1, 10, 50])
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument("--seed", type=int, default=73)
    parser.add_argument("--window", type=int, choices=range(1, 9), default=8)
    parser.add_argument("--codec", choices=("raw", "gzip"), default="raw")
    baseline = parser.add_mutually_exclusive_group()
    baseline.add_argument("--no-baseline", action="store_true", help="Measure without saving or comparing a baseline")
    baseline.add_argument("--baseline", type=Path, help="Compare to a previous load.json under identical conditions")
    try:
        return execute(parser.parse_args())
    except (ValueError, OSError, KeyError, TypeError, ImportError, SkipTest, subprocess.SubprocessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
