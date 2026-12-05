package org.radiance.glue.cameo;

import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;

/** Keeps an existing XML intact until the worker result passes its final UI-thread state check. */
public final class ConfigurationOutput {
    private ConfigurationOutput() { }

    public static Path stageBeside(Path destination) throws java.io.IOException {
        Path parent = destination.toAbsolutePath().getParent();
        Files.createDirectories(parent);
        return Files.createTempFile(parent, ".glue-configuration-", ".xml");
    }

    public static void publish(Path staged, Path destination, Runnable verifyState) throws Exception {
        ConfigurationTask.onEventThread(() -> {
            verifyState.run();
            try { Files.move(staged, destination, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING); }
            catch (AtomicMoveNotSupportedException unsupported) {
                Files.move(staged, destination, StandardCopyOption.REPLACE_EXISTING);
            }
            return null;
        });
    }
}
