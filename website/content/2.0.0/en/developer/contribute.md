Bug reports, code fixes, and documentation improvements are all welcome.

## Reporting bugs {#issue}

Check [GitHub Issues](https://github.com/kitUIN/ChatImage/issues) first to see if someone already reported it. Include [redacted reproduction steps](doc:faq#report) and note where things go wrong—input, upload, recognition, download, or rendering. For visual or UI changes, cropped before-and-after screenshots help a lot.

## Working on the mod {#build}

1. Grab the matching template files in the [ChatImage repository](https://github.com/kitUIN/ChatImage). ModMultiVersion regenerates target directories from scratch, so edit shared templates, loader templates, or the 26.x overlays rather than generated folders.
2. Make sure the mod version and core library version match. If you're building against an unpublished ChatImageCode version, build the matching branch with JDK 17 and publish it to your local Maven repo first.
3. Run `./init.ps1` (or `bash init.sh`) from the repo root using JDK 21, then switch into a target project and run Gradle `clean build`. Forge 1.20 uses JDK 17, and Minecraft 26.x uses JDK 25.
4. Whenever you touch version conditions, build targets on both sides of the branch; after changing shared 26.x client code, test both Fabric and NeoForge. You can use the [integration checklist](doc:developer.integration#check) for quick manual verification.
5. Use **ChatImageTestRunner** for in-game regression tests. It currently supports Windows x64 with Minecraft 1.20.1, Forge 47.4.32 and Java 17. Follow `tests/README_EN.md` in the repository to select cases and enable the source build when testing local edits. Report results for other versions separately.

## Improving the docs {#docs}

Check the reading version and source version in the page footer before editing: behavior changes specific to one release belong in a versioned revision, while shared fixes and wording improvements can go straight into the source file. Keep stable heading anchors aligned between Chinese and English, and make sure written steps match the interactive simulator above them.

When opening a PR, list the loaders and Minecraft versions you touched and separate successful builds, in-game checks, and untested combinations. For docs-only PRs, verifying the site build, links, and interactive tests in `website/` is enough.
