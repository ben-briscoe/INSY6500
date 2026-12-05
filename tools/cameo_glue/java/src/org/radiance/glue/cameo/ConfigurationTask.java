package org.radiance.glue.cameo;

import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.FutureTask;
import java.util.function.Consumer;
import javax.swing.SwingUtilities;
import javax.swing.SwingWorker;

/** Runs read-only configuration work off Swing's event thread, with UI callbacks on it. */
public final class ConfigurationTask {
    private ConfigurationTask() { }

    public static <T> void start(Callable<T> work, Consumer<T> success, Consumer<Throwable> failure,
            Runnable finish) {
        requireEventThread();
        new SwingWorker<T, Void>() {
            @Override protected T doInBackground() throws Exception { return work.call(); }

            @Override protected void done() {
                T result = null;
                Throwable problem = null;
                try { result = get(); }
                catch (Exception error) { problem = cause(error); }
                try { finish.run(); }
                catch (RuntimeException error) {
                    if (problem == null) { problem = error; }
                    else { problem.addSuppressed(error); }
                }
                if (problem != null) { failure.accept(problem); }
                else {
                    try { success.accept(result); }
                    catch (RuntimeException error) { failure.accept(error); }
                }
            }
        }.execute();
    }

    /** A worker may request a small UI/state read while the ordinary event loop remains available. */
    public static <T> T onEventThread(Callable<T> read) throws Exception {
        if (SwingUtilities.isEventDispatchThread()) { return read.call(); }
        FutureTask<T> result = new FutureTask<>(read);
        SwingUtilities.invokeAndWait(result);
        try { return result.get(); }
        catch (ExecutionException error) {
            Throwable cause = cause(error);
            if (cause instanceof Exception exception) { throw exception; }
            if (cause instanceof Error fatal) { throw fatal; }
            throw new IllegalStateException(cause);
        }
    }

    public static void requireEventThread() {
        if (!SwingUtilities.isEventDispatchThread()) {
            throw new IllegalStateException("Configuration UI access must run on Swing's event thread");
        }
    }

    private static Throwable cause(Exception error) {
        return error instanceof ExecutionException && error.getCause() != null ? error.getCause() : error;
    }
}
