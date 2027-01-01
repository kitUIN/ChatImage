"""Release checks with synthetic archives and isolated directories."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import verify_v2_jars as verify


def archive(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as jar:
        for path, body in entries.items():
            jar.writestr(path, body)
    return data.getvalue()


class ReleaseJars(unittest.TestCase):
    reference = {verify.CORE + "protocol/V2.class": b"current", "chatimage/okhttp3/Client.class": b"shaded"}

    def check(self, entries, loader="fabric", version=(1, 21)):
        with zipfile.ZipFile(io.BytesIO(archive(entries))) as jar:
            return verify.verify_packaging(jar, verify.contents(jar), loader, version, self.reference)

    def fabric(self, files):
        path = "META-INF/jars/" + verify.LIB
        inner = {**files, "fabric.mod.json": json.dumps({"version": verify.CODE_VERSION})}
        return {path: archive(inner), "fabric.mod.json": json.dumps({"jars": [{"file": path}]})}

    def test_fabric_does_not_trust_the_version_label(self):
        self.assertEqual(self.check(self.fabric(self.reference)), "nested")
        stale = {**self.reference, verify.CORE + "protocol/V2.class": b"earlier build"}
        with self.assertRaisesRegex(ValueError, "differ from Maven"):
            self.check(self.fabric(stale))
        with self.assertRaisesRegex(ValueError, "outer jar"):
            self.check({**self.fabric(self.reference), **self.reference})

    def test_rejects_bundled_hover_library_and_registration_classes(self):
        for name in ("META-INF/jars/ActionLib-1.3.1-fabric.jar", verify.MOD + "integration/ActionLibIntegration.class"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "ActionLib"):
                self.check({**self.fabric(self.reference), name: b"stale"})

    def test_jarjar_must_register_the_embedded_path(self):
        path = "META-INF/jarjar/" + verify.LIB
        entry = {"identifier": {"group": "io.github.kituin", "artifact": "ChatImageCode"},
                 "version": {"artifactVersion": verify.CODE_VERSION}, "path": path}
        files = {path: archive(self.reference), "META-INF/jarjar/metadata.json": json.dumps({"jars": [entry]})}
        for version in ((1, 18, 2), (1, 19)):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "unexpected nested core"):
                self.check(files, "forge", version)
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "unexpected JarJar metadata"):
                self.check({**self.reference, "META-INF/jarjar/metadata.json": files["META-INF/jarjar/metadata.json"]},
                           "forge", version)
        self.assertEqual(self.check(files, "forge", (1, 19, 2)), "nested")
        self.assertEqual(self.check(files, "forge", (1, 20)), "nested")
        files["META-INF/jarjar/metadata.json"] = '{"jars":[]}'
        with self.assertRaisesRegex(ValueError, "JarJar"):
            self.check(files, "neoforge")

    def test_expanded_core_rejects_missing_or_legacy_classes(self):
        for version in ((1, 16, 5), (1, 18, 2), (1, 19)):
            with self.subTest(version=version):
                self.assertEqual(self.check(self.reference, "forge", version), "expanded")
        with self.assertRaisesRegex(ValueError, "expected one"):
            self.check(self.reference, "forge", (1, 19, 2))
        self.assertEqual(self.check(self.reference, "neoforge", (26, 1)), "expanded")
        with self.assertRaisesRegex(ValueError, "missing"):
            self.check({}, "forge", (1, 16, 5))
        with self.assertRaisesRegex(ValueError, "unexpected core"):
            self.check({**self.reference, verify.CORE + "NetworkHelper.class": b"legacy"}, "neoforge", (26, 1))

    def test_bukkit_plugin_entrypoint_and_server_only_channels(self):
        descriptor = (f"name: ChatImage\nversion: '{verify.VERSION}'\napi-version: '1.16'\n"
                      "main: io.github.kituin.chatimage.bukkit.ChatImagePlugin\n")
        entry = verify.MOD + "bukkit/ChatImagePlugin.class"
        body = (b"\xca\xfe\xba\xbeorg/bukkit/plugin/java/JavaPlugin chatimage:v2_c2s chatimage:v2_s2c "
                + verify.CORE.encode() + b"protocol/V2 serverReceive serverDisconnect stopServer")
        files = {**self.reference, "plugin.yml": descriptor, entry: body}

        def inspect(changes):
            return verify.inspect_jar("bukkit-1.16.5", archive({**files, **changes}),
                                      f"{verify.VERSION}+1.16.5+bukkit", self.reference)

        self.assertEqual(inspect({}), "expanded")
        with self.assertRaisesRegex(ValueError, "api-version"):
            inspect({"plugin.yml": descriptor.replace("1.16", "1.20")})
        with self.assertRaisesRegex(ValueError, "v2_s2c"):
            inspect({entry: body.replace(b"v2_s2c", b"v2_c2s")})
        with self.assertRaisesRegex(ValueError, "unexpected mod classes"):
            inspect({verify.MOD + "client/ChatImageClient.class": b"\xca\xfe\xba\xbe"})

    def test_rejects_failed_build_even_if_output_remains(self):
        with self.assertRaisesRegex(ValueError, "successful build"):
            verify.artifact("forge-1.20", {"ok": False, "stage": "build"})

    def test_26x_book_click_handler_required_for_both_loaders(self):
        config = {"package": "io.github.kituin.chatimage.mixin", "mixins": [],
                  "client": ["ChatComponentMixin", "ClipboardMixin", "CommandSuggestionMixin", "EditBoxAccessor",
                             "FileDragMixin", "ScreenMixin", "ClientShutdownMixin", "BookViewScreenMixin"]}
        files = {verify.MOD + "mixin/" + n + ".class": b"code" for n in config["client"] + config["mixins"]}
        with zipfile.ZipFile(io.BytesIO(archive(files))) as jar:
            for loader in ("fabric", "neoforge"):
                with self.subTest(loader=loader):
                    verify.verify_mixins(jar, config, loader, (26, 1, 2))
                    with self.assertRaisesRegex(ValueError, "hover action mixin"):
                        verify.verify_mixins(jar, dict(config, mixins=["HoverEventMixin"]), loader, (26, 1, 2))
                    missing = dict(config, client=config["client"][:-1])
                    with self.assertRaisesRegex(ValueError, "book click handler"):
                        verify.verify_mixins(jar, missing, loader, (26, 4, 1))

    def test_legacy_forge_registration_must_run_on_both_sides(self):
        config = {"package": "io.github.kituin.chatimage.mixin", "mixins": ["ChannelRegistrationMixin"],
                  "client": ["ChatComponentMixin", "ClipboardMixin", "CommandSuggestionMixin", "EditBoxAccessor",
                             "FileDragMixin", "ScreenMixin", "OutgoingChatMixin"]}
        files = {verify.MOD + "mixin/" + n + ".class": b"code" for n in config["client"] + config["mixins"]}
        with zipfile.ZipFile(io.BytesIO(archive(files))) as jar:
            client_only = dict(config, mixins=[], client=config["client"] + config["mixins"])
            for version in ((1, 16, 5), (1, 18, 2), (1, 19)):
                with self.subTest(version=version):
                    verify.verify_mixins(jar, config, "forge", version)
                    with self.assertRaisesRegex(ValueError, "common mixin"):
                        verify.verify_mixins(jar, client_only, "forge", version)
            verify.verify_mixins(jar, dict(config, mixins=[]), "forge", (1, 19, 2))
            config["client"].remove("EditBoxAccessor")
            with self.assertRaisesRegex(ValueError, "EditBoxAccessor"):
                verify.verify_mixins(jar, config, "fabric", (1, 21))

    def test_legacy_forge_channel_classes_and_directions_are_required(self):
        symbols = {
            "ChatImage": "ChatImagePacket stopServer", "ChatImage$ClientModEvents": "ChatImagePacket",
            "paste/ChatDraft": "", "paste/DraftController": "ImageAccess$Draft",
            "mixin/EditBoxAccessor": "chatimage$anchor", "command/ImageCommands": "imageCommand",
            "mixin/OutgoingChatMixin": "DraftController ChatDraft EditBoxAccessor",
            "mixin/ChatComponentMixin": "ModifyArg MinecraftMessages",
            "message/ComponentRewriter": "ComponentScanner imageHover",
            "tool/ChatImageStyle": verify.CORE + "ChatImageCode$Hover resolveHover withImage",
            "message/ComponentScanner$Cache": verify.CORE + "MessageParser",
            "settings/SliderSetting": "", "preview/ImagePreview": "", "network/PacketBytes": "", "network/PlaySession": "",
            "network/ChatImagePacket": (verify.CORE + "protocol/V2 serverReceive clientReceive PlaySession v2_c2s v2_s2c "
                                       "PacketBytes readAfterDiscriminator writeAfterDiscriminator V2ChannelRegistration C2S S2C"),
            "network/V2ChannelRegistration": "C2S S2C chatimage:v2_c2s chatimage:v2_s2c",
            "mixin/ChannelRegistrationMixin": "V2ChannelRegistration C2S S2C",
        }

        def check_classes(version=(1, 16, 5)):
            files = {verify.MOD + n + ".class": b"\xca\xfe\xba\xbe" + body.encode() for n, body in symbols.items()}
            with zipfile.ZipFile(io.BytesIO(archive(files))) as jar:
                verify.verify_mod(jar, verify.contents(jar), "forge", version)

        check_classes()
        symbols["tool/ChatImageStyle"] += " show_chatimage"
        with self.assertRaisesRegex(ValueError, "legacy hover action"):
            check_classes()
        symbols["tool/ChatImageStyle"] = symbols["tool/ChatImageStyle"].removesuffix(" show_chatimage")
        symbols["mixin/ChatComponentMixin"] = "ModifyVariable MinecraftMessages"
        with self.assertRaisesRegex(ValueError, "ModifyArg"):
            check_classes()
        symbols["mixin/ChatComponentMixin"] = "ModifyArg MinecraftMessages"
        symbols["mixin/ChannelRegistrationMixin"] = "V2ChannelRegistration C2S"
        with self.assertRaisesRegex(ValueError, "S2C"):
            check_classes()
        symbols.pop("network/V2ChannelRegistration")
        for version in ((1, 16, 5), (1, 18, 2), (1, 19)):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "missing network/V2ChannelRegistration"):
                check_classes(version)


class LocalRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.local = self.root / "tests/.local"
        self.local.mkdir(parents=True)
        self.dest = self.root / "ChatImage-jar"
        (self.dest / verify.VERSION).mkdir(parents=True)
        self.originals = {verify.VERSION + "/old.jar": b"old jar", verify.BUNDLE: b"old zip",
                          verify.BUILDS: b"old manifest"}
        for name, content in self.originals.items():
            (self.dest / name).write_bytes(content)
        (self.dest / "other-version").write_bytes(b"unrelated")
        self.targets = {target: {target + "/.placeholder"} for target in ("fabric-1.21", "forge-1.19.3", "neoforge-26.4")}
        self.verified = {}
        self.rows = {}
        for target in self.targets:
            loader, mc = target.split("-")
            name = f"ChatImage-{verify.VERSION}+{mc}+{loader}.jar"
            self.verified[target] = (name, archive({"target": target}))
            self.rows[target] = {"minecraft_version": mc, "input_sha256": target + "-sources"}
        for p in (patch.object(verify, "ROOT", self.root), patch.object(verify, "LOCAL", self.local),
                  patch.object(verify, "projects", return_value=self.targets),
                  patch.object(verify.mc_project, "fingerprint_inputs", side_effect=lambda t, markers: t + "-sources")):
            p.start()
            self.addCleanup(p.stop)

    def assert_originals(self, directory):
        for name, content in self.originals.items():
            self.assertEqual((directory / name).read_bytes(), content)
        self.assertEqual((self.dest / "other-version").read_bytes(), b"unrelated")

    def test_artifact_requires_matching_workspace_report_and_current_sources(self):
        target = "forge-1.19.3"
        workspace = self.local / target / "build"
        module = workspace / "forge" / target
        module.mkdir(parents=True)
        row = dict(self.rows[target], ok=True, stage="build", target=target, instance="build", module=str(module),
                   mod_version=verify.VERSION, code_version=verify.CODE_VERSION)
        session = workspace / "session.json"
        session.write_text(json.dumps(row))
        (module / "gradle.properties").write_text("minecraft_version=1.19.3\nminecraft_version_name=1.19.3\n")
        name, content = self.verified[target]
        path = workspace / "ChatImage-jar" / verify.VERSION / name
        path.parent.mkdir(parents=True)
        path.write_bytes(content)
        self.assertEqual(verify.artifact(target, row)[0], path)
        verify.mc_project.fingerprint_inputs.assert_called_once_with(target, self.targets[target])
        row["input_sha256"] = "old"
        with self.assertRaisesRegex(ValueError, "workspace inputs"):
            verify.artifact(target, row)
        session.write_text(json.dumps(row))
        with self.assertRaisesRegex(ValueError, "current source inputs"):
            verify.artifact(target, row)

    def test_assembly_preserves_originals_and_matches_all_hashes(self):
        with redirect_stdout(io.StringIO()):
            verify.assemble(self.verified, self.rows, "core")
        backup, = (self.local / "backups").glob("*/ChatImage-jar")
        self.assert_originals(backup)
        self.assertFalse((self.dest / verify.VERSION / "old.jar").exists())
        manifest = (self.dest / verify.BUILDS).read_bytes()
        info = json.loads(manifest)
        self.assertEqual(info["core_sha256"], "core")
        self.assertEqual(info["targets"].keys(), self.targets.keys())
        with zipfile.ZipFile(self.dest / verify.BUNDLE) as bundle:
            self.assertEqual(bundle.read("builds.json"), manifest)
            for target, (name, data) in self.verified.items():
                entry = info["targets"][target]
                self.assertEqual(entry["file"], target.split("-")[0] + "/" + name)
                self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(bundle.read(entry["file"]), data)
                self.assertEqual((self.dest / verify.VERSION / name).read_bytes(), data)

    def test_assembly_requires_all_targets_and_rechecks_inputs(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            verify.main(["--assemble", "missing.json"])
        subset = dict(self.verified)
        subset.pop("forge-1.19.3")
        with self.assertRaisesRegex(ValueError, "current targets"):
            verify.assemble(subset, self.rows, "core")
        self.rows["forge-1.19.3"]["input_sha256"] = "obsolete"
        with self.assertRaisesRegex(ValueError, "source inputs changed"):
            verify.assemble(self.verified, self.rows, "core")
        self.assert_originals(self.dest)
        self.assertFalse((self.local / "backups").exists())

    def test_cli_does_not_publish_a_failed_or_missing_target(self):
        report = self.root / "report.json"
        report.write_text(json.dumps({"forge-1.19.3": {"ok": False, "stage": "build"}}))
        core = self.root / verify.LIB
        classes = {verify.CORE + "protocol/" + name + ".class": b"code"
                   for name in ("V2", "Peer", "Frame", "Transfer", "ChunkCompression", "AttachmentStore")}
        classes["chatimage/okhttp3/Client.class"] = b"shaded"
        with zipfile.ZipFile(io.BytesIO(archive(classes))) as jar:
            with self.assertRaisesRegex(ValueError, "missing MessageParser"):
                verify.core_files(jar)
        for name in ("MessageParser", "ImageMatch", "ParseOptions"):
            classes[verify.CORE + name + ".class"] = b"code"
        with zipfile.ZipFile(io.BytesIO(archive(classes))) as jar:
            with self.assertRaisesRegex(ValueError, "missing IChatImageCodeLogger"):
                verify.core_files(jar)
        classes[verify.CORE + "IChatImageCodeLogger.class"] = b"code"
        core.write_bytes(archive(classes))
        output = io.StringIO()
        with redirect_stdout(output), patch.object(verify, "assemble") as assemble:
            self.assertEqual(verify.main(["--all", "--assemble", "--core", str(core), str(report)]), 1)
        self.assertIn("missing build report", output.getvalue())
        self.assertIn("no successful build", output.getvalue())
        assemble.assert_not_called()
        self.assert_originals(self.dest)

    def test_bundle_must_match_both_the_loose_jars_and_the_manifest(self):
        stage = self.local / "staging"
        stage.mkdir()
        manifest = verify.write_release(stage, self.verified, self.rows, "core")
        with zipfile.ZipFile(stage / verify.BUNDLE) as bundle:
            files = {n: bundle.read(n) for n in bundle.namelist()}
        first = next(iter(manifest["targets"].values()))["file"]
        for name, error in (("builds.json", "ZIP manifest"), (first, "ZIP content")):
            with self.subTest(name=name):
                (stage / verify.BUNDLE).write_bytes(archive({**files, name: b"stale"}))
                with self.assertRaisesRegex(ValueError, error):
                    verify.verify_release(stage, manifest)

    def test_mismatch_after_install_restores_every_old_output(self):
        check = verify.verify_release

        def corrupt_installed_jar(directory, manifest):
            if directory == self.dest:
                next((directory / verify.VERSION).iterdir()).write_bytes(b"damaged")
            check(directory, manifest)

        with patch.object(verify, "verify_release", side_effect=corrupt_installed_jar):
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                verify.assemble(self.verified, self.rows, "core")
        self.assert_originals(self.dest)
