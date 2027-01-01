"""Preflight every release artifact before writing to GitHub, Modrinth or CurseForge."""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import zipfile

from ci_release import bukkit_row, output, read_version
from mc_env import version_key
from verify_v2_jars import CORE, contents, verify_mod, verify_resources

MODRINTH = "https://api.modrinth.com/v2"
MOD_ID = "zhVN1dvW"
CURSEFORGE = "https://minecraft.curseforge.com/api"
CURSE_ID = 818089


def request(url, headers=None, *, data=None, method=None, binary=False):
    req = Request(url, data=data, method=method)
    req.add_header("User-Agent", "kitUIN/ChatImage release CI (github.com/kitUIN/ChatImage)")
    for key, value in (headers or {}).items():
        # GitHub redirects asset downloads to a separate storage host.
        req.add_unredirected_header(key, value)
    with urlopen(req, timeout=90) as response:
        return response.read() if binary else json.load(response)


def github(path, *, data=None, method=None, binary=False, label=None):
    host = "uploads" if isinstance(data, Path) else "api"
    url = f"https://{host}.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}"
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    if binary:
        headers["Accept"] = "application/octet-stream"
    elif isinstance(data, Path):
        headers["Content-Type"] = "application/java-archive"
        params = {"name": data.name}
        if label:
            params["label"] = label
        url += "?" + urlencode(params)
        data = data.read_bytes()
    elif data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    return request(url, headers, data=data, method=method, binary=binary)


def release_metadata(tag, sha, dry_run, version=None):
    version = version or read_version()
    if not tag and dry_run:
        return {"tag_name": "(branch preview)", "prerelease": False, "body": "", "assets": []}
    if tag not in (version, f"v{version}"):
        raise ValueError(f"Select a published Release with tag {version} or v{version}")
    release = github(f"releases/tags/{tag}")
    if release["draft"] or release["tag_name"] != tag or github(f"commits/refs/tags/{tag}")["sha"] != sha:
        raise ValueError("Expected a published Release pointing to the checked-out commit")
    if os.environ.get("GITHUB_EVENT_NAME") == "release":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
        if release["id"] != event["release"]["id"]:
            raise ValueError("The triggering Release was replaced")
    if release.get("immutable") and not dry_run:
        raise ValueError("This Release is immutable. GitHub cannot accept new attachments.")
    return release


def validate_jar(path, row=None):
    with zipfile.ZipFile(path) as jar:
        if jar.testzip():
            raise ValueError(f"Invalid ChatImage JAR: {path.name}")
        if row and row.get("loader") == "bukkit":
            loader, version = version_key(row["target"])
            names = contents(jar)
            if "plugin.yml" not in names or CORE + "protocol/V2.class" not in names:
                raise ValueError(f"Invalid Bukkit plugin: {path.name}")
            verify_resources(jar, loader, version, row["version"])
            verify_mod(jar, names, loader, version)
        elif "io/github/kituin/chatimage/ChatImage.class" not in jar.namelist():
            raise ValueError(f"Invalid ChatImage JAR: {path.name}")


def validate_files(rows, directory, *, extra_assets=()):
    expected = {row["file"] for row in rows}
    found = {path.name for path in directory.iterdir()}
    # A tag-based resume downloads all JARs, including later additions. Only
    # the backfill workflow publishes these, using their own source matrix.
    for asset in extra_assets:
        name = asset["name"]
        if name in found - expected and source_commit(asset):
            check_digest(directory / name, asset)
            found.remove(name)
    if not rows or len(rows) != len(expected) or expected != found:
        raise ValueError(f"Invalid batch: missing {sorted(expected-found)}, unexpected {sorted(found-expected)}")
    for row in rows:
        validate_jar(directory / row["file"], row)


def source_commit(asset):
    match = re.search(r"\(source ([0-9a-f]{40})\)(?: \(CurseForge #\d+\))?$", asset.get("label") or "")
    return match[1] if match else None


def check_digest(path, asset):
    digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    if asset.get("digest") != digest:
        raise ValueError(f"Missing GitHub asset or SHA-256 mismatch: {path.name}")


def resume_rows(rows, release):
    # A plugin attached after publication (2.0.1) is absent from the original tag's mod-only matrix.
    if (not any(row.get("loader") == "bukkit" for row in rows)
            and any(asset["name"].endswith("+bukkit.jar") for asset in release["assets"])):
        return [*rows, bukkit_row(rows[0]["mod"])]
    return rows


