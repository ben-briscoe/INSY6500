package org.radiance.glue.cameo;

import java.util.List;
import java.util.Map;
import java.util.Set;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import javax.swing.SwingUtilities;
import javax.swing.Timer;

/** Exercises actual Swing scheduling without a window, SDK, credentials or native model. */
public final class ConfigurationTaskTest {
    private static int checks;

    public static void main(String[] arguments) throws Exception {
        System.setProperty("java.awt.headless", "true");
        responsiveCapture();
        failedCapture();
        eventThreadAccess();
        stableSnapshotState();
        guardedPublication();
        System.out.println("ConfigurationTaskTest: " + checks + " checks passed");
    }

    private static void responsiveCapture() throws Exception {
        CountDownLatch reading = new CountDownLatch(1), release = new CountDownLatch(1), done = new CountDownLatch(1);
        CountDownLatch ticksWhileReading = new CountDownLatch(3);
        AtomicInteger finished = new AtomicInteger(), ticks = new AtomicInteger();
        AtomicReference<Throwable> error = new AtomicReference<>();
        AtomicReference<Timer> timer = new AtomicReference<>();
        Map<String, Object> snapshot = Map.of("ids", List.of("source", "lens", "camera"),
                "response", List.of(1.25, -2.5, 3.75), "project", "unchanged");
        SwingUtilities.invokeAndWait(() -> {
            Timer heartbeat = new Timer(20, event -> {
                ticks.incrementAndGet();
                if (reading.getCount() == 0 && release.getCount() != 0) { ticksWhileReading.countDown(); }
            });
            timer.set(heartbeat); heartbeat.start();
            ConfigurationTask.start(() -> {
                check(!SwingUtilities.isEventDispatchThread(), "model capture runs in the worker");
                reading.countDown();
                if (!release.await(5, TimeUnit.SECONDS)) { throw new IllegalStateException("Capture was never released"); }
                boolean uiRead = ConfigurationTask.onEventThread(SwingUtilities::isEventDispatchThread);
                check(uiRead, "presentation/state reads return to the event thread");
                return snapshot;
            }, result -> {
                try {
                    check(SwingUtilities.isEventDispatchThread(), "result callback runs on the event thread");
                    check(finished.get() == 1, "progress closes before the result is displayed");
                    check(result == snapshot && result.equals(snapshot), "snapshot values, identity and ordering are unchanged");
                } catch (Throwable failure) { error.set(failure); }
                done.countDown();
            }, failure -> { error.set(failure); done.countDown(); }, () -> {
                check(SwingUtilities.isEventDispatchThread(), "progress cleanup runs on the event thread");
                finished.incrementAndGet(); timer.get().stop();
            });
        });
        check(reading.await(3, TimeUnit.SECONDS), "capture starts");
        check(ticksWhileReading.await(3, TimeUnit.SECONDS), "timer continues during a blocked model read");
        check(ticks.get() >= 3, "multiple timer events run before capture finishes");
        release.countDown();
        check(done.await(3, TimeUnit.SECONDS), "capture completes");
        if (error.get() != null) { throw new AssertionError("Asynchronous capture failed", error.get()); }
        check(finished.get() == 1, "progress cleanup occurs once");
    }

    private static void failedCapture() throws Exception {
        CountDownLatch done = new CountDownLatch(1);
        AtomicInteger finished = new AtomicInteger(), successes = new AtomicInteger();
        AtomicReference<Throwable> error = new AtomicReference<>();
        IllegalArgumentException expected = new IllegalArgumentException("native read failed");
        SwingUtilities.invokeAndWait(() -> ConfigurationTask.start(() -> { throw expected; },
                result -> successes.incrementAndGet(), failure -> {
                    try {
                        check(SwingUtilities.isEventDispatchThread(), "failure callback runs on the event thread");
                        check(failure == expected, "the original capture failure reaches the UI");
                        check(finished.get() == 1, "failed capture closes progress before reporting");
                    } catch (Throwable problem) { error.set(problem); }
                    done.countDown();
                }, finished::incrementAndGet));
        check(done.await(3, TimeUnit.SECONDS), "failure is delivered");
        if (error.get() != null) { throw new AssertionError(error.get()); }
        check(successes.get() == 0 && finished.get() == 1, "failure neither reports success nor repeats cleanup");
    }

