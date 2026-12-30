package chatimage.tests;

import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLLoader;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/** Standalone client driver. The release mod supplies its own dependencies. */
@Mod("chatimage_test")
public final class ChatImageTest {
    public ChatImageTest() throws IOException, NoSuchAlgorithmException {
        if (FMLLoader.getDist() == net.minecraftforge.api.distmarker.Dist.DEDICATED_SERVER) {
            ChatImageFaultServer.install();
            return;
        }
        String run = System.getProperty("chatimage.test.run");
        String role = System.getenv("CHATIMAGE_ROLE");
        String output = System.getenv("CHATIMAGE_EVIDENCE");
        if (role == null || output == null || run == null || !run.matches("[0-9]{8}-[0-9]{6}-[0-9a-f]{8}")
                || !run.equals(Path.of(output).getFileName().toString()) || !Files.isDirectory(Path.of(output))) {
            throw new IllegalStateException("Missing isolated ChatImage test environment");
        }
        Path release = ModList.get().getModFileById("chatimage").getFile().getFilePath();
        String sha = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                .digest(Files.readAllBytes(release)));
        if (!sha.equals(System.getenv("CHATIMAGE_EXPECTED_SHA256"))) {
            throw new IllegalStateException("Loaded ChatImage differs from the release manifest");
        }
        var info = FMLLoader.versionInfo();
        System.out.printf("CHATIMAGE_RELEASE %s %s %s %s %d%n", run, sha,
                info.mcVersion(), info.forgeVersion(), Runtime.version().feature());
        if (role.equals("network-A") || role.equals("network-B")) {
            ChatImageWire.install();
            MinecraftForge.EVENT_BUS.register(switch (System.getenv("CHATIMAGE_SUITE")) {
                case "R04", "R06", "R07" -> ChatImageFault.class;
                default -> ChatImageNetwork.class;
            });
            return;
        }
        Class<?> driver = switch (role) {
            case "smoke-boot", "smoke-world", "smoke-chat", "smoke-commands", "smoke-chat-commands",
                 "smoke-media", "smoke-gif"
                    -> ChatImageSmoke.class;
            case "smoke-history", "smoke-attachment" -> ChatImageCacheSmoke.class;
            case "smoke-parse", "smoke-confirm", "smoke-layout", "smoke-settings", "smoke-settings-restart",
                 "smoke-reload", "smoke-recovery", "smoke-rejoin" -> ChatImageVisual.class;
            case "smoke-drop", "smoke-paste-text", "smoke-paste-image", "smoke-draft", "smoke-multi",
                 "smoke-cancel" -> ChatImageInput.class;
            default -> throw new IllegalArgumentException("Unknown isolated test scenario");
        };
        MinecraftForge.EVENT_BUS.register(driver);
    }
}