def plan_uploads(rows, release, modrinth, curse, only=None):
    # The upload token is not a CurseForge Core API key. Consult the public file
    # index and keep the upload ID on the GitHub asset while approval is pending.
    if only != "modrinth" and (curse["id"] != CURSE_ID or not curse["files"]):
        raise ValueError("Missing CurseForge project file index")
    # CurseForge preserves '+' in the display name but stores '-' in the filename.
    cf_names = set()
    if only != "modrinth":
        for entry in curse["files"]:
            cf_names.update((entry["name"], entry.get("display")))
    mr_versions = {v["version_number"] for v in modrinth}
    mr_files = {file["filename"] for v in modrinth for file in v["files"]}
    assets = {asset["name"]: asset for asset in release["assets"]}
    plan = []
    for row in rows:
        name = row["file"]
        asset = assets.get(name)
        if asset and asset["state"] != "uploaded":
            raise ValueError(f"Incomplete GitHub attachment: {name}")
        receipt = asset and re.search(r"\(CurseForge #\d+\)$", asset.get("label") or "")
        plan.append(dict(row, asset=asset, github=not asset,
                         modrinth=only != "curseforge" and row["version"] not in mr_versions and name not in mr_files,
                         curseforge=only != "modrinth" and row.get("loader") != "bukkit"
                         and name not in cf_names and name.replace("+", "-") not in cf_names and not receipt))
    return plan


def metadata(row, release, game_names):
    name = row["file"]
    channel = "beta" if release["prerelease"] else "release"
    notes = release["body"] or ""
    mod = dict(project_id=MOD_ID, version_number=row["version"], name=name, changelog=notes,
               version_type=channel, loaders=row["loaders"], game_versions=row["games"],
               dependencies=[], featured=False, file_parts=["file"], primary_file="file")
    if row.get("loader") == "bukkit":
        mod["environment"] = "dedicated_server_only"
        mod["changelog"] = (
            "**Bukkit / Spigot / Paper 服务端插件**\n\n"
            "将此 JAR 放入服务端的 `plugins/` 目录并重启。插件提供 V2 图片附件服务，"
            "玩家仍需安装支持 V2 的 ChatImage 客户端模组。已安装服务端模组的混合端无需再装插件。\n\n"
            "**Server plugin for Bukkit, Spigot and Paper**\n\n"
            "Place this JAR in `plugins/` and restart the server. Players need the ChatImage client mod "
            "with V2 support for local attachments. Hybrid servers only need one server implementation.\n\n"
            "---\n\n" + notes)
        return mod, None
    curse = dict(displayName=name, changelog=notes, changelogType="markdown", releaseType=channel)
    # All three mod loaders ship both client previews and the V2 server endpoint.
    names = row["games"] + row["loaders"] + ["Client", "Server"]
    if game_names is not None:
        unknown = [name for name in names if name.lower() not in game_names]
        if unknown:
            raise ValueError(f"Unknown CurseForge games or loaders for {name}: {unknown}")
        # A single Minecraft name can have different IDs for mods, plugins and packs.
        # Let CurseForge resolve the names in the context of this mod project.
        names = [game_names[key.lower()] for key in names]
    curse["gameVersionNames"] = names
    return mod, curse


def upload(url, headers, field, metadata, path):
    # Both publishing APIs take a JSON form field followed by the binary JAR.
    boundary = secrets.token_hex(24)
    content_type = "text/plain; charset=utf-8" if field == "metadata" else "application/json"
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"\r\n'
            f'Content-Type: {content_type}\r\n\r\n{json.dumps(metadata, ensure_ascii=False)}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            'Content-Type: application/java-archive\r\n\r\n').encode()
    body += path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    try:
        return request(url, {**headers, "Content-Type": f"multipart/form-data; boundary={boundary}"}, data=body)["id"]
    except HTTPError as error:
        raw = error.read(8192).decode("utf-8", "replace")
        try:
            response = json.loads(raw)
        except ValueError:
            response = {}
        detail = ""
        if isinstance(response, dict):
            detail = next((str(response[key]) for key in ("errorMessage", "message", "description", "errors", "error")
                           if response.get(key)), "")
        if not detail and error.headers.get_content_type() == "text/plain":
            detail = raw
        for token in headers.values():
            if token:
                detail = detail.replace(token, "[redacted]")
        raise RuntimeError(f"{path.name}: HTTP {error.code} {' '.join(detail.split())[:500]}") from None


