"""Append new mod targets to the existing release for the current version."""
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
import zipfile

import ci_publish as api
from ci_release import output, read_version
from mc_env import LOADERS, git, mod_targets, projects, version_key
from verify_v2_jars import contents, verify_mod, verify_resources


def new_targets(base):
    # Compare tracked target directories, not version ranges. Changing the
    # support list on an existing target never authorizes a replacement JAR.
    paths = git("ls-tree", "-d", "--name-only", base, "--", *(f"{s}/" for s in LOADERS))
    original = {path.split("/")[1] for path in paths.decode().splitlines()}
    return set(mod_targets(projects())) - original


def discover(dry_run):
    version = read_version()
    head = git("rev-parse", "HEAD").decode().strip()
    # A manual retry cannot bypass the same regression gate as workflow_run.
    if not dry_run and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        runs = api.github("actions/workflows/test_runtime.yml/runs?"
                          f"event=push&branch=master&head_sha={head}&status=success")
        if not any(run["head_sha"] == head for run in runs["workflow_runs"]):
            raise ValueError("The master push must pass Runner and protocol tests first")
    for tag in (version, "v" + version):
        try:
            release = api.github(f"releases/tags/{tag}")
        except HTTPError as error:
            if error.code != 404:
                raise
            continue
        if release["draft"]:
            continue
        base = git("rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}").decode().strip()
        if not new_targets(base):
            print(f"No new targets since {tag}.")
            return None
        git("merge-base", "--is-ancestor", base, head)
        if git("show", f"{base}:version.txt").decode("utf-8-sig").strip() != version:
            raise ValueError("Release tag and source version differ")
        if release.get("immutable") and not dry_run:
            raise ValueError("Cannot add files to an immutable release")
        return dict(tag=tag, base=base, source=head, release_id=release["id"])
    print(f"No published release for {version}.")
    return None


def pinned_release(pin, dry_run):
    if git("rev-parse", "HEAD").decode().strip() != pin["source"]:
        raise ValueError("Backfill source changed")
    release = api.release_metadata(pin["tag"], pin["base"], dry_run)
    if release["id"] != pin["release_id"]:
        raise ValueError("Release was replaced")
    return release


def plan(rows, pin, release):
    targets = new_targets(pin["base"])
    added = [row for row in rows if row["target"] in targets]
    if not added or {row["target"] for row in added} != targets:
        raise ValueError("Generated matrix does not cover new targets")
    # Public indexes suffice for planning. The actual upload rechecks all
    # platforms with the existing publisher immediately before writing.
    versions = api.request(f"{api.MODRINTH}/project/{api.MOD_ID}/version")
    index = api.request(f"https://api.cfwidget.com/{api.CURSE_ID}")
    pending, builds = [], []
    for row, task in zip(added, api.plan_uploads(added, release, versions, index)):
        asset = task["asset"]
        if not asset:
            builds.append(row)
        elif not (task["modrinth"] or task["curseforge"] or needs_note(asset, release)):
            continue
        pending.append(row)
    return pending, builds


def needs_note(asset, release):
    return api.source_commit(asset) and asset["digest"] not in (release.get("body") or "")


def record_additions(rows, pin, directory):
    # Read the body again to preserve edits made while the JARs were uploading.
    release = pinned_release(pin, False)
    assets = {a["name"]: a for a in release["assets"]}
    lines = []
    for row in rows:
        asset = assets[row["file"]]
        api.check_digest(directory / row["file"], asset)
        if needs_note(asset, release):
            sha = api.source_commit(asset)
            url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/commit/{sha}"
            lines.append(f"- {asset['created_at'][:10]} · `{row['file']}` · [{sha[:8]}]({url})"
                         f" · `{asset['digest']}`")
    if lines:
        body = release.get("body") or ""
        heading = "### 新增构建 / Additional builds"
        if heading not in body:
            body += "\n\n" + heading
        api.github(f"releases/{release['id']}", method="PATCH", data={"body": body + "\n" + "\n".join(lines)})


def publish(rows, pin, directory, dry_run):
    release = pinned_release(pin, dry_run)
    if not dry_run and api.github("commits/refs/heads/master")["sha"] != pin["source"]:
        raise ValueError("master advanced while building. Use the newer run.")
    targets = new_targets(pin["base"])
    assets = {a["name"]: a for a in release["assets"]}
    directory.mkdir(exist_ok=True)
    for row in rows:
        name = row["file"]
        if (row["target"] not in targets or row["mod"] != read_version()
                or row["loader"] != version_key(row["target"])[0]
                or name != f"ChatImage-{row['version']}.jar" or Path(name).name != name):
            raise ValueError(f"Unexpected backfill target: {name}")
        path = directory / name
        if name in assets:
            asset = assets[name]
            path.write_bytes(api.github(f"releases/assets/{asset['id']}", binary=True))
            api.check_digest(path, asset)
            # A later commit can have different translations. Check the original
            # bytes against GitHub rather than comparing them to today's sources.
            continue
        loader, version = version_key(row["target"])
        with zipfile.ZipFile(path) as jar:
            verify_resources(jar, loader, version, row["version"])
            verify_mod(jar, contents(jar), loader, version)
    api.publish(rows, release, directory, dry_run, source_sha=pin["source"],
                after_github=lambda: record_additions(rows, pin, directory))


def main(command):
    dry_run = os.environ.get("DRY_RUN", "true") != "false"
    if command == "discover":
        pin = discover(dry_run)
        if pin:
            output("pin", json.dumps(pin))
        return
    pin = json.loads(os.environ["PIN"])
    rows = json.loads(os.environ["MATRIX"])["include"]
    if command == "plan":
        pending, builds = plan(rows, pin, pinned_release(pin, dry_run))
        print(f"{len(pending)} pending, {len(builds)} to build.")
        for name, items in (("pending", pending), ("builds", builds)):
            if items:
                output(name, json.dumps({"include": items}, separators=(",", ":")))
    elif command == "publish":
        publish(rows, pin, Path("release-jars"), dry_run)
    else:
        raise ValueError(f"Unknown backfill command {command}")


if __name__ == "__main__":
    main(sys.argv[1])
