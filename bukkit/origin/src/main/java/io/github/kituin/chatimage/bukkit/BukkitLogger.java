package io.github.kituin.chatimage.bukkit;

import io.github.kituin.ChatImageCode.IChatImageCodeLogger;

import java.util.logging.Level;
import java.util.logging.Logger;

/** Bridge the core logger to the plugin log without exposing local paths from exceptions. */
final class BukkitLogger implements IChatImageCodeLogger {
    private final Logger logger;

    BukkitLogger(Logger logger) {
        this.logger = logger;
    }

    private void log(Level level, String message, Object[] args) {
        if (args.length == 1 && args[0] instanceof Throwable) {
            logger.log(level, message + " (" + args[0].getClass().getSimpleName() + ")");
        } else {
            logger.log(level, message, args);
        }
    }

    @Override public void info(String message) { logger.info(message); }
    @Override public void info(String message, Object... args) { log(Level.INFO, message, args); }
    @Override public void debug(String message) { logger.fine(message); }
    @Override public void debug(String message, Object... args) { log(Level.FINE, message, args); }
    @Override public void error(String message) { logger.severe(message); }
    @Override public void error(String message, Object... args) { log(Level.SEVERE, message, args); }
    @Override public void warn(String message) { logger.warning(message); }
    @Override public void warn(String message, Object... args) { log(Level.WARNING, message, args); }
}
