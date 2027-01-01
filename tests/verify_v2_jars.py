"""Verify V2 release jars from mc.py build reports.

python -B tests/verify_v2_jars.py --all [--assemble] tests/.local/reports/<batch>/report.json [retry-report ...]

The last report for a target wins. New builds include a frozen byte snapshot.
Legacy reports require the original build directory.
Verification is read-only. --assemble also replaces the local release after
backing up the previous version directory, manifest and ZIP under tests/.local.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile

import mc_project
from mc_env import LOCAL, ROOT, projects, version_key


def version_file(name):
    value = (ROOT / name).read_text(encoding="utf-8-sig").strip()
    if not re.fullmatch(r"\d+(?:\.\d+)+(?:[.-][\w.-]+)?", value):
        raise ValueError(f"Invalid version in {name}")
    return value


VERSION = version_file("version.txt")
CODE_VERSION = version_file("code_version.txt")
LIB = f"ChatImageCode-{CODE_VERSION}.jar"
BUILDS = f"ChatImage-{VERSION}-builds.json"
BUNDLE = f"ChatImage-{VERSION}-all-loaders.zip"
MAVEN = Path.home() / ".m2/repository/io/github/kituin/ChatImageCode" / CODE_VERSION / LIB
MOD = "io/github/kituin/chatimage/"
CORE = "io/github/kituin/ChatImageCode/"
MANIFEST = "META-INF/MANIFEST.MF"
# These artifacts also run on Forge 36, 39 and 41, which ignore Bukkit's REGISTER in isRemotePresent.
FORGE_CHANNEL_TRACKING = {(1, 16, 5), (1, 18, 2), (1, 19)}
LEGACY = re.compile(rb"file_channel|first_networking|file_back|file_info|"
                    rb"NetworkHelper|ServerBlockCache|ServerStorage|ClientTransfers|"
                    rb"BChannelPacket|File(?:Back|Info)?Channel")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contents(jar):
    files = Counter(item.filename for item in jar.infolist() if not item.is_dir())
    duplicates = [name for name, count in files.items() if count > 1]
    require(not duplicates, f"duplicate entries {duplicates[:3]}")
    return set(files)


def core_files(jar):
    # Fabric adds metadata and Shadow/NeoForge replace the manifest. Compare
    # uncompressed entries so zip timestamps and compression levels do not matter.
    names = contents(jar) - {MANIFEST}
    for name in ("V2", "Peer", "Frame", "Transfer", "ChunkCompression", "AttachmentStore"):
        require(CORE + f"protocol/{name}.class" in names, f"reference core missing {name}")
    for name in ("MessageParser", "ImageMatch", "ParseOptions", "IChatImageCodeLogger"):
        require(CORE + name + ".class" in names, f"reference core missing {name}")
    require(any(n.startswith("chatimage/okhttp3/") for n in names), "expected the shaded core jar")
    entries = {name: jar.read(name) for name in names}
    for name, body in entries.items():
        if name.startswith(CORE):
            require(not LEGACY.search(name.encode()) and not LEGACY.search(body), f"legacy protocol in reference {name}")
    return entries


def verify_core(jar, reference):
    names = contents(jar)
    missing = reference.keys() - names
    extra = {n for n in names - reference.keys() if n.startswith((CORE, "chatimage/"))}
    if missing:
        raise ValueError(f"missing {len(missing)} core files including {min(missing)}")
    require(not extra, f"unexpected core entries {sorted(extra)[:3]}")
    different = sorted(n for n, expected in reference.items() if jar.read(n) != expected)
    if different:
        examples = ", ".join(n.rsplit("/", 1)[-1] for n in different[:4])
        raise ValueError(f"{len(different)} files differ from Maven {LIB} ({examples})")


def verify_packaging(jar, names, loader, version, reference):
    expanded = (loader == "bukkit" or (loader == "forge" and version <= (1, 19))
                or (loader == "neoforge" and version[0] == 26))
    require(not any("actionlib" in name.lower() for name in names), "unexpected ActionLib classes or jar")
    nested = []
    for path in sorted(n for n in names if n.endswith(".jar")):
        with zipfile.ZipFile(io.BytesIO(jar.read(path))) as dependency:
            if "chatimagecode" in path.lower() or any(n.startswith(CORE) for n in dependency.namelist()):
                nested.append(path)
    if expanded:
        require(not nested, f"unexpected nested core {nested}")
        if loader == "forge":
            require("META-INF/jarjar/metadata.json" not in names, "unexpected JarJar metadata on legacy Forge")
        verify_core(jar, reference)
        return "expanded"

    directory = "META-INF/jars/" if loader == "fabric" else "META-INF/jarjar/"
    path = directory + LIB
    require(nested == [path], f"expected one {path}, found {nested}")
    require(not any(n.startswith((CORE, "chatimage/")) for n in names), "core also present in outer jar")
    if loader == "fabric":
        registered = [entry["file"] for entry in json.loads(jar.read("fabric.mod.json"))["jars"]]
        require(registered.count(path) == 1, f"missing or duplicate declaration for {path}")
    else:
        entries = json.loads(jar.read(directory + "metadata.json"))["jars"]
        core = [e for e in entries if e["identifier"] == {"group": "io.github.kituin", "artifact": "ChatImageCode"}]
        require(len(core) == 1 and core[0]["path"] == path and core[0]["version"]["artifactVersion"] == CODE_VERSION,
                "wrong JarJar core metadata")
    with zipfile.ZipFile(io.BytesIO(jar.read(path))) as dependency:
        if loader == "fabric":
            require(json.loads(dependency.read("fabric.mod.json"))["version"] == CODE_VERSION, "wrong nested Fabric version")
        verify_core(dependency, reference)
    return "nested"


def verify_resources(jar, loader, version, release):
    if loader == "bukkit":
        # The generated plugin.yml uses only plain and quoted top-level scalars.
        descriptor = jar.read("plugin.yml").decode("utf-8-sig")
        fields = {"name": "ChatImage", "main": "io.github.kituin.chatimage.bukkit.ChatImagePlugin",
                  "version": release.split("+", 1)[0], "api-version": ".".join(map(str, version[:2]))}
        for key, value in fields.items():
            matches = re.findall(rf"(?m)^{key}:[ \t]*(\S+)[ \t]*\r?$", descriptor)
            require(len(matches) == 1 and matches[0] in (value, f"'{value}'", f'"{value}"'),
                    f"incorrect {key} in plugin.yml")
        return
    modern = version[0] == 26
    mixin = "ChatImage.mixins.json" if loader == "fabric" or modern else "chatimage.mixins.json"
    if loader == "fabric":
        metadata = json.loads(jar.read("fabric.mod.json"))
        require(metadata["id"] == "chatimage" and metadata["version"] == release, "incorrect Fabric ID or version")
        require(mixin in metadata["mixins"], "missing Fabric mixin registration")
        require("actionlib" not in metadata["entrypoints"], "unexpected ActionLib entrypoint")
        for side, entry in (("main", "ChatImage"), ("client", "client.ChatImageClient")):
            require("io.github.kituin.chatimage." + entry in metadata["entrypoints"][side], f"missing {side} entry")
    else:
        neo = loader == "neoforge"
        toml = "neoforge.mods.toml" if neo and version >= (1, 20, 5) else "mods.toml"
        metadata = jar.read("META-INF/" + toml).decode()
        require(re.search(r'(?m)^modId\s*=\s*"chatimage"', metadata), "missing mod ID")
        mod_version = re.search(r'(?m)^version\s*=\s*"([^"]+)"', metadata)
        require(mod_version and mod_version[1] in (VERSION, release), f"wrong version in {toml}")
        if neo:
            require(f'config="{mixin}"' in metadata.replace(" ", ""), "missing NeoForge mixin registration")
        else:
            require(f"MixinConfigs: {mixin}".encode() in jar.read(MANIFEST), "missing Forge mixin registration")
            json.loads(jar.read("chatimage.refmap.json"))

    verify_mixins(jar, json.loads(jar.read(mixin)), loader, version)
    resources = ROOT / "origin/src/main/resources"
    require(jar.read("logo.png") == (resources / "logo.png").read_bytes(), "wrong logo")
    for locale in ("en_us", "zh_cn", "zh_tw", "ko_kr"):
        path = f"assets/chatimage/lang/{locale}.json"
        require(json.loads(jar.read(path)) == json.loads((resources / path).read_bytes()), f"stale {locale} translations")


def verify_mixins(jar, config, loader, version):
    modern = version[0] == 26
    required = {"ChatComponentMixin", "ClipboardMixin", "CommandSuggestionMixin", "EditBoxAccessor",
                "FileDragMixin", "ScreenMixin", "ClientShutdownMixin" if modern else "OutgoingChatMixin"}
    require(config["package"] == "io.github.kituin.chatimage.mixin", "wrong mixin package")
    require(required.issubset(config["client"]), f"missing client mixins {sorted(required - set(config['client']))}")
    common = config.get("mixins", [])
    require("HoverEventMixin" not in common + config["client"], "unexpected hover action mixin")
    if modern:
        require("BookViewScreenMixin" in config["client"], "missing 26.x book click handler")
        require("OutgoingChatMixin" not in config["client"], "wrong 26.x mixins")
    if loader == "forge" and version in FORGE_CHANNEL_TRACKING:
        require("ChannelRegistrationMixin" in common and "ChannelRegistrationMixin" not in config["client"],
                "ChannelRegistrationMixin must be a common mixin on Forge " + ".".join(map(str, version)))
    for name in config["client"] + common:
        jar.getinfo(MOD + "mixin/" + name + ".class")


def verify_mod(jar, names, loader, version):
    classes = {n[len(MOD):-6]: jar.read(n) for n in names if n.startswith(MOD) and n.endswith(".class")}
    for name, body in classes.items():
        require(body.startswith(b"\xca\xfe\xba\xbe"), f"invalid class {name}")
        require(not LEGACY.search(name.encode()) and not LEGACY.search(body), f"legacy protocol in {name}")
        require(not any(symbol in body for symbol in (b"io/github/kituin/actionlib/", b"show_chatimage", b"SHOW_IMAGE")),
                f"legacy hover action in {name}")

    def check(name, *symbols):
        require(name in classes, f"missing {name}.class")
        for symbol in symbols:
            require(symbol.encode() in classes[name], f"{name} missing {symbol}")

    if loader == "bukkit":
        check("bukkit/ChatImagePlugin", "org/bukkit/plugin/java/JavaPlugin", "chatimage:v2_c2s", "chatimage:v2_s2c",
              CORE + "protocol/V2", "serverReceive", "serverDisconnect", "stopServer")
        require(all(name.startswith("bukkit/") and b"clientReceive" not in body for name, body in classes.items()),
                "unexpected mod classes in Bukkit plugin")
        require(not any(n.startswith(("org/bukkit/", "assets/")) or n.endswith(".mixins.json") for n in names),
                "unexpected Bukkit API or client resources in plugin")
        return

    modern = version[0] == 26
    client = "client/ChatImageClient" if loader == "fabric" else ("ClientEntry" if modern else "ChatImage$ClientModEvents")
    check("ChatImage", "ChatImagePacket", "stopServer")
    check(client, "ChatImagePacket")
    check("paste/ChatDraft")
    check("paste/DraftController", "ImageAccess$Draft")
    check("mixin/EditBoxAccessor", "chatimage$anchor")
    check("mixin/ScreenMixin" if modern else "mixin/OutgoingChatMixin", "DraftController", "ChatDraft", "EditBoxAccessor")
    check("mixin/ChatComponentMixin", "ModifyArg", "MinecraftMessages")
    check("message/ComponentRewriter", "ComponentScanner", "imageHover")
    check("tool/ChatImageStyle", CORE + "ChatImageCode$Hover", "resolveHover", "withImage")
    check("message/ComponentScanner$Cache", CORE + "MessageParser")
    check("command/ImageCommands", "imageCommand")
    check("settings/SliderSetting")
    if modern:
        check("mixin/BookViewScreenMixin", "bookHitTest", "mouseClicked")
        check("tool/PreviewClicks", "handleClick", "ImagePreview")
    check("preview/ImagePreview")
    check("network/PacketBytes")
    check("network/PlaySession")
    packet = "network/ChatImagePacket"
    check(packet, CORE + "protocol/V2", "serverReceive", "clientReceive", "PlaySession")
    if loader == "fabric" and (1, 20, 5) <= version < (26,):
        check(packet + "$V2Payload")
    payload = "network/V2Payload" if modern or loader == "neoforge" else packet
    check(payload, "v2_c2s", "v2_s2c", "PacketBytes")
    if loader == "forge" or (loader == "neoforge" and version <= (1, 20, 3)):
        check(packet, "readAfterDiscriminator")
        check(payload, "writeAfterDiscriminator")
    if loader == "forge" and version in FORGE_CHANNEL_TRACKING:
        check("network/V2ChannelRegistration", "C2S", "S2C", "chatimage:v2_c2s", "chatimage:v2_s2c")
        check("mixin/ChannelRegistrationMixin", "V2ChannelRegistration", "C2S", "S2C")
        check(packet, "V2ChannelRegistration", "C2S", "S2C")


def artifact(target, row, markers=None):
    require(row.get("ok") is True and row.get("stage") == "build", "no successful build in report")
    require(row["target"] == target and row["instance"] == "build", "wrong target or instance")
    require(row["mod_version"] == VERSION and row["code_version"] == CODE_VERSION, "mod or core version drift")
    loader, _ = version_key(target)
    workspace = LOCAL / target / "build"
    module = workspace / loader / target
    require(Path(row["module"]).resolve() == module and workspace.resolve() == workspace, "unexpected build path")
    session = json.loads((workspace / "session.json").read_text(encoding="utf8"))
    require(row["input_sha256"] == session["input_sha256"], "workspace inputs changed since this report")
    for key in ("target", "instance", "module", "minecraft_version", "mod_version", "code_version"):
        require(row[key] == session[key], f"workspace {key} differs from the build report")
    fingerprint = mc_project.fingerprint_inputs(target, projects()[target] if markers is None else markers)
    require(fingerprint == row["input_sha256"], "current source inputs differ from the report and workspace")
    properties = (module / "gradle.properties").read_text(encoding="utf-8-sig")
    fields = dict(re.findall(r"(?m)^(\w+)[ \t]*=[ \t]*(\S+)", properties))
    require(fields["minecraft_version"] == row["minecraft_version"], "Minecraft version mismatch")
    mc = fields["minecraft_version_name"] if loader == "forge" else row["minecraft_version"]
    require(re.fullmatch(r"\d+(?:\.\d+)*", mc), f"invalid release version {mc}")
    release = f"{VERSION}+{mc}+{loader}"
    path = workspace / "ChatImage-jar" / VERSION / f"ChatImage-{release}.jar"
    require(path.resolve().is_relative_to(workspace) and path.is_file(), f"no release jar {path.name}")
    return path, release


def inspect_jar(target, data, release, reference):
    loader, version = version_key(target)
    with zipfile.ZipFile(io.BytesIO(data)) as jar:
        names = contents(jar)
        require(not any(n.startswith("chatimage/tests/") for n in names), "test driver in release")
        verify_resources(jar, loader, version, release)
        verify_mod(jar, names, loader, version)
        return verify_packaging(jar, names, loader, version, reference)


def write_release(stage, verified, rows, core_hash):
    """Generate all three outputs from the same byte snapshots that passed verification."""
    jars = stage / VERSION
    jars.mkdir()
    entries = {}
    with zipfile.ZipFile(stage / BUNDLE, "x") as bundle:
        for target, (name, data) in verified.items():
            loader, _ = version_key(target)
            path = f"{loader}/{name}"
            require(Path(name).name == name and not (jars / name).exists(), f"invalid or duplicate jar name {name}")
            (jars / name).write_bytes(data)
            bundle.writestr(path, data)
            entries[target] = {
                "file": path, "minecraft": rows[target]["minecraft_version"],
                "sha256": hashlib.sha256(data).hexdigest(), "input_sha256": rows[target]["input_sha256"],
            }
        manifest = {"version": VERSION, "code_version": CODE_VERSION, "protocol": 2,
                    "core_sha256": core_hash, "targets": entries}
        encoded = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
        (stage / BUILDS).write_bytes(encoded)
        bundle.writestr("builds.json", encoded)
    return manifest


def verify_release(directory, manifest):
    encoded = (directory / BUILDS).read_bytes()
    require(json.loads(encoded) == manifest, "release manifest mismatch")
    files = {row["file"]: row["sha256"] for row in manifest["targets"].values()}
    jars = directory / VERSION
    require({p.name for p in jars.iterdir()} == {Path(name).name for name in files}, "release jar list mismatch")
    with zipfile.ZipFile(directory / BUNDLE) as bundle:
        require(contents(bundle) == files.keys() | {"builds.json"}, "release ZIP list mismatch")
        require(bundle.read("builds.json") == encoded, "release ZIP manifest mismatch")
        for name, expected in files.items():
            data = (jars / Path(name).name).read_bytes()
            require(hashlib.sha256(data).hexdigest() == expected, f"release jar hash mismatch for {name}")
            require(bundle.read(name) == data, f"release ZIP content mismatch for {name}")


def install_release(stage, manifest):
    destination = ROOT / "ChatImage-jar"
    backup = LOCAL / "backups" / mc_project.unique_id() / "ChatImage-jar"
    names = (VERSION, BUILDS, BUNDLE)
    for path in (destination, backup, *(destination / name for name in names)):
        require(path.resolve() == path, f"unexpected link in release path {path}")
    destination.mkdir(exist_ok=True)
    backup.mkdir(parents=True)
    saved, installed = [], []
    try:
        for name in names:
            if (destination / name).exists():
                (destination / name).rename(backup / name)
                saved.append(name)
        for name in names:
            (stage / name).rename(destination / name)
            installed.append(name)
        verify_release(destination, manifest)
    except BaseException:
        # Move only our new outputs back to staging. Original files stay recoverable on rollback failure.
        for name in reversed(installed):
            (destination / name).rename(stage / name)
        for name in reversed(saved):
            (backup / name).rename(destination / name)
        raise
    print(f"Installed {len(manifest['targets'])} jars in {destination}")
    if saved:
        print(f"Previous release saved in {backup}")


def assemble(verified, rows, core_hash):
    require(LOCAL.resolve() == LOCAL, "unexpected link in staging path")
    with tempfile.TemporaryDirectory(dir=LOCAL, prefix="release-") as tmp:
        stage = Path(tmp)
        manifest = write_release(stage, verified, rows, core_hash)
        verify_release(stage, manifest)
        # A target may have been added or its sources changed while checking the other loaders.
        targets = projects()
        require(verified.keys() == targets.keys(), "release no longer matches current targets")
        for target, markers in targets.items():
            require(mc_project.fingerprint_inputs(target, markers) == rows[target]["input_sha256"],
                    f"{target} source inputs changed during verification")
        install_release(stage, manifest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reports", type=Path, nargs="+", help="mc.py build report.json, oldest first")
    parser.add_argument("--core", type=Path, default=MAVEN, help="reference Maven jar for a custom repository")
    parser.add_argument("--all", action="store_true", help="require every repository target")
    parser.add_argument("--assemble", action="store_true", help="install a verified local release (requires --all)")
    args = parser.parse_args(argv)
    if args.assemble and not args.all:
        parser.error("--assemble requires --all")
    rows, folders = {}, {}
    try:
        for path in args.reports:
            data = json.loads(path.read_text(encoding="utf8"))
            require(isinstance(data, dict) and data and all(isinstance(row, dict) for row in data.values()),
                    f"empty or invalid report {path}")
            rows.update(data)
            folders.update(dict.fromkeys(data, path.resolve().parent))
        targets = projects()
        require(not rows.keys() - targets.keys(), f"invalid build targets {sorted(rows.keys() - targets.keys())}")
        core = args.core.read_bytes()
        with zipfile.ZipFile(io.BytesIO(core)) as jar:
            reference = core_files(jar)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    core_hash = hashlib.sha256(core).hexdigest()
    print(f"Reference {LIB} SHA-256 {core_hash}")
    selected = targets if args.all else rows
    passed = 0
    verified = {}
    for target in sorted(selected, key=version_key):
        try:
            require(target in rows, "missing build report")
            row = rows[target]
            if "artifact" in row:
                from artifacts import snapshot
                require(row.get("ok") is True and row.get("stage") == "build", "no successful build in report")
                path, data = snapshot(folders[target], target, row["artifact"], targets[target], core_hash)
                require(row["input_sha256"] == row["artifact"]["input_sha256"], "report fingerprint mismatch")
                release = row["artifact"]["release"]
            else:
                path, release = artifact(target, row, targets[target])
                data = path.read_bytes()
            mode = inspect_jar(target, data, release, reference)
            if args.assemble:
                verified[target] = (path.name, data)
            print(f"PASS {target} {mode} {path.name}")
            passed += 1
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
            print(f"FAIL {target} {exc}")
    print(f"{passed}/{len(selected)} verified")
    if passed != len(selected):
        return 1
    if args.assemble:
        try:
            assemble(verified, rows, core_hash)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
            print(f"FAIL assembly {exc}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
