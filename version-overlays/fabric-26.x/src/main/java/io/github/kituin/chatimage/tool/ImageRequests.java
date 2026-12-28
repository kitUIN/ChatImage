package io.github.kituin.chatimage.tool;

import chatimage.okhttp3.Dispatcher;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Only owns requests from the bundled ChatImageCode decoder. */
public final class ImageRequests {
    private static final ExecutorService WORKERS = Executors.newCachedThreadPool(
            Thread.ofPlatform().daemon().name("ChatImage download-", 0).factory());
    public static final Dispatcher DISPATCHER = new Dispatcher(WORKERS);

    private ImageRequests() {}

    public static void stop() {
        DISPATCHER.cancelAll();
        WORKERS.shutdownNow();
    }
}
