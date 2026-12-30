"""Compare a reviewed upstream snapshot with the local, independently pinned locks.

python -B tests/mc_catalog.py upstream.json [--base tests/catalog.json] [--output new.json]

The input may update the release directory, builds and branch decisions. Its
locks are never imported. Review the diff before explicitly pinning new files.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import re

from mc_env import LOADERS

DEFAULT = Path(__file__).with_name("catalog.json")
SERVERS = (*LOADERS, "arclight", "mohist", "catserver")
PREVIEW = re.compile(r"(?:^|[^a-z])(?:alpha|beta|rc|snapshot|nightly|experimental|pre(?:-?release)?)(?![a-z])", re.I)


def normalize(mc):
    if not isinstance(mc, str) or not re.fullmatch(r"\d+\.\d+(?:\.\d+)?", mc):
        raise ValueError(f"Expected a Minecraft release ID, got {mc!r}")
    return mc[:-2] if mc.endswith(".0") and mc.count(".") == 2 else mc


def numeric(version):
    return tuple(map(int, version.split(".")))


def sha256(value):
    return isinstance(value, str) and bool(re.fullmatch("[a-f0-9]{64}", value))


def load_catalog(path=None):
    data = json.loads((Path(path) if path else DEFAULT).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Expected a catalog object")
    if "releases" not in data:
        data["releases"] = json.loads(DEFAULT.read_text(encoding="utf-8"))["releases"]
    if not isinstance(data["releases"], list):
        raise ValueError("Expected releases to be an array of Minecraft release IDs")
    return data


def sourced(record):
    try:
        date.fromisoformat(record.get("checked", ""))
    except (TypeError, ValueError):
        return False
    return all(isinstance(record.get(k), str) and record[k].strip() for k in ("source", "basis"))


def prerelease(row):
    return (row.get("stability") in ("preview", "unstable") or
            any(PREVIEW.search(str(row.get(field, ""))) for field in ("stability", "build", "loader_version")))


def index(catalog, kind):
    """The same distribution from multiple mirrors represents one build."""
    rows = catalog.get(kind, [])
    if not isinstance(rows, list):
        raise ValueError(f"Expected {kind} to be an array")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("loader") not in LOADERS or row.get("server") not in (*SERVERS, None):
            raise ValueError(f"Invalid loader or server in {kind}")
        if row.get("server") in LOADERS and row["server"] != row["loader"]:
            raise ValueError(f"Conflicting official server and loader in {kind}")
        key = (normalize(row.get("mc")), row["loader"], row.get("server") or "")
        if kind != "gaps":
            for field in ("loader_version", "build"):
                if not isinstance(row.get(field), str) or not row[field].strip():
                    raise ValueError(f"Missing {field} in {kind} for {key}")
            key += (row["loader_version"], row["build"])
            for field in ("clients", "incompatible_clients"):
                values = row.get(field, [])
                if not isinstance(values, list) or not all(isinstance(v, str) and v for v in values):
                    raise ValueError(f"Invalid {field} in {kind} for {key}")
            if set(row.get("clients", [])) & set(row.get("incompatible_clients", [])):
                raise ValueError(f"Conflicting compatibility for {key}")
            if not isinstance(row.get("apis", {}), dict):
                raise ValueError(f"Invalid API directory for {key}")
            if not isinstance(row.get("versions", {}), dict):
                raise ValueError(f"Invalid version directory for {key}")
        elif row.get("status") not in ("NO_STABLE", "N/A", "BLOCKED"):
            raise ValueError(f"Invalid branch decision for {key}")
        if key in result:
            existing = result[key]
            if {**existing, "source": None} != {**row, "source": None}:
                raise ValueError(f"Conflicting {kind} records for {key}")
            continue
        result[key] = row
    return result


def differences(before, after, *, locked=False):
    changes = []
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key), after.get(key)
        if old and new:
            if locked:
                # Only overlapping requirements are checked against local pins.
                if (old.get("sha256") == new.get("sha256") and old.get("apis", {}) == new.get("apis", {})
                        and ("dependencies" not in new or old.get("dependencies") == new["dependencies"])):
                    continue
            elif old == new:
                continue
        changes.append({"key": list(key), "change": "ADDED" if not old else "REMOVED" if not new else "CHANGED",
                        "before": old, "after": new})
    return changes


def refresh(base, snapshot):
    """Return a fresh catalog with the previous lock set, never upgrade it implicitly."""
    updated = {**snapshot, "locks": base.get("locks", [])}
    old, new = index(base, "builds"), index(updated, "builds")
    locks = index(updated, "locks")
    index(updated, "gaps")
    if not updated.get("releases"):
        raise ValueError("Missing Minecraft release directory")
    for mc in updated["releases"]:
        normalize(mc)
    return updated, {"upstream": differences(old, new), "locks": differences(locks, new, locked=True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--base", type=Path, default=DEFAULT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    updated, changes = refresh(load_catalog(args.base), load_catalog(args.snapshot))
    print(json.dumps(changes, indent=2))
    if args.output:
        # Create a new file so even a mis-typed path cannot clobber an approved lock.
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(updated, stream, indent=2, ensure_ascii=False)
            stream.write("\n")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc))
