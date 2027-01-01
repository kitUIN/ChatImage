## Dedicated Fabric 1.20.2 build {#fabric}

Use `ChatImage-2.0.1+1.20.2+fabric.jar` on Minecraft 1.20.2. Minecraft 1.20 and 1.20.1 share `ChatImage-2.0.1+1.20+fabric.jar`; using the 1.20 JAR on 1.20.2 minimal installs fails to launch.

## Translations on Fabric 1.21.9 and 1.21.10 {#translations}

Minecraft 1.21.9 and 1.21.10 share `ChatImage-2.0.1+1.21.9+fabric.jar`. If `/chatimage reload` or the settings screen displays raw translation keys (such as `padding.chatimage.gui`), verify your file SHA-256 against the latest build in the [2.0.1 test results](doc:compatibility.reports.v201).

![Reload confirmation with translated text](/media/fabric-201-view.webp)

![Settings buttons with translated labels](/media/fabric-201-settings.webp)

## Leaves 1.20.6 with NeoForge {#leaves}

Leaves #215 with NeoForge 20.6.144 can occasionally hit a duplicate `neoforge:vanilla_filter` registration error during login. Once connected, two-way image transfers and reconnects pass. If this happens, reconnect or compare against Paper on the same version.

## Forge and NeoForge JARs {#blocked}

Forge 1.18 through 1.18.2 share the 1.18.2 JAR. Forge 1.20 and 1.20.1 share the 1.20.1 JAR. Settings persistence and world re-entry passed on NeoForge 1.21.6. Check the [tested file digests](doc:compatibility.reports.v201#loader-results) to distinguish JARs with identical names.

## Plugin server builds and whitelists {#plugin-builds}

Two-way transfers and reconnects passed with Forge 46.0.14 on Paper 1.20 #17. Check the build number for the 24 scenarios on [prerelease Paper or experimental Leaves servers](doc:compatibility.reports.v201#plugin-builds). The tested Paper 26.4 #71 and 26.4.1 #94 servers used a whitelist. If a client reports that it is not whitelisted, confirm that both players have permission to join.

## Add-ons and reporting {#help}

Verify ChatImage in a clean instance before adding [chat mods](doc:compatibility.mods) or [plugins](doc:compatibility.plugins). See [add-on notes](doc:compatibility#chat-addons) for known behaviors, and include your query link and [redacted logs](doc:faq#report) when reporting issues.
