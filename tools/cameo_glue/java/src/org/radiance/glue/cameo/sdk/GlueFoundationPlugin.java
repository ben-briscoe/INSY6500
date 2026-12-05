package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.sysml.model.sysml.PartUsage;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.nomagic.actions.AMConfigurator;
import com.nomagic.actions.ActionsCategory;
import com.nomagic.actions.ActionsManager;
import com.nomagic.magicdraw.actions.ActionsConfiguratorsManager;
import com.nomagic.magicdraw.actions.ActionsID;
import com.nomagic.magicdraw.actions.MDAction;
import com.nomagic.magicdraw.core.Application;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.plugins.Plugin;
import com.nomagic.magicdraw.ui.browser.Node;

import java.awt.BorderLayout;
import java.awt.Dimension;
import java.awt.GridLayout;
import java.awt.event.ActionEvent;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import javax.swing.JFileChooser;
import javax.swing.JDialog;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.JTable;
import javax.swing.JTabbedPane;
import javax.swing.JTextArea;
import javax.swing.JTextField;
import javax.swing.filechooser.FileNameExtensionFilter;

import org.radiance.glue.cameo.Bindings;
import org.radiance.glue.cameo.CatalogAdditionPlan;
import org.radiance.glue.cameo.ConfigurationCaptureState;
import org.radiance.glue.cameo.ConfigurationOutput;
import org.radiance.glue.cameo.ConfigurationTask;
import org.radiance.glue.cameo.DefinitionUpdatePlan;
import org.radiance.glue.cameo.DocumentationUpdatePlan;
import org.radiance.glue.cameo.ExpressionReferenceUpdatePlan;
import org.radiance.glue.cameo.ExternalInputResources;
import org.radiance.glue.cameo.FeatureTypingUpdatePlan;
import org.radiance.glue.cameo.InstanceConfigurationUpdatePlan;
import org.radiance.glue.cameo.Json;
import org.radiance.glue.cameo.LibraryReferenceUpdatePlan;
import org.radiance.glue.cameo.NamespaceRenamePlan;
import org.radiance.glue.cameo.PackageReorganizationPlan;
import org.radiance.glue.cameo.ProjectUsageUpdatePlan;
import org.radiance.glue.cameo.RequestMapper;
import org.radiance.glue.cameo.RuntimeLaunch;
import org.radiance.glue.cameo.RuntimeSettings;
import org.radiance.glue.cameo.SemanticSnapshot;
import org.radiance.glue.cameo.ViewCreationPlan;

/** Separate configuration/library plugin. Existing campaign and SSH tooling is unchanged. */
public final class GlueFoundationPlugin extends Plugin {
    private Menu menu;
    private static final Map<String, PendingUsage> pendingUsageUpdates = new LinkedHashMap<>();
    private static ConfigurationProgress activeProgress;
    private record PendingUsage(ProjectUsageUpdatePlan plan, Set<String> definitionIds) { }

    @Override public void init() {
        menu = new Menu();
        ActionsConfiguratorsManager.getInstance().addMainMenuConfigurator(menu);
    }
    @Override public boolean close() {
        if (menu != null) { ActionsConfiguratorsManager.getInstance().removeMainMenuConfigurator(menu); }
        return true;
    }
    @Override public boolean isSupported() { return true; }

    private static final class Menu implements AMConfigurator {
        @Override public int getPriority() { return AMConfigurator.MEDIUM_PRIORITY; }
        @Override public void configure(ActionsManager manager) {
            if (manager.getActionFor("GLUE_CONFIGURATION") != null) { return; }
            ActionsCategory tools = (ActionsCategory) manager.getActionFor(ActionsID.TOOLS);
            if (tools == null) { return; }
            ActionsCategory category = new ActionsCategory("GLUE_CONFIGURATION", "Glue Configuration");
            category.setNested(true);
            category.addAction(new Action("GLUE_CONFIGURATION_SETTINGS", "Configure native runtime...", 0));
            category.addAction(new Action("GLUE_CONFIGURATION_EXPORT", "Generate Glue XML...", 1));
            category.addAction(new Action("GLUE_CONFIGURATION_AUDIT", "Validate libraries for Glue export", 2));
            category.addAction(new Action("GLUE_CONFIGURATION_UPDATE_DEFINITIONS", "Apply library updates...", 3));
            tools.addAction(category);
        }
    }

