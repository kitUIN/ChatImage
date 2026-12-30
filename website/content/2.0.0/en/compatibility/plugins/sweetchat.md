**ChatImage 2.0.0 · SweetChat 1.0.8 · Windows x64 · Tested 2026-12-30**

## Test results {#results}

| Environment | Check | Result |
| --- | --- | --- |
| Leaves 1.21.8 #138 | Default rules | HTTP links changed. V2 attachment references and received bytes remained intact |
| Leaves 1.21.8 #138 | HTTP replacement rule removed | Web links and attachment references stayed intact |
| Paper 1.20.1 #196 | Received message structure replayed with `tellraw` | The click target survived. The first hover downloaded and displayed the image |

**In-game hovering on the original Leaves 1.21.8 setup remains unverified.** The Paper replay only checked client handling of the message structure. See [plugin replacement rules](doc:server.setup#chat-plugins) to preserve URLs.
