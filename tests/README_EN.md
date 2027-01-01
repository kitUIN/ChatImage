# Testing ChatImage locally

[中文](README.md)

We use **ChatImageTestRunner** for in-game regression tests. The 36-case baseline uses Windows x64 with Minecraft 1.20.1, Forge 47.4.32 and Java 17. For other builds, protocol tests and CI, see [Python tools](#python-tools).

## Unattended baseline

Configure the controller once with `baseline-config` as described in the sibling ChatImageTestRunner project's `UNATTENDED.md`. Include `--build` during setup to test working tree sources. From the ChatImage root, submit a v1 plan containing only `check` tasks and wait for one final JSON report.

```powershell
& ..\ChatImageTestRunner\artifacts\win-x64\Cli\Runner.Cli.exe baseline --plan ..\ChatImageTestRunner\examples\forge-smoke.json
```

The example runs Forge 1.20.1 cases `chat`, `S01`, `S02` and `N01`. Use `--preview` for a read-only expansion. For a detached run, add `--detach`, save the returned `runId` and use `wait --run <id>` to receive the report. Check `tasks[].verifiedCases` for replayed evidence. No log polling or third-party compatibility tasks are involved.

## Managed compatibility runs

See `UNATTENDED.md` in the sibling ChatImageTestRunner project and the [managed example](README.md#托管兼容矩阵). Submit a complete v2 plan with `submit`, block with `wait`, then read `result` with the same ticket and data directory. Use `diagnose` for individual failures and `verify` for raw game evidence. Worker setup requires local consent and trusted resources. Never resume a paused compatibility campaign for a Runner acceptance test.

## Test your changes

These examples assume that `ChatImage` and `ChatImageTestRunner` are sibling directories. If you only have the runner source, use .NET 10 SDK and PowerShell 7 to run `.\tools\Publish.ps1` from its root to produce the app and CLI. Adjust the executable paths if you installed them elsewhere. Run the commands below from the **ChatImage repository root**.

1. On the controller, prepare the ChatImageCode version pinned in [code_version.txt](../code_version.txt) in local Maven, the Forge distribution, Gradle cache and Zulu JDK. See `src/Runner.Minecraft/README.md` in the runner project for the expected paths. Client tests require an interactive desktop.
2. Open `..\ChatImageTestRunner\artifacts\win-x64\App\Runner.App.exe`, choose the controller role and select the ChatImage repository root.
3. In the test plan, enable building from source, select cases, preview the plan and run the batch. The home screen's start button only runs `boot` against an existing JAR. It skips local source changes.

To test chat, static previews and GIF playback from PowerShell, close the desktop app first if both programs share a data directory.

```powershell
$runner = '..\ChatImageTestRunner\artifacts\win-x64\Cli\Runner.Cli.exe'
& $runner plan --mode full --cases chat,media,gif
& $runner check --project . --build --mode full --cases chat,media,gif
```

`plan` previews cases and prerequisites without launching Minecraft. Use `check --build` for the current source. Omitting `--build` requires an existing `ChatImage-jar/ChatImage-<version>-builds.json`, its matching JAR and the [test drivers](drivers/).

## Select cases and review results

| Mode | Default coverage |
| --- | --- |
| `fast` | Runs `boot` by default. Use `& $runner plan --mode fast --project . --affected --base HEAD` to select cases from local changes. |
| `full` | All 36 executable cases, covering 21 single-player, 2 dedicated server and 13 multiplayer checks. Use `--cases` to narrow the selection. The runner adds prerequisites. |
| `release` | The [release checklist](../docs/ChatImage-Testing-Plan.md) has 38 cases. 36 cases have drivers. Legacy chat preview (`preview`) and hybrid plugin forwarding (`R08`) do not apply to this target. Single-player cases run in separate sessions. Always check the actual game evidence. |

For dedicated server and multiplayer tests, open local test permissions on the home screen of **each execution machine**. Review the [Minecraft EULA](https://www.minecraft.net/en-us/eula) and decide whether to accept it. Multiplayer needs two graphical clients and a loopback server on one machine with a memory budget of at least 5,632 MiB. The `eula` command below only shows the current decision. Once authorized, use `check` to run all 36 cases.

```powershell
& $runner eula
& $runner check --project . --build --mode full --allow-server --allow-network --memory 8192
```

Open the reports view or `%LOCALAPPDATA%\ChatImageTestRunner\reports\`. Run `& $runner verify --batch <batch-id>` to recheck evidence. In your PR, distinguish successful builds, versions and cases actually run, blocked cases and untested combinations. Use the redacted export when sharing results.

## Python tools

These tools support CI, cross-version builds, development instances and migration comparisons. Use Git, Python 3.10+ and the target JDK. You can create and activate a virtual environment first.

```sh
python -m pip install -r tests/requirements.txt
python tests/mc.py list
python tests/mc.py doctor forge-1.20
python tests/mc.py build forge-1.20
python -B -m unittest discover -s tests
```

- Use JDK 21 for generation. See the [loader workflows](../.github/workflows/) for Gradle JDKs. Set variables such as `JAVA_17_HOME` to override discovery. For an unpublished core, run `./gradlew build publishToMavenLocal` with JDK 17 in the sibling ChatImageCode checkout.
- Use `python tests/mc.py affected --base origin/master` to list affected targets. Run `python tests/mc.py build --all --jobs 2` for all targets including Bukkit. Pass each build's `report.json` to [verify_v2_jars.py](verify_v2_jars.py) in chronological order. Use `--all` to check every target and add `--assemble` to create local JARs, ZIP and manifest.
- For interactive debugging, run `python tests/mc.py client forge-1.20 --detach`. Use `status` to find jobs and `stop <job-id>` to stop one. Check Python's separate server consent with `python tests/mc.py eula --status`. Keep its instances, logs and reports in the ignored `tests/.local/` directory.
- [CI](../.github/workflows/test_runtime.yml) runs `python -B tests/check_runner.py` and previews client and server plans. The [cross-process test](test_v2_transport.py) sends V2 frames between JVMs through pipes without starting Minecraft. See also [protocol load](protocol_load.md), [catalogue](catalog.md), [network evidence](network_evidence.md) and [Python workers](node_pool.md).

### Server disk usage

On Windows, Python Forge release tests share immutable library JARs by SHA-256 through `tests/.local/server-jars-v1/`. Runner uses `cache/server-jars-v1/` in each data directory. The tools create protected hard links on the same volume and fall back to private copies if protection, verification or linking fails. They keep the installation, mods under test, launch arguments, settings, worlds and logs separate. Python clears server scratch files only after the requested lifecycle or network checks succeed.

To change one instance, stop its server, copy the JAR to a fresh file, then replace that instance's directory entry. Changing permissions on a shared file affects every link. Summing file sizes by path double-counts shared data.

## Compatibility test scope

Check [mod and plugin compatibility](../docs/ChatImage-Mod-Compatibility.md) separately. Run `python -B -m unittest discover -s tests -p test_compatibility.py` to validate categories, server types and base case references in the [case list](../docs/ChatImage-Mod-Compatibility-Cases.csv). This check runs without Minecraft.