    private static final class Action extends MDAction {
        private final int kind;
        Action(String id, String name, int kind) { super(id, name, null, null); this.kind = kind; }
        @Override public void actionPerformed(ActionEvent event) {
            try {
                if (activeProgress != null) { activeProgress.bringToFront(); return; }
                if (kind == 0) { configure(); return; }
                Project project = Application.getInstance().getProject();
                if (project == null) { throw new IllegalArgumentException("Open the model first"); }
                if (kind == 3) { updateLibrary(project); return; }
                RuntimeSettings settings = RuntimeSettings.load(RuntimeSettings.file());
                settings.validate(); settings.requireManifests();
                Bindings bindings = Bindings.load(settings.lines("manifests").stream().map(Path::of).toList());
                PartUsage selected = null;
                Path output = null;
                if (kind == 1) {
                    Node[] selectedNodes = project.getBrowser().getContainmentTree().getSelectedNodes();
                    if (selectedNodes.length != 1 || !(selectedNodes[0].getUserObject() instanceof PartUsage usage)) {
                        throw new IllegalArgumentException("Select one concrete Executor part usage in the containment tree");
                    }
                    selected = usage;
                    JFileChooser chooser = new JFileChooser();
                    chooser.setDialogTitle("Write native Glue configuration");
                    chooser.setFileFilter(new FileNameExtensionFilter("Glue XML configuration", "xml"));
                    if (chooser.showSaveDialog(null) != JFileChooser.APPROVE_OPTION) { return; }
                    output = RuntimeLaunch.xmlOutputPath(chooser.getSelectedFile().getCanonicalFile().toPath());
                    if (Files.exists(output) && JOptionPane.showConfirmDialog(null,
                            "Replace the selected XML after native validation succeeds?", "Generate Glue XML",
                            JOptionPane.OK_CANCEL_OPTION) != JOptionPane.OK_OPTION) { return; }
                }
                CaptureSeed seed = CaptureSeed.capture(project);
                ConfigurationProgress progress = new ConfigurationProgress(Application.getInstance().getMainFrame(),
                        kind == 1 ? "Generating Glue XML" : "Checking Glue libraries");
                activeProgress = progress;
                PartUsage selection = selected;
                Path destination = output;
                try {
                    ConfigurationTask.start(() -> captureAndRun(project, settings, bindings, selection, destination, progress, seed),
                            result -> {
                                seed.verify(project);
                                clearVerifiedUsageUpdates(result.snapshot().inventory());
                                showReport(result.report());
                            }, failure -> problem(failure.getMessage()), () -> finishProgress(progress));
                    progress.show();
                } catch (RuntimeException | Error failure) {
                    finishProgress(progress);
                    throw failure;
                }
            } catch (Exception error) { problem(error.getMessage()); }
        }
    }

    private record CapturedConfiguration(SemanticSnapshot.Snapshot snapshot, Map<String, Object> report) { }

    /** UI/project state is obtained on the event thread, separate from thread-safe model reads. */
    private record CaptureSeed(Map<String, Object> projectUsage, Set<String> diagramIds, ConfigurationCaptureState state) {
        static CaptureSeed capture(Project project) {
            ConfigurationTask.requireEventThread();
            if (project.getPrimaryProject() == null || project.getPrimaryProject().isClosed()
                    || Application.getInstance().getProject() != project) {
                throw new IllegalStateException("Keep the selected Cameo project open during configuration capture");
            }
            Editing editing = Editing.getInstance(project);
            if (editing.isBusy() || editing.getCommandForAppending() != null) {
                throw new IllegalStateException("Finish the current Cameo edit before configuration capture");
            }
            Map<String, Object> usage = ProjectUsageInventory.capture(project);
            Set<String> diagrams = new LinkedHashSet<>();
            for (var diagram : project.getDiagrams()) { diagrams.add(diagram.getDiagram().getID()); }
            ConfigurationCaptureState state = new ConfigurationCaptureState(project.getPrimaryProject(),
                    editing.getCommandForUndo(), editing.getCommandForRedo(), project.isDirty(),
                    String.valueOf(project.getDirtyType()), usage, diagrams);
            return new CaptureSeed(usage, Set.copyOf(diagrams), state);
        }

