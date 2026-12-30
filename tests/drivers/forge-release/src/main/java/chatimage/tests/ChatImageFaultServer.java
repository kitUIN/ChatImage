package chatimage.tests;

import com.google.gson.Gson;
import io.github.kituin.ChatImageCode.protocol.V2;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;

/** R06 only. Run the production expiry sweep on its owning executor with a future time.
 * The machine clock, server tick rate and attachment files are never changed by this probe. */
final class ChatImageFaultServer {
    private static final Path ROOT = Path.of("").toAbsolutePath().normalize();
    private static final Path REQUEST = ROOT.resolve("ci-expire.txt");
    private static String run;
    private static boolean scheduled;

    static void install() throws IOException {
        run = ROOT.getParent().getFileName().toString();
        if (!"server".equals(ROOT.getFileName().toString()) || !run.matches("[0-9]{8}-[0-9]{6}-[a-f0-9]{8}")
                || !run.equals(Files.readString(ROOT.resolve("ci-expiry-enabled")))) {
            throw new IllegalStateException("Expected an isolated R06 server");
        }
        MinecraftForge.EVENT_BUS.addListener(ChatImageFaultServer::check);
    }

    private static Object field(Class<?> owner, Object value, String name) throws ReflectiveOperationException {
        var field = owner.getDeclaredField(name);
        field.setAccessible(true);
        return field.get(value);
    }

    private static void check(TickEvent.ServerTickEvent tick) {
        if (scheduled || tick.phase != TickEvent.Phase.END || !Files.isRegularFile(REQUEST)) return;
        scheduled = true;
        try {
            synchronized (V2.class) {
                var worker = (ExecutorService) field(V2.class, null, "worker");
                worker.execute(ChatImageFaultServer::expire);
            }
        } catch (Exception e) {
            fail(e);
        }
    }

    private static void fail(Exception e) {
        e.printStackTrace();
        try {
            Files.writeString(ROOT.resolve("ci-expire.error"), e.getClass().getSimpleName(), StandardOpenOption.CREATE_NEW);
        } catch (IOException ignored) {
            // The controller also bounds this operation with a deadline.
        }
    }

    private static void expire() {
        try {
            List<String> refs = Files.readAllLines(REQUEST);
            if (refs.size() != 2 || refs.get(0).equals(refs.get(1))) throw new IllegalStateException("Expected two references");
            Object store = field(V2.class, null, "server");
            var type = store.getClass();
            Map<?, ?> files = (Map<?, ?>) field(type, store, "files");
            int ttl = (Integer) field(type, null, "TTL");
            var now = V2.class.getDeclaredMethod("now");
            now.setAccessible(true);
            long before = (Long) now.invoke(null);
            long after = Math.addExact(before, ttl * 1000L + 1);
            var records = new ArrayList<Map<String, Object>>();
            var paths = new ArrayList<Path>();
            for (String ref : refs) {
                Object entry = files.get(ref);
                Path file = (Path) field(entry.getClass(), entry, "file");
                long created = (Long) field(entry.getClass(), entry, "created");
                if (!file.toRealPath().startsWith(ROOT) || !ref.equals("ci://" + file.getFileName())
                        || created > before || before - created >= ttl * 1000L) {
                    throw new IllegalStateException("Expected live isolated attachment");
                }
                var record = new LinkedHashMap<String, Object>();
                record.put("ref", ref);
                record.put("created", created);
                record.put("sha256", HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file))));
                records.add(record);
                paths.add(file);
            }
            var sweep = type.getDeclaredMethod("sweep", long.class);
            sweep.setAccessible(true);
            sweep.invoke(store, after);
            for (int n = 0; n < paths.size(); n++) {
                Path path = paths.get(n);
                records.get(n).put("absent", !files.containsKey(refs.get(n)) && Files.notExists(path) &&
                        Files.notExists(path.resolveSibling(".chatimage").resolve(path.getFileName() + ".meta")));
            }
            String json = new Gson().toJson(Map.of("run", run, "before", before, "after", after, "ttl", ttl, "entries", records));
            Path temp = Files.writeString(ROOT.resolve("ci-expired.tmp"), json, StandardOpenOption.CREATE_NEW);
            Files.move(temp, ROOT.resolve("ci-expired.json"));
        } catch (Exception e) {
            fail(e);
        }
    }
}