def publish(rows, release, directory, dry_run, only=None, *, source_sha=None, after_github=None):
    validate_files(rows, directory, extra_assets=release["assets"] if only else ())
    if only is not None:
        if only not in ("curseforge", "modrinth"):
            raise ValueError("Unknown release platform")
        assets = {a["name"]: a for a in release["assets"]}
        for row in rows:
            name = row["file"]
            check_digest(directory / name, assets.get(name, {}))
    mr, cf = {}, {}
    if not dry_run:
        if only != "curseforge":
            if not os.environ.get("MODRINTH_TOKEN"):
                raise ValueError("MODRINTH_TOKEN is required")
            mr = {"Authorization": os.environ["MODRINTH_TOKEN"]}
        if only != "modrinth":
            if not os.environ.get("CURSEFORGE_TOKEN"):
                raise ValueError("CURSEFORGE_TOKEN is required")
            cf = {"X-Api-Token": os.environ["CURSEFORGE_TOKEN"]}

    versions = request(f"{MODRINTH}/project/{MOD_ID}/version", mr) if only != "curseforge" else []
    index = request(f"https://api.cfwidget.com/{CURSE_ID}") if only != "modrinth" else None
    plan = plan_uploads(rows, release, versions, index, only)
    supported = None
    if only != "curseforge":
        supported = {v["version"] for v in request(f"{MODRINTH}/tag/game_version") if v["version_type"] == "release"}
    game_names = None
    if not dry_run and any(row["curseforge"] for row in plan):
        game_names = {v["name"].lower(): v["name"] for v in request(f"{CURSEFORGE}/game/versions", cf)}

    channel = "beta" if release["prerelease"] else "release"
    summary = [f"## {'Dry run' if dry_run else 'Publish'} · {release['tag_name']} · {channel}",
               f"{len(rows)} JARs. Changelog: {len(release['body'] or '')} characters.", "",
               "| JAR | Loaders | Minecraft | GitHub | Modrinth | CurseForge |", "|---|---|---|---|---|---|"]
    for row in plan:
        missing = set(row["games"]) - supported if supported is not None else set()
        if missing:
            raise ValueError(f"Unknown Modrinth release versions: {sorted(missing)}")
        row["mr_data"], row["cf_data"] = metadata(row, release, game_names if row["curseforge"] else None)
        actions = ["upload" if row[key] else "skip" for key in ("github", "modrinth", "curseforge")]
        summary.append("| " + " | ".join([row["file"], ", ".join(row["loaders"]), ", ".join(row["games"]), *actions]) + " |")
    print("\n".join(summary))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text("\n".join(summary) + "\n", encoding="utf-8")
    if dry_run:
        return

    # Gradle timestamps may change on rebuild. Resume from the bytes already
    # attached to this Release whenever another platform is missing that file.
    for row in plan:
        if source_sha and row["asset"]:
            check_digest(directory / row["file"], row["asset"])
        elif only is None and row["asset"] and (row["modrinth"] or row["curseforge"]):
            path = directory / row["file"]
            path.write_bytes(github(f"releases/assets/{row['asset']['id']}", binary=True))
            validate_jar(path, row)
    for row in plan:
        if row["github"]:
            print(f"GitHub: {row['file']}", flush=True)
            label = f"{row['file']} (source {source_sha})" if source_sha else None
            row["asset"] = github(f"releases/{release['id']}/assets", data=directory / row["file"], label=label)
            if row["asset"]["name"] != row["file"] or row["asset"]["state"] != "uploaded":
                raise ValueError(f"Unexpected GitHub asset: {row['file']}")
            if source_sha:
                check_digest(directory / row["file"], row["asset"])
    if after_github:
        after_github()
    for row in plan:
        path = directory / row["file"]
        if row["modrinth"]:
            print(f"Modrinth: {path.name}", flush=True)
            upload(f"{MODRINTH}/version", mr, "data", row["mr_data"], path)
        if row["curseforge"]:
            print(f"CurseForge: {path.name}", flush=True)
            file_id = upload(f"{CURSEFORGE}/projects/{CURSE_ID}/upload-file", cf, "metadata", row["cf_data"], path)
            print(f"CurseForge file ID: {file_id}", flush=True)
            asset = row["asset"]
            label = asset.get("label") or path.name
            github(f"releases/assets/{asset['id']}", method="PATCH",
                   data={"label": f"{label} (CurseForge #{file_id})"})


if __name__ == "__main__":
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    dry_run = os.environ.get("DRY_RUN", "true") != "false"
    tag = os.environ.get("RELEASE_TAG", "")
    if sys.argv[1:] == ["check"]:
        release_metadata(tag, sha, dry_run)
        output("sha", sha)
    elif sys.argv[1:] == ["publish"]:
        release = release_metadata(tag, sha, dry_run)
        publish(json.loads(os.environ["MATRIX"])["include"], release, Path("release-jars"), dry_run)
    elif sys.argv[1:] == ["resume"]:
        rows = json.loads(os.environ["MATRIX"])["include"]
        if not tag or not rows:
            sys.exit("Select a published tag with a complete matrix")
        release = release_metadata(tag, os.environ["RELEASE_SHA"], dry_run, rows[0]["mod"])
        publish(resume_rows(rows, release), release, Path("release-jars"), dry_run, only=os.environ["PLATFORM"])
    else:
        sys.exit("Usage: ci_publish.py check|publish|resume")
