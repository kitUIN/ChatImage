## Loader notes {#loader}

- Minecraft 1.18, 1.18.1 and 1.18.2 share `ChatImage-2.0.1+1.18.2+forge.jar`. Client commands and config reload passed on Forge 38.0.17, 39.1.0 and 40.3.0.
- Minecraft 1.20 and 1.20.1 share `ChatImage-2.0.1+1.20.1+forge.jar`. Tested builds were Forge 46.0.14 and 47.4.32 respectively. Two-way transfers and reconnects passed on the native 1.20 mod server, Paper #17 and experimental Leaves #3. All 36 baseline checks passed on 1.20.1.
- Minecraft 1.19.1 and 1.20.3 were tested with Forge 42.0.9 and 49.0.2 respectively. The 1.16.5 checks exclude client commands and config reload.

See [2.0.1 test results](doc:compatibility.reports.v201#loader-results) for feature coverage and JAR digests.
