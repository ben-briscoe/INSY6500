package org.radiance.glue.cameo.sdk;

import java.awt.BorderLayout;
import java.awt.Cursor;
import java.awt.Dimension;
import java.awt.Dialog;
import java.awt.Window;
import javax.swing.BorderFactory;
import javax.swing.JDialog;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JProgressBar;
import javax.swing.SwingUtilities;
import javax.swing.Timer;
import org.radiance.glue.cameo.ConfigurationTask;

/** Phase-only feedback: native configuration commands do not expose percentage completion. */
final class ConfigurationProgress implements AutoCloseable {
    private final JDialog dialog;
    private final JPanel content = new JPanel(new BorderLayout(0, 12));
    private final JLabel phase = new JLabel("Reading Cameo model...");
    private final JLabel elapsed = new JLabel("0:00 elapsed");
    private final long started = System.nanoTime();
    private final Timer timer;
    private volatile boolean closed;

    ConfigurationProgress(Window owner, String title) {
        ConfigurationTask.requireEventThread();
        dialog = new JDialog(owner, title);
        dialog.setModalityType(Dialog.ModalityType.APPLICATION_MODAL);
        dialog.setDefaultCloseOperation(JDialog.DO_NOTHING_ON_CLOSE);
        dialog.setCursor(Cursor.getPredefinedCursor(Cursor.WAIT_CURSOR));
        content.setBorder(BorderFactory.createEmptyBorder(18, 20, 18, 20));
        JProgressBar bar = new JProgressBar();
        bar.setIndeterminate(true);
        content.add(phase, BorderLayout.NORTH);
        content.add(bar, BorderLayout.CENTER);
        content.add(elapsed, BorderLayout.SOUTH);
        content.setPreferredSize(new Dimension(440, 100));
        dialog.setContentPane(content);
        dialog.pack();
        dialog.setResizable(false);
        dialog.setLocationRelativeTo(owner);
        timer = new Timer(1000, event -> updateElapsed());
    }

    void show() {
        ConfigurationTask.requireEventThread();
        timer.start();
        // A previously started worker performs thread-safe model reads while
        // Swing's normal modal event loop keeps the timer and dialog responsive.
        dialog.setVisible(true);
    }

    void phase(String text) {
        Runnable update = () -> {
            if (closed) { return; }
            phase.setText(text);
            updateElapsed();
        };
        if (SwingUtilities.isEventDispatchThread()) { update.run(); }
        else { SwingUtilities.invokeLater(update); }
    }

    void bringToFront() { dialog.toFront(); }

    private void updateElapsed() {
        long seconds = (System.nanoTime() - started) / 1_000_000_000L;
        elapsed.setText(String.format("%d:%02d elapsed", seconds / 60, seconds % 60));
    }

    @Override public void close() {
        ConfigurationTask.requireEventThread();
        if (closed) { return; }
        closed = true;
        timer.stop();
        dialog.dispose();
    }
}
