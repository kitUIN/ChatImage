## Intermittent login failures with Leaves 1.20.6 and NeoForge {#leaves}

When a NeoForge 20.6.144 client joins a Leaves 1.20.6 #215 server, login can occasionally fail because `neoforge:vanilla_filter` is registered twice. The trigger is still unknown.

Try reconnecting. If the error persists, use the same client to join a Paper server on the same Minecraft version for comparison. Once connected, the clients passed the two-way image transfer and reconnect tests.
