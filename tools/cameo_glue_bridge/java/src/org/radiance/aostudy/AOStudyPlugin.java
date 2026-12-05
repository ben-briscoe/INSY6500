package org.radiance.aostudy;

import com.nomagic.actions.AMConfigurator;
import com.nomagic.actions.ActionsCategory;
import com.nomagic.actions.ActionsManager;
import com.nomagic.magicdraw.actions.ActionsConfiguratorsManager;
import com.nomagic.magicdraw.actions.ActionsID;
import com.nomagic.magicdraw.actions.MDAction;
import com.nomagic.magicdraw.plugins.Plugin;

import java.awt.BorderLayout;
import java.awt.Desktop;
import java.awt.GridLayout;
import java.awt.event.ActionEvent;
import java.io.IOException;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import javax.swing.JFileChooser;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JTextField;
import javax.swing.SwingWorker;
import javax.swing.filechooser.FileNameExtensionFilter;

/** Supported ordinary Cameo menu API; SysML v2 input is an explicit textual export. */
public final class AOStudyPlugin extends Plugin {
    private Menu configurator;

    @Override public void init() {
        configurator = new Menu();
        ActionsConfiguratorsManager.getInstance().addMainMenuConfigurator(configurator);
    }
    @Override public boolean close() {
        if (configurator != null) {
            ActionsConfiguratorsManager.getInstance().removeMainMenuConfigurator(configurator);
        }
        // Slurm owns submitted jobs. Neither the local console nor jobs are stopped here.
        return true;
    }
    @Override public boolean isSupported() { return System.getProperty("os.name", "").startsWith("Windows"); }

    private static final class Menu implements AMConfigurator {
        @Override public void configure(ActionsManager manager) {
            if (manager.getActionFor("AO_STUDIES") != null) { return; }
            ActionsCategory tools = (ActionsCategory) manager.getActionFor(ActionsID.TOOLS);
            if (tools == null) { return; }
            ActionsCategory menu = new ActionsCategory("AO_STUDIES", "Glue Studies");
            menu.setNested(true);
            menu.addAction(new Action("AO_STUDIES_SETTINGS", "Configure local connection...", 0));
            if (BridgeSettings.legacyTextExportEnabled()) {
                menu.addAction(new Action("AO_STUDIES_MODEL", "Use legacy exported SysML study...", 1));
            }
            menu.addAction(new Action("AO_STUDIES_PACKAGE", "Use portable layout study...", 3));
            menu.addAction(new Action("AO_STUDIES_CONSOLE", "Open campaign console", 2));
            tools.addAction(menu);
        }
        @Override public int getPriority() { return AMConfigurator.MEDIUM_PRIORITY; }
    }

    private static final class Action extends MDAction {
        private final int kind;
        Action(String id, String label, int kind) { super(id, label, null, null); this.kind = kind; }
        @Override public void actionPerformed(ActionEvent event) {
            try {
                if (kind == 0) { configure(); return; }
                BridgeSettings settings = BridgeSettings.load(BridgeSettings.file());
                String model = null;
                String study = null;
                if (kind == 3) {
                    JFileChooser chooser = new JFileChooser(Path.of(System.getProperty("user.home"), "Documents").toFile());
                    chooser.setDialogTitle("Choose portable layout study definition");
                    chooser.setFileFilter(new FileNameExtensionFilter("Glue study definition (*.json)", "json"));
                    if (chooser.showOpenDialog(null) != JFileChooser.APPROVE_OPTION) { return; }
                    study = chooser.getSelectedFile().getCanonicalPath();
                }
                if (kind == 1) {
                    int result = JOptionPane.showConfirmDialog(null,
                            "This legacy workflow requires a project-supplied text-study adapter.\n"
                            + "The generic campaign client uses portable study definitions.\n\n"
                            + "First export the intended study from Cameo using File > Export To > SysML v2 Textual Notation.\n"
                            + "Choose that .sysml file next. The bridge reads declared study values from the exact export.\n"
                            + "It does not query an unsaved model through the SysML v2 OpenAPI in this Cameo release.\n\n"
                            + "Generating a sampling plan does not submit simulations.",
                            "Use Cameo study export", JOptionPane.OK_CANCEL_OPTION, JOptionPane.INFORMATION_MESSAGE);
                    if (result != JOptionPane.OK_OPTION) { return; }
                    JTextField studyName = new JTextField(settings.get("studyElement"), 48);
                    JPanel studyPanel = new JPanel(new BorderLayout(0, 10));
                    studyPanel.add(new JLabel("Enter the qualified name of the study declared in your exported model."), BorderLayout.NORTH);
                    studyPanel.add(studyName, BorderLayout.CENTER);
                    if (JOptionPane.showConfirmDialog(null, studyPanel, "Choose model study",
                            JOptionPane.OK_CANCEL_OPTION, JOptionPane.PLAIN_MESSAGE) != JOptionPane.OK_OPTION) { return; }
                    settings.set("studyElement", studyName.getText());
                    settings.requireStudyElement();
                    JFileChooser chooser = new JFileChooser();
                    chooser.setDialogTitle("Choose exported SysML v2 study");
                    chooser.setFileFilter(new FileNameExtensionFilter("SysML textual notation (*.sysml)", "sysml"));
                    if (chooser.showOpenDialog(null) != JFileChooser.APPROVE_OPTION) { return; }
                    model = chooser.getSelectedFile().getCanonicalPath();
                    settings.save(BridgeSettings.file());
                }
                launch(settings, model, study);
            } catch (Exception error) { problem(error.getMessage()); }
        }
    }

