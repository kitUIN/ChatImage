"""Exercise the real generator on both sides of the 26.x template boundaries."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import mc_env
import mc_project


class GeneratedTemplates(unittest.TestCase):
    def test_client_variants(self):
        projects = mc_env.projects()
        targets = ["fabric-1.21.9", "neoforge-1.21.6"]
        targets.extend(t for t in projects if t.startswith(("fabric-26.", "neoforge-26.")))
        java = mc_env.generator_java(None, mc_env.installed_jdks())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for loader in ("fabric", "neoforge"):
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
                    self.assertEqual([p.name for p in resources.glob("*.mixins.json")], [mixin])
                    config = json.loads((resources / mixin).read_text(encoding="utf-8"))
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
                        lines = file.read_text(encoding="utf-8").splitlines()
                        code = "\n".join(line for line in lines if not line.lstrip().startswith("//"))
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
