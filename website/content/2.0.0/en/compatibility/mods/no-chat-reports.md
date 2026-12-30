**ChatImage 2.0.0 · Windows x64 · Tested 2026-12-30**

**14 combinations passed and two were partially verified.** Passing combinations loaded the mod and returned `preventsChatReports=true` after both launches.

Forge 1.19 and 1.20.2 returned no valid boolean. In separate checks with two offline protocol clients, both combinations delivered intact system messages. The 1.19 test explicitly enabled `convertToGameMessage`. These checks cannot confirm online signing or reporting protection.

## Dedicated server results {#results}

| Minecraft | Loader | No Chat Reports | Result |
| --- | --- | --- | --- |
| 1.19.1 | Fabric 0.20.1 | 1.13.15 | Passed |
| 1.19 | Forge 41.1.0 | 1.2.5 | Partial |
| 1.19.2 | Forge 43.5.0 | 1.5.4 | Passed |
| 1.19.3 | Forge 44.1.0 | 2.0.3 | Passed |
| 1.19.4 | Forge 45.4.0 | 2.1.9 | Passed |
| 1.20.2 | Forge 48.1.0 | 2.3.1 | Partial |
| 1.20.4 | NeoForge 20.4.253 | 2.6.1 | Passed |
| 1.20.6 | NeoForge 20.6.144 | 2.7.4 | Passed |
| 1.21 | NeoForge 21.0.167 | 2.9.1 | Passed |
| 1.21.1 | NeoForge 21.1.269 | 2.9.1 | Passed |
| 1.21.3 | NeoForge 21.3.100 | 2.10.1 | Passed |
| 1.21.4 | NeoForge 21.4.161 | 2.11.0 | Passed |
| 1.21.5 | NeoForge 21.5.101 | 2.12.0 | Passed |
| 26.1.2 | NeoForge 26.1.2.130 | 2.19.3 | Passed |
| 26.2 | NeoForge 26.2.0.95 | 2.20.5 | Passed |
| 26.3 | NeoForge 26.3.0.119 | 2.21.3 | Passed |
