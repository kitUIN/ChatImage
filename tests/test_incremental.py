"""Incremental selection from the real layout and a throwaway Git repository."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import acceptance
import incremental
import mc
import mc_env


TARGETS = ["forge-1.19", "forge-1.20", "fabric-1.20", "fabric-26.3", "fabric-26.4.1",
           "neoforge-26.3", "neoforge-26.4", "bukkit-1.16.5"]
SHARED = "origin/src/main/java/io/github/kituin/chatimage/"
LANG = "origin/src/main/resources/assets/chatimage/lang/zh_cn.json"


def impact(*paths, targets=TARGETS):
    return incremental.analyze(targets, changes=paths)["targets"]


class Incremental(unittest.TestCase):
    def test_shared_language_and_ui_exclude_network(self):
        changed = impact(LANG)
        self.assertCountEqual(changed, mc_env.mod_targets(TARGETS))
        for row in changed.values():
            self.assertEqual(row["client"], ["boot", "chat"])
            self.assertEqual(row["server"], [])
            self.assertEqual(row["reasons"], [{"rule": "translations", "count": 1, "example": LANG}])
        logo = impact("origin/src/main/resources/logo.png")["forge-1.20"]
        self.assertEqual((logo["client"], logo["server"]), (["boot"], []))

    def test_loader_rendering_touches_only_its_own_client_cases(self):
        row = impact(r"forge\origin\src\main\java\io\github\kituin\chatimage\widget\GifSlider.java")
        self.assertCountEqual(row, ["forge-1.19", "forge-1.20"])
        for value in row.values():
            self.assertEqual(value["client"], ["media", "gif"])
            self.assertFalse(value["server"])

    def test_protocol_submission_and_storage_use_separate_servers(self):
        for source in ("network/PacketBytes.java", "paste/DraftController.java", "mixin/OutgoingChatMixin.java",
                       "integration/TextureUpload.java", "cache/ClientStorage.java", "message/MinecraftMessages.java"):
            with self.subTest(source=source):
                row = impact(SHARED + source)["forge-1.20"]
                self.assertIn("attachment", row["client"])
                self.assertEqual(row["server"], ["S01", "S02", "N01", "N02", "N03", "N04", "N05", "N06", "R01"])
        self.assertIn("history", impact(SHARED + "cache/ClientStorage.java")["forge-1.20"]["client"])

    def test_source_and_generation_unknowns_use_conservative_fallback(self):
        for name in ("code_version.txt", "version.txt", ".idea/ModAliasState.xml", ".idea/ModMultiLoaders.xml",
                     "tool/ModMultiVersionTool-1.2.3.jar", "init.sh",
                     SHARED + "NewClass.java"):
            with self.subTest(name=name):
                row = impact(name)
                self.assertCountEqual(row, mc_env.mod_targets(TARGETS))
                self.assertEqual(tuple(row["forge-1.20"]["client"]), incremental.CLIENT)
                self.assertEqual(tuple(row["forge-1.20"]["server"]), incremental.SERVER)

    def test_only_target_declarations_and_not_generated_sources(self):
        for marker in mc_env.MARKERS:
            row = impact("forge/forge-1.20/" + marker)
            self.assertEqual(list(row), ["forge-1.20"])
        self.assertFalse(impact("forge/forge-1.20/src/main/java/io/github/kituin/chatimage/network/Old.java"))
        self.assertFalse(impact("forge/forge-1.20/build.gradle"))
        self.assertFalse(impact("fabric/fabric-1.19/.placeholder"))

    def test_paired_templates_preserve_class_rules_and_target_filter(self):
        path = SHARED + "integration/NativeImageBackedTexture26_4.java"
        self.assertCountEqual(impact(path), ["fabric-26.4.1", "neoforge-26.4"])
        self.assertIn("history", impact(path)["fabric-26.4.1"]["client"])
        self.assertFalse(impact(path, targets=["forge-1.20"]))
        rows = impact(SHARED + "mixin/DrawContextMixin26.java")
        self.assertCountEqual(rows, ["fabric-26.3", "fabric-26.4.1", "neoforge-26.3", "neoforge-26.4"])
        self.assertEqual(rows["fabric-26.3"]["client"], ["media", "gif"])
        self.assertCountEqual(impact("neoforge/" + SHARED + "ChatImage26.java"),
                              ["neoforge-26.3", "neoforge-26.4"])
        self.assertEqual(list(impact("fabric/" + SHARED + "mixin/DrawContextMixinLegacy.java")), ["fabric-1.20"])

    def test_explain_union_and_deduplicate_by_target(self):
        changes = [LANG, LANG, "fabric/" + SHARED + "preview/ImagePreview.java",
                   "forge/" + SHARED + "network/ChatImagePacket.java"]
        plan = incremental.analyze(TARGETS, changes=changes)
        self.assertEqual(plan, incremental.analyze(reversed(TARGETS), changes=reversed(changes)))
        self.assertEqual(sorted(set(changes)), plan["changes"])
        self.assertEqual(plan, json.loads(json.dumps(plan)))
        self.assertIn("R02", plan["unavailable"]["server"])
        self.assertIn("settings", plan["unavailable"]["client"])
        self.assertEqual(plan["targets"]["fabric-1.20"]["client"], ["boot", "chat", "media", "gif"])
        self.assertFalse(plan["targets"]["neoforge-26.4"]["server"])
        self.assertIn("R01", plan["targets"]["forge-1.20"]["server"])
        self.assertEqual(plan["targets"]["forge-1.20"]["client"].count("chat"), 1)

    def test_harness_inputs_and_unrelated_edits(self):
        self.assertFalse(impact())
        self.assertFalse(impact("README.md", "docs/ChatImage-Testing-Plan.md", ".idea/workspace.xml",
                                "bukkit/origin/build.gradle", "bukkit/bukkit-1.16.5/.placeholder",
                                "website/src/main/java/ChatImage.java", "tests/.local/reports/result.json",
                                "tests/test_runtime.py", "tests/mc.py", "tests/drivers/network/V2Trace.java",
                                "tests/drivers/forge-release/README.md", "origin/README.md"))
        rows = impact("tests/drivers/forge-release/src/main/java/chatimage/tests/ChatImageWire.java")
        self.assertEqual(list(rows), ["forge-1.20"])
        self.assertFalse(rows["forge-1.20"]["client"])
        self.assertIn("N06", rows["forge-1.20"]["server"])
        self.assertFalse(impact("docs/ChatImage-Client-Cases.csv")["forge-1.20"]["server"])
        self.assertTrue(impact("tests/catalog.json")["forge-1.20"]["server"])


class GitChanges(unittest.TestCase):
    def test_merge_base_staged_rename_deletion_and_untracked_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)

            def git(*args):
                return subprocess.check_output(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                                                "-c", "commit.gpgSign=false", "-c", "core.autocrlf=false",
                                                "-c", "core.hooksPath=disabled", *args], cwd=folder)

            def write(name, value="test\n"):
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value, encoding="utf8")
                return path

            git("init", "-q")
            old = "forge/" + SHARED + "network/Old.java"
            renamed = "forge/" + SHARED + "network/New.java"
            removed = "neoforge/" + SHARED + "preview/ImagePreview.java"
            remote = "fabric/origin/build.gradle"
            committed = SHARED + "settings/SliderSetting.java"
            new = "fabric/" + SHARED + "gui/新 界面.java"
            driver = "tests/drivers/forge-release/src/main/java/chatimage/tests/ChatImageWire.java"
            for path in (LANG, old, removed):
                write(path)
            git("add", ".")
            git("commit", "-qm", "common base")
            git("branch", "feature-fixture")
            write(remote)
            git("add", ".")
            git("commit", "-qm", "unrelated base branch changes")
            base = git("rev-parse", "HEAD").decode().strip()
            git("checkout", "-q", "feature-fixture")
            write(committed)
            git("add", ".")
            git("commit", "-qm", "feature")
            (folder / old).rename(folder / renamed)
            git("add", "-A")
            (folder / removed).unlink()
            write(LANG, "edited\n")
            write(new)
            write(driver)
            write("website/app.js")
            with patch.object(mc_env, "git", git):
                self.assertCountEqual(incremental.changed_files("HEAD"), [old, renamed, removed, LANG, new, driver])
                result = incremental.analyze(TARGETS, base)
                self.assertEqual(result["base"], base)
                self.assertCountEqual(result["changes"], [old, renamed, removed, LANG, committed, new, driver])
                self.assertNotIn(remote, result["changes"])
                self.assertIn("R01", result["targets"]["forge-1.20"]["server"])


class FastPlan(unittest.TestCase):
    """The normal CLI must retain the right layers when filters are combined."""

    def run_command(self, changes, *options, command="check", target="forge-1.20", execute=False):
        selection = ["--target", target] if target else ["--affected"]
        args = mc.parser().parse_args([command, *selection, "--mc", "1.20.1", "--mode", "fast",
                                       "--base", "fixture", *options, *([] if execute else ["--plan"])])
        node = dict(name="local", primary=True, java=[17], memory_mb=8192, disk_mb=8192,
                    graphics=2, eula=True, server_slots=1, build_slots=1, identities=[])
        captured = io.StringIO()
        with patch.object(acceptance.plan, "projects", return_value={"forge-1.20": set()}), \
                patch.object(acceptance, "latest_manifest", return_value=None), \
                patch.object(acceptance, "runner_fingerprint", return_value="a" * 64), \
                patch.object(acceptance.scheduling, "local_capacity", return_value=node), \
                patch.object(incremental, "changed_files", return_value=changes) as diff, \
                patch("platform.machine", return_value="AMD64"), \
                patch("subprocess.Popen", side_effect=AssertionError("unexpected launch")), \
                patch("pathlib.Path.write_text", side_effect=AssertionError("unexpected write")), \
                redirect_stdout(captured):
            self.assertEqual(acceptance.main(args), 0)
        if target is None or not (args.suite or args.scenario):
            diff.assert_called_once_with("fixture")
        else:
            diff.assert_not_called()
        return captured.getvalue() if execute else json.loads(captured.getvalue())

    def test_profile_and_server_filters_keep_client_checks(self):
        for path, expected in ((LANG, ["boot", "chat"]), (SHARED + "preview/Gif.java", ["media", "gif"])):
            batch = self.run_command([path], "--profile", "minimal", "--server", "forge")
            row, = batch["frozen"]["tasks"]
            self.assertEqual((row["layer"], row["cases"]), ("L2", expected))
            self.assertEqual(batch["frozen"]["impact"]["changes"], [path])

    def test_full_protocol_impact_includes_client_and_both_server_layers(self):
        batch = self.run_command([SHARED + "network/PacketBytes.java"], "--server", "forge",
                                 "--loader-version", "47.4.32", target=None)
        cases = {task["layer"]: task["cases"] for task in batch["frozen"]["tasks"]}
        self.assertIn("attachment", cases["L2"])
        self.assertEqual(cases["L3"], ["S01", "S02"])
        self.assertEqual(cases["L4"], list(incremental.SERVER[2:]))

    def test_unaffected_does_not_launch_or_build_and_explicit_selection_wins(self):
        self.assertIn("NO_CHANGES", self.run_command(["website/style.css"], "--build", execute=True))
        self.assertFalse(self.run_command([LANG], command="server-test")["frozen"]["tasks"])
        explicit = self.run_command([], "--scenario", "history", command="client-test")
        task, = explicit["frozen"]["tasks"]
        self.assertEqual(task["cases"], ["history"])
        affected = self.run_command([LANG], "--scenario", "history", target=None)
        task, = affected["frozen"]["tasks"]
        self.assertEqual(task["cases"], ["history"])
