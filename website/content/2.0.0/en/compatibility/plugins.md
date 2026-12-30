**ChatImage 2.0.0 · Windows x64 · 2026-12-29 to 2026-12-30**

## ChatImage Bukkit {#bukkit}

The server plugin is `ChatImage-2.0.0+1.16.5+bukkit.jar`. The 1.16.5 in its name is the API baseline. The plugin handled V2 attachments in the two-client tests. Players need the matching client mod.

| Server | Two-client passes | Blocked | Checks |
| --- | ---: | ---: | --- |
| [Paper](doc:compatibility.servers.paper) | 42 | 3 | Two-way PNG and GIF transfers, chunked downloads and reconnects |
| [Leaves](doc:compatibility.servers.leaves) | 27 | 1 | Two-way PNG and GIF transfers, chunked downloads and reconnects |

## Chat plugin combinations {#chat}

Separate protocol checks establish which messages reached the receiver. Visual results apply only to the versions tested in game.

| Plugin | Test environment | Finding |
| --- | --- | --- |
| [EssentialsX Chat](doc:compatibility.plugins.essentialsx-chat) | Paper 1.20.1 and 1.21.8 | Sender permissions affect URLs and attachment references |
| [SweetChat](doc:compatibility.plugins.sweetchat) | Leaves 1.21.8 | Default rules rewrite web links and preserve attachment references |
| [TrChat](doc:compatibility.plugins.trchat) | Arclight 1.20.1 | The fixed client previewed website buttons and segmented links |

See [chat link troubleshooting](doc:server.setup#chat-plugins) for configuration.