    private static void configure() throws IOException {
        BridgeSettings settings = BridgeSettings.load(BridgeSettings.file());
        JPanel fields = new JPanel(new GridLayout(0, 2, 8, 6));
        Map<String, JTextField> inputs = new LinkedHashMap<>();
        for (int i = 0; i < BridgeSettings.KEYS.length; i++) {
            String key = BridgeSettings.KEYS[i];
            fields.add(new JLabel(BridgeSettings.LABELS[i]));
            JTextField field = new JTextField(settings.get(key), 48);
            fields.add(field); inputs.put(key, field);
        }
        JPanel panel = new JPanel(new BorderLayout(0, 12));
        panel.add(new JLabel("Paths only. Enter SSH credentials in the console's local SSH terminal, never here."), BorderLayout.NORTH);
        panel.add(fields, BorderLayout.CENTER);
        if (JOptionPane.showConfirmDialog(null, panel, "Glue study connection settings",
                JOptionPane.OK_CANCEL_OPTION, JOptionPane.PLAIN_MESSAGE) != JOptionPane.OK_OPTION) { return; }
        for (Map.Entry<String, JTextField> input : inputs.entrySet()) { settings.set(input.getKey(), input.getValue().getText()); }
        settings.save(BridgeSettings.file());
    }

    private static void launch(BridgeSettings settings, String model) {
        launch(settings, model, null);
    }

    private static void launch(BridgeSettings settings, String model, String study) {
        List<String> command = BridgeLaunch.command(settings, model, study);
        new SwingWorker<URI, Void>() {
            @Override protected URI doInBackground() throws Exception {
                // Do not bind child lifetime to Cameo. The short launcher starts/reuses
                // an independently detached server and publishes a private session.
                Path logDirectory = BridgeSettings.file().getParent();
                Files.createDirectories(logDirectory);
                Path log = Files.createTempFile(logDirectory, "console-launch-", ".log");
                Process child = new ProcessBuilder(command).redirectErrorStream(true).redirectOutput(log.toFile()).start();
                if (!child.waitFor(90, TimeUnit.SECONDS)) {
                    child.destroy();
                    throw new IOException("The local console launcher timed out. Inspect the private launcher log and reopen the console.");
                }
                if (child.exitValue() != 0) {
                    throw new IOException("The local console could not start. In Configure local connection, set the unified "
                            + "Glue campaign command to a built or installed glue-campaign wrapper. Check the private launcher log: " + log);
                }
                Path session = Path.of(BridgeLaunch.toWindowsWslPath(settings.sessionProperties(), settings.get("distribution")));
                return BridgeLaunch.readBrowserUri(session);
            }
            @Override protected void done() {
                try {
                    URI uri = get();
                    if (!Desktop.isDesktopSupported() || !Desktop.getDesktop().isSupported(Desktop.Action.BROWSE)) {
                        problem("A local browser could not be opened. Use the documented console launcher to reconnect.");
                        return;
                    }
                    try { Desktop.getDesktop().browse(uri); }
                    catch (IOException error) { problem("The console started, but the local browser could not open. Reopen the console from this menu."); }
                } catch (Exception error) {
                    Throwable cause = error.getCause() == null ? error : error.getCause();
                    problem(cause.getMessage());
                }
            }
        }.execute();
    }

    private static void problem(String message) {
        JOptionPane.showMessageDialog(null, message == null ? "The operation could not complete." : message,
                "Glue study connection", JOptionPane.ERROR_MESSAGE);
    }
}
