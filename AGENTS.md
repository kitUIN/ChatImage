# Repository Guidelines

## ModMultiVersion and Project Structure

ChatImage relies on **ModMultiVersion** for compatibility across Minecraft versions and loaders. Edit the source templates. ModMultiVersionTool overwrites generated files in targets such as `forge/forge-1.20/`.

- `origin/src/main/` holds shared Java and resources, including translations under `resources/assets/chatimage/lang/`.
- Templates in `fabric/origin/`, `forge/origin/`, and `neoforge/origin/` override entire shared files at matching paths.
- Fabric and NeoForge share 26.x client templates in `origin/`. Where implementations differ, `*Legacy.java` and `*26.java` use mutually exclusive `ONLY` conditions and `RENAME` to generate the same class name. Check both loaders after shared changes.

Commit target markers such as `.placeholder` and `support_version.txt`. Exclude generated sources, `ChatImage-jar/`, and `tests/.local/`.

## Agent Skills

Use the `modmultiversion` skill (`~/.codex/skills/modmultiversion/SKILL.md`) when adding targets, editing conditions or aliases, or troubleshooting generation. For testing, consult the relevant repository skill under `.agents/skills/<name>/SKILL.md` when available.

- `chatimage-runtime` checks JDKs, builds targets, and manages isolated instances.
- `chatimage-playtest` covers in-game regression testing.
- `chatimage-media-test` covers image previews, GIF playback, and input.
- `chatimage-network-test` covers transfers between clients.

## Build and Run

After template edits, regenerate projects from the repository root with JDK 21 using PowerShell (`./init.ps1`) or Bash (`bash init.sh`). Choose the Gradle JDK from `.github/workflows/test_<loader>.yml`. Forge 1.20 uses JDK 17 and Minecraft 26.x uses JDK 25.

Change into a generated directory such as `forge/forge-1.20/`. On Linux or macOS, run `chmod +x gradlew` first. On Windows, replace `./gradlew` with `.\gradlew.bat`.

- `./gradlew clean build` rebuilds the mod and runs Gradle checks.
- `./gradlew runClient` launches the development client.

## Coding Style

Indent Java with four spaces. Use PascalCase for classes, camelCase for methods and fields, and `UPPER_SNAKE_CASE` for constants.

In ModMultiVersion templates, keep directives like `// IF >= fabric-1.21` and `// END IF` at column one. Prefix each branch’s code lines with `//`. Define recurring class-name aliases such as `#ChatScreen#` in `.idea/ModAliasState.xml`.

## Testing

Build affected targets on both sides of each changed version condition. No minimum coverage percentage is configured.

Use **ChatImageTestRunner** for in-game regression on Windows x64 with Minecraft 1.20.1, Forge 47.4.32 and Java 17. Follow the [testing guide](tests/README_EN.md) to preview cases and run `check --project . --build` against the working tree. Report the cases that ran. A plan or a successful build alone provides no in-game evidence.

Keep the Python tools for CI, cross-version builds, development instances and migration comparisons. Name Python tests `tests/test_*.py` and run them with `python -m unittest discover -s tests`.

## Commits and Pull Requests

Follow recent commit subjects such as `fix(fabric): preserve image URLs` or `feat(neoforge): support Minecraft 26.2`. Describe the change, link related issues, and list the loader and Minecraft versions tested. Distinguish successful builds from in-game checks. Include screenshots for visible changes and redact private chat or paths from logs.