    private static void eventThreadAccess() throws Exception {
        try { ConfigurationTask.requireEventThread(); throw new AssertionError("Expected a UI-thread guard"); }
        catch (IllegalStateException expected) { check(true, "off-thread UI access is rejected"); }
        String value = ConfigurationTask.onEventThread(() -> {
            ConfigurationTask.requireEventThread(); return "read";
        });
        check(value.equals("read"), "small event-thread reads return their result");
        try {
            ConfigurationTask.onEventThread(() -> { throw new IllegalArgumentException("state changed"); });
            throw new AssertionError("Expected state-check failure");
        } catch (IllegalArgumentException expected) { check(expected.getMessage().equals("state changed"), "state-check errors retain their cause"); }
    }

    private static void stableSnapshotState() {
        Object project = new Object(), undo = new Object(), redo = new Object();
        Map<String, Object> usage = Map.of("primary", Map.of("project_id", "p", "version", "51"),
                "attached_projects", List.of(Map.of("project_id", "b", "version", "6"),
                        Map.of("project_id", "a", "version", "9")));
        ConfigurationCaptureState initial = new ConfigurationCaptureState(project, undo, redo, true, "MODEL", usage, Set.of("view"));
        initial.requireUnchanged(new ConfigurationCaptureState(project, undo, redo, true, "MODEL",
                Map.of("primary", usage.get("primary"), "attached_projects", List.of(
                        Map.of("project_id", "a", "version", "9"), Map.of("project_id", "b", "version", "6"))), Set.of("view")));
        check(true, "attachment iteration order does not invalidate an unchanged snapshot");
        expectChanged(initial, new ConfigurationCaptureState(new Object(), undo, redo, true, "MODEL", usage, Set.of("view")), "project switch");
        expectChanged(initial, new ConfigurationCaptureState(project, new Object(), redo, true, "MODEL", usage, Set.of("view")), "unsaved edit");
        expectChanged(initial, new ConfigurationCaptureState(project, undo, new Object(), true, "MODEL", usage, Set.of("view")), "undo/redo");
        expectChanged(initial, new ConfigurationCaptureState(project, undo, redo, false, "MODEL", usage, Set.of("view")), "dirty state");
        expectChanged(initial, new ConfigurationCaptureState(project, undo, redo, true, "MODEL",
                Map.of("primary", Map.of("project_id", "p", "version", "52"), "attached_projects", usage.get("attached_projects")), Set.of("view")), "save revision");
        expectChanged(initial, new ConfigurationCaptureState(project, undo, redo, true, "MODEL",
                Map.of("primary", usage.get("primary"), "attached_projects", List.of(Map.of("project_id", "a", "version", "10"))), Set.of("view")), "library revision");
        expectChanged(initial, new ConfigurationCaptureState(project, undo, redo, true, "MODEL", usage, Set.of("another view")), "diagram set");
    }

    private static void expectChanged(ConfigurationCaptureState initial, ConfigurationCaptureState current, String name) {
        try { initial.requireUnchanged(current); throw new AssertionError("Expected detection: " + name); }
        catch (IllegalStateException expected) { check(true, "detects concurrent " + name); }
    }

    private static void guardedPublication() throws Exception {
        Path directory = Files.createTempDirectory("glue-config-publication-");
        Path target = directory.resolve("template.xml"), staged = null;
        try {
            Files.writeString(target, "original");
            staged = ConfigurationOutput.stageBeside(target);
            check(staged.getParent().equals(target.getParent()), "staging retains the target's relative-path base");
            Files.writeString(staged, "replacement");
            try {
                ConfigurationOutput.publish(staged, target, () -> { throw new IllegalStateException("changed"); });
                throw new AssertionError("Expected refusal of a stale export");
            } catch (IllegalStateException expected) { check(expected.getMessage().equals("changed"), "stale publication is rejected"); }
            check(Files.readString(target).equals("original") && Files.exists(staged), "stale capture cannot overwrite the old XML");
            ConfigurationOutput.publish(staged, target, () -> check(SwingUtilities.isEventDispatchThread(), "publication guard runs on the event thread"));
            check(Files.readString(target).equals("replacement") && !Files.exists(staged), "accepted output replaces the old XML and consumes staging");
        } finally {
            if (staged != null) { Files.deleteIfExists(staged); }
            Files.deleteIfExists(target); Files.deleteIfExists(directory);
        }
    }

    private static synchronized void check(boolean result, String message) {
        if (!result) { throw new AssertionError(message); }
        checks++;
    }
}
