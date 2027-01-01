"""Exercise the real generator on both sides of loader and game version boundaries."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env
import mc_project
import plan


def active_java(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if not line.lstrip().startswith("//"))


class GeneratedTemplates(unittest.TestCase):
    def test_client_variants(self):
        projects = mc_env.projects()
        targets = ["fabric-1.20", "fabric-1.20.2", "fabric-1.20.3",
                   "fabric-1.21.6", "fabric-1.21.9", "fabric-1.21.11",
                   "neoforge-1.21.5", "neoforge-1.21.6",
                   "neoforge-1.21.7", "neoforge-1.21.9", "neoforge-1.21.11",
                   "forge-1.16.5", "forge-1.18.2", "forge-1.19", "forge-1.20"]
        targets.extend(t for t in projects if t.startswith(("fabric-26.", "neoforge-26.")))
        java = mc_env.generator_java(None, mc_env.installed_jdks())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for loader in ("fabric", "forge", "neoforge"):
                names = [t for t in targets if t.startswith(loader + "-")]
                markers = set().union(*(projects[t] for t in names))
                mc_project.fingerprint_inputs(names[0], markers, root)
            tool, = (root / "tool").glob("ModMultiVersionTool*.jar")
            subprocess.run([java, "-jar", tool], cwd=root, stdout=subprocess.DEVNULL, check=True, timeout=120)
            for target in targets:
                with self.subTest(target=target):
                    loader, version = mc_env.version_key(target)
                    module = root / loader / target
                    src = module / "src/main/java/io/github/kituin/chatimage"
                    resources = module / "src/main/resources"
                    modern = version >= (26, 1)
                    mixin = "ChatImage.mixins.json" if modern or loader == "fabric" else "chatimage.mixins.json"
                    config = json.loads((resources / mixin).read_text(encoding="utf-8"))
                    self.assertIn("UploadOverlayMixin", config["client"])
                    overlay = active_java(src / "mixin/UploadOverlayMixin.java")
                    hud = ("Hud" if version >= (26, 2) else "hud.InGameHud" if loader == "fabric" and not modern
                           else "IngameGui" if target == "forge-1.16.5" else "Gui")
                    self.assertIn(f"@Mixin(net.minecraft.client.gui.{hud}.class)", overlay)
                    self.assertIn("overlayRemaining" if loader == "fabric" and not modern else
                                  "overlayMessageTime", overlay)
                    if loader == "forge":
                        entry = active_java(src / "ChatImage.java")
                        # Forge 38 scans subscriber method signatures before client setup.
                        self.assertEqual("ClientChatEvent" in entry, target == "forge-1.18.2")
                        self.assertEqual("onClientCommand(RegisterClientCommandsEvent" in entry,
                                         version >= (1, 19))
                        if target == "forge-1.18.2":
                            self.assertIn('startsWith("38.")', entry)
                            self.assertIn("ClientCommands.install()", entry)
                        if target == "forge-1.20":
                            props = dict(line.split("=", 1) for line in
                                         (module / "gradle.properties").read_text(encoding="utf-8").splitlines()
                                         if "=" in line and not line.startswith("#"))
                            for mc, forge, supported in (("1.19.4", "45.4.0", False), ("1.20", "46.0.14", True),
                                                        ("1.20.1", "47.4.32", True), ("1.20.2", "48.1.0", False)):
                                self.assertEqual(plan.supports(props["minecraft_version_range"], mc), supported)
                                self.assertEqual(plan.supports(props["loader_version_range"], forge), supported)
                        continue
                    if loader == "neoforge" and not modern:
                        screen = active_java(src / "gui/ConfigRawScreen.java")
                        self.assertEqual("renderBackground(" in screen, version < (1, 21, 6))
                        if version >= (1, 21, 6):
                            self.check_neo_121(module, src, config, version[2])
                    if loader == "fabric":
                        depends = json.loads((resources / "fabric.mod.json").read_text(encoding="utf-8"))["depends"]
                        build = (module / "fabric.gradle").read_text(encoding="utf-8")
                        for api, required in (("v0", not modern), ("v1", version >= (1, 21, 9))):
                            name = "fabric-resource-loader-" + api
                            self.assertEqual(name in depends, required)
                            self.assertEqual(any(line.strip().startswith("includeMod ") and name in line
                                                 for line in build.splitlines()), required)
                        if target == "fabric-1.20":
                            self.assertEqual(depends["minecraft"], ["1.20", "1.20.1"])
                        if target == "fabric-1.20.2":
                            self.assertEqual(depends["minecraft"], "1.20.2")
                            props = (module / "gradle.properties").read_text(encoding="utf-8")
                            self.assertRegex(props, r"(?m)^fabric_version=[^\s]+\+1\.20\.2$")
                        if target in ("fabric-1.21.9", "fabric-1.21.11"):
                            self.check_fabric_chat(module, src, config, depends)
                    self.assertEqual([p.name for p in resources.glob("*.mixins.json")], [mixin])
                    for name in config["client"]:
                        self.assertTrue((src / "mixin" / (name + ".java")).is_file(), name)
                    self.assertEqual((src / "mixin/OutgoingChatMixin.java").exists(), not modern)
                    self.assertEqual((src / "gui/SettingsScreen.java").exists(), modern)
                    for name in ("ChatImage", "network/ChatImagePacket", "gui/ConfigScreen", "tool/SimpleUtil"):
                        self.assertTrue((src / (name + ".java")).is_file(), name)
                    if not modern:
                        continue
                    if loader == "neoforge":
                        metadata = resources / "META-INF/neoforge.mods.toml"
                        self.assertIn(f'config="{mixin}"', metadata.read_text(encoding="utf-8"))
                        self.assertFalse((resources / "pack.mcmeta").exists())
                    sources = {}
                    for file in src.rglob("*.java"):
                        code = active_java(file)
                        self.assertNotRegex(code, r"#[\w$]+#", file.name)
                        if loader == "neoforge":
                            self.assertNotIn("net.fabricmc.", code, file.name)
                        sources[file.stem] = code
                    self.assertIn("Identifier.fromNamespaceAndPath", sources["V2Payload"])
                    self.assertEqual("client.gui.screen()" in sources["SimpleUtil"], version >= (26, 2))
                    drag = sources["FileDragMixin"]
                    self.assertEqual("List<String> paths" in drag, version >= (26, 3))
                    self.assertEqual("long window" in drag, version < (26, 4))
                    pipeline = ("net.minecraft.client.gui.GuiPipeline" if version >= (26, 4) else
                                "com.mojang.renderpearl.api.pipeline.RenderPipeline" if version >= (26, 3) else
                                "com.mojang.blaze3d.pipeline.RenderPipeline")
                    self.assertIn(pipeline, sources["DrawContextMixin"])
                    self.assertEqual("int mouseX" in sources["SettingsScreen"], version < (26, 4))
                    self.assertEqual("ExternalTextureProvider" in sources["NativeImageBackedTexture"],
                                     version >= (26, 4))

    def check_fabric_chat(self, module, src, config, depends):
        latest = module.name == "fabric-1.21.11"
        expected = ["1.21.11"] if latest else ["1.21.9", "1.21.10"]
        marker = (module / "support_version.txt").read_text(encoding="utf-8")
        self.assertEqual(plan.expand(marker, ["1.21.9", "1.21.10", "1.21.11"]), expected)
        self.assertEqual(depends["minecraft"], expected[0] if latest else expected)
        props = (module / "gradle.properties").read_text(encoding="utf-8")
        self.assertRegex(props, r"(?m)^targetJavaVersion=21$")
        self.assertIn(f"\nminecraft_version={expected[0]}\n", props)
        layout = active_java(src / "mixin/ChatComponentMixin.java")
        self.assertEqual("ChatHudLine.class" in layout, latest)
        self.assertEqual("breakLines(" in layout, latest)
        self.assertEqual("addVisibleMessage(" in layout, not latest)
        clicks = active_java(src / "mixin/ScreenMixin.java")
        self.assertEqual("handleClickEvent(" in clicks, latest)
        self.assertEqual("handleTextClick" in clicks, not latest)
        self.assertEqual("BookScreenMixin" in config["client"], latest)
        for file in src.rglob("*.java"):
            self.assertNotRegex(active_java(file), r"#[\w$]+#", file.name)

    def check_neo_121(self, module, src, config, patch):
        props = dict(line.split("=", 1) for line in
                     (module / "gradle.properties").read_text(encoding="utf-8").splitlines()
                     if "=" in line and not line.startswith("#"))
        releases = [f"1.21.{i}" for i in range(5, 13)]
        supported = {6: [6], 7: [7, 8], 9: [9, 10], 11: [11]}[patch]
        expected = [f"1.21.{i}" for i in supported]
        marker = (module / "support_version.txt").read_text(encoding="utf-8")
        self.assertEqual(plan.expand(marker, releases), expected)
        self.assertEqual([v for v in releases if plan.supports(props["minecraft_version_range"], v)], expected)
        self.assertEqual(props["minecraft_version"], expected[0])
        self.assertTrue(plan.supports(props["neo_version_range"], props["neo_version"]))
        self.assertEqual(props["targetJavaVersion"], "21")
        packet = active_java(src / "network/ChatImagePacket.java")
        self.assertEqual("PacketDistributor.sendToServer(" in packet, patch == 6)
        self.assertEqual("handler.send(packet)" in packet, patch >= 7)
        outgoing = active_java(src / "mixin/OutgoingChatMixin.java")
        self.assertEqual("net.minecraft.client.input.KeyEvent" in outgoing, patch >= 9)
        layout = active_java(src / "mixin/ChatComponentMixin.java")
        self.assertEqual("GuiMessage.class" in layout, patch == 11)
        self.assertEqual("addMessageToDisplayQueue" in layout, patch < 11)
        self.assertEqual("BookViewScreenMixin" in config["client"], patch == 11)
        clicks = active_java(src / "mixin/ScreenMixin.java")
        self.assertEqual("ChatScreen.class" in clicks, patch == 11)
        for file in src.rglob("*.java"):
            self.assertNotRegex(active_java(file), r"#[\w$]+#", file.name)