        void verify(Project project) { state.requireUnchanged(capture(project).state()); }
    }

    private static CapturedConfiguration captureAndRun(Project project, RuntimeSettings settings, Bindings bindings,
            PartUsage selected, Path output, ConfigurationProgress progress, CaptureSeed seed) throws Exception {
        // Refresh1 explicitly documents thread-safe KerML/SysML reads. UI selection,
        // presentation IDs, editing checks and project-state tokens remain on the EDT.
        progress.phase("Reading Cameo model...");
        SemanticSnapshot.Snapshot snapshot = new Refresh1SemanticAdapter(bindings, progress::phase, seed.projectUsage())
                .capture(project, selected);
        progress.phase("Reading project structure...");
        snapshot.inventory().put("package_structure", new PackageReorganizationAdapter().inventory(project,
                Json.object(seed.projectUsage().get("primary")), seed.diagramIds()));
        snapshot.inventory().put("library_references", LibraryReferenceUpdateAdapter.inventory(project, seed.projectUsage()));
        ConfigurationTask.onEventThread(() -> { seed.verify(project); return null; });
        progress.phase("Preparing configuration request...");
        RuntimeLaunch runtime = new RuntimeLaunch(settings);
        Map<String, Object> request = selected == null ? null : new RequestMapper(bindings, value -> {
            if (value.startsWith("/") || value.startsWith("\\\\")
                    || value.matches("^[A-Za-z]:[/\\\\].*")) { return runtime.nativePath(value); }
            return value;
        }).request(snapshot.selected(), settings.lines("libraryPaths").stream().map(runtime::nativePath).toList());
        if (request != null) {
            progress.phase("Resolving linked calibration files...");
            ExternalInputResources.resolve(bindings, snapshot, request, output.toAbsolutePath().getParent(), value -> {
                if (value.startsWith("/") || value.startsWith("\\\\") || value.matches("^[A-Za-z]:[/\\\\].*")) {
                    return runtime.nativePath(value);
                }
                return value;
            });
        }
        return new CapturedConfiguration(snapshot, runNativeConfiguration(project, settings, bindings, snapshot,
                request, output, progress, seed));
    }

    private static void finishProgress(ConfigurationProgress progress) {
        try { progress.close(); }
        finally { if (activeProgress == progress) { activeProgress = null; } }
    }

    private static void updateLibrary(Project project) throws Exception {
        JFileChooser chooser = new JFileChooser();
        chooser.setDialogTitle("Select library update plan");
        chooser.setFileFilter(new FileNameExtensionFilter("Glue library update plan", "json"));
        if (chooser.showOpenDialog(null) != JFileChooser.APPROVE_OPTION) { return; }
        Path source = chooser.getSelectedFile().getCanonicalFile().toPath();
        if (!Files.isRegularFile(source) || Files.size(source) > 16 * 1024 * 1024) {
            throw new IllegalArgumentException("Select a library update plan smaller than 16 MB");
        }
        String text = Files.readString(source);
        Map<String, Object> parsed = Json.object(Json.parse(text));
        Map<String, Object> preview;
        java.util.function.Supplier<Map<String, Object>> apply;
        if (DefinitionUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            DefinitionUpdatePlan plan = DefinitionUpdatePlan.fromJson(parsed);
            DefinitionUpdateAdapter adapter = new DefinitionUpdateAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (LibraryReferenceUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            LibraryReferenceUpdatePlan plan = LibraryReferenceUpdatePlan.fromJson(parsed);
            LibraryReferenceUpdateAdapter adapter = new LibraryReferenceUpdateAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (DocumentationUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            DocumentationUpdatePlan plan = DocumentationUpdatePlan.fromJson(parsed);
            DocumentationUpdateAdapter adapter = new DocumentationUpdateAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (ExpressionReferenceUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            ExpressionReferenceUpdatePlan plan = ExpressionReferenceUpdatePlan.fromJson(parsed);
            ExpressionReferenceUpdateAdapter adapter = new ExpressionReferenceUpdateAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (FeatureTypingUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            FeatureTypingUpdatePlan plan = FeatureTypingUpdatePlan.fromJson(parsed);
            FeatureTypingUpdateAdapter adapter = new FeatureTypingUpdateAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (InstanceConfigurationUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            InstanceConfigurationUpdatePlan plan = InstanceConfigurationUpdatePlan.fromJson(parsed);
            InstanceConfigurationUpdateAdapter adapter = new InstanceConfigurationUpdateAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (ViewCreationPlan.SCHEMA.equals(parsed.get("schema"))) {
            ViewCreationPlan plan = ViewCreationPlan.fromJson(parsed);
            ViewCreationAdapter adapter = new ViewCreationAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (CatalogAdditionPlan.SCHEMA.equals(parsed.get("schema"))) {
            CatalogAdditionPlan plan = CatalogAdditionPlan.fromJson(parsed);
            CatalogAdditionAdapter adapter = new CatalogAdditionAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (NamespaceRenamePlan.SCHEMA.equals(parsed.get("schema"))) {
            NamespaceRenamePlan plan = NamespaceRenamePlan.fromJson(parsed);
            NamespaceRenameAdapter adapter = new NamespaceRenameAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (PackageReorganizationPlan.SCHEMA.equals(parsed.get("schema"))) {
            PackageReorganizationPlan plan = PackageReorganizationPlan.fromJson(parsed);
            PackageReorganizationAdapter adapter = new PackageReorganizationAdapter();
            preview = adapter.preview(project, plan);
            apply = () -> adapter.apply(project, plan);
        } else if (ProjectUsageUpdatePlan.SCHEMA.equals(parsed.get("schema"))) {
            ProjectUsageUpdatePlan plan = ProjectUsageUpdatePlan.fromJson(parsed);
            ProjectUsageUpdateAdapter adapter = new ProjectUsageUpdateAdapter();
            String key = plan.projectId() + "/" + plan.attachmentProjectId();
            if (pendingUsageUpdates.containsKey(key)) {
                throw new IllegalStateException("A request for this library is already pending. "
                        + "Run library validation to verify the resulting revision before another request.");
            }
            preview = adapter.preview(project, plan);
            apply = () -> {
                try {
                    RuntimeSettings current = RuntimeSettings.load(RuntimeSettings.file());
                    Bindings bindings = Bindings.load(current.lines("manifests").stream().map(Path::of).toList());
                    Map<String, Object> before = new Refresh1SemanticAdapter(bindings).capture(project, null).inventory();
                    pendingUsageUpdates.put(key, new PendingUsage(plan, definitionIds(before)));
                    return adapter.apply(project, plan);
                } catch (RuntimeException error) {
                    // apply returns a request-error report if the native request
                    // started. A thrown preflight failure has made no request.
                    pendingUsageUpdates.remove(key);
                    throw error;
                } catch (Exception error) {
                    pendingUsageUpdates.remove(key);
                    throw new IllegalStateException(error.getMessage(), error);
                }
            };
        } else {
            throw new IllegalArgumentException("Unsupported library update plan schema");
        }
        List<Object> changes = Json.array(preview.getOrDefault("changes", List.of()));
        List<Map<String, Object>> changed = changes.stream().map(Json::object)
                .filter(row -> Boolean.TRUE.equals(row.get("changed"))).toList();
        if (changed.isEmpty()) {
            JOptionPane.showMessageDialog(null, "The selected plan requires no changes.",
                    "Glue library updates", JOptionPane.INFORMATION_MESSAGE);
            return;
        }
        Object[][] rows = new Object[changed.size()][3];
        for (int index = 0; index < changed.size(); index++) {
            Map<String, Object> change = changed.get(index);
            rows[index] = new Object[]{change.get("qualified_name"),
                    change.getOrDefault("declared_bases", change.getOrDefault("expected_type",
                            preview.getOrDefault("expected_namespace", "(new declaration)"))),
                    change.getOrDefault("desired_bases", change.getOrDefault("desired_type",
                            change.getOrDefault("desired_qualified_name", change.get("kind"))))};
        }
        JPanel panel = new JPanel(new BorderLayout(0, 10));
        panel.add(new JLabel("Update " + changed.size() + " declarations in " + project.getName()
                + (Boolean.FALSE.equals(preview.get("undoable"))
                        ? "; only the selected library revision changes."
                        : " using one undoable Cameo command.")), BorderLayout.NORTH);
        JScrollPane summary = new JScrollPane(new JTable(rows,
                new Object[]{"Declaration", "Current", "Updated"}));
        if (changed.stream().anyMatch(row -> row.containsKey("desired_body"))) {
            JTabbedPane tabs = new JTabbedPane();
            tabs.addTab("Summary", summary);
            StringBuilder bodies = new StringBuilder();
            for (Map<String, Object> change : changed) {
                bodies.append(change.get("qualified_name")).append("\n\nCurrent:\n")
                        .append(change.get("expected_body")).append("\n\nUpdated:\n")
                        .append(change.get("desired_body")).append("\n\n");
            }
            JTextArea documentation = new JTextArea(bodies.toString());
            documentation.setEditable(false);
            documentation.setLineWrap(true);
            documentation.setWrapStyleWord(true);
            documentation.setCaretPosition(0);
            tabs.addTab("Documentation", new JScrollPane(documentation));
            tabs.setPreferredSize(new Dimension(840, 460));
            panel.add(tabs, BorderLayout.CENTER);
        } else {
            panel.add(summary, BorderLayout.CENTER);
        }
        if (JOptionPane.showOptionDialog(null, panel, "Review Glue library updates",
                JOptionPane.DEFAULT_OPTION, JOptionPane.PLAIN_MESSAGE, null,
                new Object[]{"Apply updates", "Cancel"}, "Cancel") != 0) { return; }
        RuntimeSettings settings = RuntimeSettings.load(RuntimeSettings.file());
        Files.createDirectories(settings.workingDirectory());
        Path directory = Files.createTempDirectory(settings.workingDirectory(), "library-update-");
        Files.writeString(directory.resolve("plan.json"), text);
        Files.writeString(directory.resolve("preview.json"), Json.write(preview));
        Map<String, Object> result;
        try {
            result = apply.get();
        } catch (RuntimeException failure) {
            Map<String, Object> diagnostic = new LinkedHashMap<>();
            diagnostic.put("schema", "glue-cameo-library-update-failure-v1");
            diagnostic.put("valid", false);
            diagnostic.put("phase", "failed");
            diagnostic.put("message", failure.getMessage());
            try { Files.writeString(directory.resolve("failure.json"), Json.write(diagnostic)); }
            catch (java.io.IOException reportFailure) { failure.addSuppressed(reportFailure); }
            throw failure;
        }
        try {
            Files.writeString(directory.resolve("result.json"), Json.write(result));
        } catch (java.io.IOException error) {
            JOptionPane.showMessageDialog(null,
                    "Library updates were applied, but their report could not be saved: " + error.getMessage()
                    + "\nSave the project to keep the edits, or use Undo to revert the command.",
                    "Glue library updates", JOptionPane.WARNING_MESSAGE);
            return;
        }
        if (!Boolean.TRUE.equals(result.get("valid"))) {
            problem("The library update could not be confirmed. Run library validation before retrying.\n"
                    + result.getOrDefault("request_error", "Inspect the update report.") + "\nReports: " + directory);
            return;
        }
        if ("requested".equals(result.get("phase"))) {
            JOptionPane.showMessageDialog(null,
                    "The selected library update was requested. Wait for Cameo to finish, then save and run library validation."
                    + "\nReports: " + directory,
                    "Glue library updates", JOptionPane.INFORMATION_MESSAGE);
            return;
        }
        JOptionPane.showMessageDialog(null,
                "Library updates applied. Save the project to keep them.\nReports: " + directory,
                "Glue library updates", JOptionPane.INFORMATION_MESSAGE);
    }

    private static Set<String> definitionIds(Map<String, Object> inventory) {
        Set<String> result = new LinkedHashSet<>();
        for (Object rawLibrary : Json.array(inventory.getOrDefault("libraries", List.of()))) {
            for (Object rawDefinition : Json.array(Json.object(rawLibrary).getOrDefault("definitions", List.of()))) {
                Object id = Json.object(rawDefinition).get("element_id");
                if (id instanceof String text && !text.isBlank()) { result.add(text); }
            }
        }
        return Set.copyOf(result);
    }

    private static void clearVerifiedUsageUpdates(Map<String, Object> inventory) {
        Map<String, Object> usage = Json.object(inventory.getOrDefault("project_usage", Map.of()));
        String primaryId = String.valueOf(Json.object(usage.getOrDefault("primary", Map.of())).get("project_id"));
        Set<String> ids = definitionIds(inventory);
        pendingUsageUpdates.entrySet().removeIf(entry -> {
            PendingUsage pending = entry.getValue();
            ProjectUsageUpdatePlan plan = pending.plan();
            if (!plan.projectId().equals(primaryId) || !ids.containsAll(pending.definitionIds())) { return false; }
            return Json.array(usage.getOrDefault("attached_projects", List.of())).stream().map(Json::object)
                    .anyMatch(row -> plan.attachmentProjectId().equals(row.get("project_id"))
                            && plan.expectedUri().equals(row.get("location_uri"))
                            && String.valueOf(plan.desiredVersion()).equals(String.valueOf(row.get("version"))));
        });
    }

    private static void configure() throws Exception {
        RuntimeSettings settings = RuntimeSettings.load(RuntimeSettings.file());
        JPanel rows = new JPanel(new GridLayout(0, 2, 8, 8));
        Map<String, JTextArea> fields = new LinkedHashMap<>();
        for (int index = 0; index < RuntimeSettings.KEYS.length; index++) {
            String key = RuntimeSettings.KEYS[index];
            rows.add(new JLabel(RuntimeSettings.LABELS[index]));
            JTextArea field = new JTextArea(settings.get(key), key.equals("manifests") || key.equals("libraryPaths") ? 3 : 1, 45);
            rows.add(new JScrollPane(field)); fields.put(key, field);
        }
        JPanel panel = new JPanel(new BorderLayout(0, 12));
        panel.add(new JLabel("Local/WSL configuration tools only. The runtime reports its actual Core version."), BorderLayout.NORTH);
        panel.add(rows, BorderLayout.CENTER);
        if (JOptionPane.showConfirmDialog(null, panel, "Glue native runtime",
                JOptionPane.OK_CANCEL_OPTION, JOptionPane.PLAIN_MESSAGE) != JOptionPane.OK_OPTION) { return; }
        for (Map.Entry<String, JTextArea> field : fields.entrySet()) { settings.set(field.getKey(), field.getValue().getText()); }
        settings.save(RuntimeSettings.file());
    }

    private static Map<String, Object> runNativeConfiguration(Project project, RuntimeSettings settings, Bindings bindings,
            SemanticSnapshot.Snapshot snapshot, Map<String, Object> request, Path destination,
            ConfigurationProgress progress, CaptureSeed seed) throws Exception {
        progress.phase("Writing model snapshot...");
        Files.createDirectories(settings.workingDirectory());
        Path directory = Files.createTempDirectory(settings.workingDirectory(), "configuration-");
        Path semanticFile = directory.resolve("semantic-snapshot.json");
        Files.writeString(semanticFile, Json.write(snapshot.inventory()));
        RuntimeLaunch runtime = new RuntimeLaunch(settings);
        Path catalogFile = directory.resolve("native-catalog.json");
        LinkedHashSet<String> libraries = new LinkedHashSet<>();
        for (Map<String, Object> manifest : bindings.manifests()) {
            for (Object value : Json.array(manifest.get("definitions"))) {
                Map<String, Object> definition = Json.object(value);
                if (!"model".equals(definition.get("role"))) { continue; }
                String library = String.valueOf(definition.getOrDefault("library", ""));
                if (!library.isBlank()) { libraries.add(library); }
            }
        }
        progress.phase("Inspecting native libraries...");
        RuntimeLaunch.Result catalog = runtime.run(runtime.catalogCommand(catalogFile, new ArrayList<>(libraries)),
                directory.resolve("catalog-stdout.log"), directory.resolve("catalog-stderr.log"), 120);
        Map<String, Object> catalogResult = readReport(catalogFile, catalog);
        if (!Boolean.TRUE.equals(catalogResult.get("valid"))) { return catalogResult; }
        Object actualVersion = catalogResult.get("core_version");
        if (!(actualVersion instanceof String version) || version.isBlank()) {
            throw new IllegalArgumentException("The native catalog does not report Core version; use the supported glue-config runtime");
        }
        settings.set("coreContractVersion", version);
        runtime = new RuntimeLaunch(settings);
        Path auditFile = directory.resolve("library-audit.json");
        progress.phase("Checking model/library compatibility...");
        RuntimeLaunch.Result audit = runtime.run(runtime.auditCommand(catalogFile, semanticFile, auditFile),
                directory.resolve("audit-stdout.log"), directory.resolve("audit-stderr.log"), 120);
        Map<String, Object> auditResult = readReport(auditFile, audit);
        auditResult.put("report_directory", directory.toString());
        if (request == null || !Boolean.TRUE.equals(auditResult.get("valid"))) { return auditResult; }
        ConfigurationTask.onEventThread(() -> { seed.verify(project); return null; });
        Path requestFile = directory.resolve("composition-request.json");
        Files.writeString(requestFile, Json.write(request));
        Path reportFile = directory.resolve("native-export.json");
        Path staged = ConfigurationOutput.stageBeside(destination);
        try {
            progress.phase("Validating configuration and writing XML...");
            RuntimeLaunch.Result exported = runtime.run(runtime.exportCommand(requestFile, staged, reportFile),
                    directory.resolve("export-stdout.log"), directory.resolve("export-stderr.log"), 120);
            Map<String, Object> exportResult = readReport(reportFile, exported);
            exportResult.put("report_directory", directory.toString());
            boolean valid = Boolean.TRUE.equals(exportResult.get("valid"));
            Map<String, Object> output = new LinkedHashMap<>(Json.object(exportResult.getOrDefault("output", Map.of())));
            output.put("path", runtime.nativePath(destination));
            output.put("published", false);
            exportResult.put("output", output);
            exportResult.put("display_output_path", destination.toString());
            if (valid) {
                try {
                    ConfigurationOutput.publish(staged, destination, () -> seed.verify(project));
                    output.put("published", true);
                    exportResult.put("captured_model_state_verified", true);
                } catch (Exception failure) {
                    exportResult.put("valid", false);
                    List<Object> errors = new ArrayList<>(Json.array(exportResult.getOrDefault("errors", List.of())));
                    errors.add(Map.of("severity", "error", "path", "configuration", "code", "publication_failed",
                            "message", String.valueOf(failure.getMessage())));
                    exportResult.put("errors", errors);
                    try { Files.writeString(reportFile, Json.write(exportResult)); }
                    catch (java.io.IOException reportFailure) { failure.addSuppressed(reportFailure); }
                    throw failure;
                }
            }
            Files.writeString(reportFile, Json.write(exportResult));
            Map<String, Object> sourceNames = new LinkedHashMap<>();
            for (Object value : Json.array(snapshot.inventory().getOrDefault("instances", List.of()))) {
                Map<String, Object> instance = Json.object(value);
                sourceNames.put(Json.string(instance.get("id")), instance.get("name"));
            }
            exportResult.put("source_names", sourceNames);
            return exportResult;
        } finally { Files.deleteIfExists(staged); }
    }

    private static Map<String, Object> readReport(Path file, RuntimeLaunch.Result result) throws Exception {
        if (!Files.isRegularFile(file)) {
            throw new IllegalArgumentException("The configuration tool did not produce its report. Diagnostics: " + result.stderr());
        }
        Map<String, Object> report = Json.object(Json.parse(Files.readString(file)));
        if (!result.successful() && Boolean.TRUE.equals(report.get("valid"))) {
            throw new IllegalArgumentException("The tool failed despite a successful report; inspect " + result.stderr());
        }
        return report;
    }

    private static void showReport(Map<String, Object> report) {
        boolean valid = Boolean.TRUE.equals(report.get("valid"));
        JPanel panel = new JPanel(new BorderLayout(0, 10));
        String status = valid ? "Native configuration checks passed." : "Configuration needs attention.";
        panel.add(new JLabel(status), BorderLayout.NORTH);
        List<Object> rows = Json.array(report.getOrDefault("issues", report.getOrDefault("errors", List.of())));
        Object[][] table = new Object[rows.size()][3];
        for (int index = 0; index < rows.size(); index++) {
            Map<String, Object> issue = Json.object(rows.get(index));
            Object element = issue.getOrDefault("sysml_type", issue.getOrDefault("path", ""));
            Map<String, Object> sourceNames = Json.object(report.getOrDefault("source_names", Map.of()));
            if (sourceNames.containsKey(issue.get("source_id"))) {
                element = sourceNames.get(issue.get("source_id")) + " / " + element;
            }
            table[index] = new Object[]{issue.getOrDefault("severity", "error"),
                    element, issue.getOrDefault("message", "")};
        }
        JTabbedPane details = new JTabbedPane();
        List<Object> libraryRows = Json.array(report.getOrDefault("libraries", List.of()));
        if (!libraryRows.isEmpty()) {
            Object[][] libraries = new Object[libraryRows.size()][4];
            for (int index = 0; index < libraryRows.size(); index++) {
                Map<String, Object> library = Json.object(libraryRows.get(index));
                libraries[index] = new Object[]{library.get("library_id"), library.get("version"),
                        library.get("status"), library.get("semantic_status")};
            }
            details.addTab("Library coverage", new JScrollPane(new JTable(libraries,
                    new Object[]{"Library", "Version", "Contract", "Semantic coverage"})));
        }
        if (table.length > 0) { details.addTab("Issues", new JScrollPane(new JTable(table,
                new Object[]{"Level", "Element / property", "Detail"}))); }
        if (details.getTabCount() > 0) {
            details.setPreferredSize(new Dimension(680, 300));
            panel.add(details, BorderLayout.CENTER);
        }
        Map<String, Object> output = Json.object(report.getOrDefault("output", Map.of()));
        JTextArea detail = new JTextArea(7, 72);
        if (output.containsKey("path")) {
            detail.append((Boolean.FALSE.equals(output.get("published")) ? "Requested XML (not replaced): " : "XML: ")
                    + report.getOrDefault("display_output_path", output.get("path")) + "\n");
        }
        detail.append("Reports: " + report.getOrDefault("report_directory", "See configured working directory"));
        detail.append("\nConfiguration validation does not initialize models or establish scientific/hardware accuracy.");
        if (report.containsKey("instance_exports_verified")) {
            detail.append("\nConcrete instance exports verified by this library audit: " + report.get("instance_exports_verified"));
        }
        detail.setEditable(false); detail.setLineWrap(true); detail.setWrapStyleWord(true);
        detail.setCaretPosition(0);
        JScrollPane reportDetails = new JScrollPane(detail);
        reportDetails.setPreferredSize(new Dimension(680, 150));
        panel.add(reportDetails, details.getTabCount() > 0 ? BorderLayout.SOUTH : BorderLayout.CENTER);
        JOptionPane message = new JOptionPane(panel,
                valid ? JOptionPane.INFORMATION_MESSAGE : JOptionPane.WARNING_MESSAGE);
        JDialog dialog = message.createDialog("Glue configuration");
        dialog.setResizable(true);
        try { dialog.setVisible(true); }
        finally { dialog.dispose(); }
    }

    private static void problem(String message) {
        JOptionPane.showMessageDialog(null, message == null ? "The operation could not complete" : message,
                "Glue configuration", JOptionPane.ERROR_MESSAGE);
    }
}
