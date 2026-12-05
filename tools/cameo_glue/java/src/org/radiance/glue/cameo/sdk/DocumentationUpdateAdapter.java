package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Documentation;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;

import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import org.radiance.glue.cameo.DocumentationUpdatePlan;

/** Changes only existing Documentation bodies through the supported model API. */
public final class DocumentationUpdateAdapter {
    public Map<String, Object> preview(Project project, DocumentationUpdatePlan plan) {
        ModelEdits.requireIdle(project);
        return report(prepare(project, plan), plan, false);
    }

    public Map<String, Object> apply(Project project, DocumentationUpdatePlan plan) {
        Editing editing = ModelEdits.requireIdle(project);
        Prepared preview = prepare(project, plan);
        if (preview.changes() == 0) { return report(preview, plan, false); }
        CompositeCommand previous = editing.getCommandForUndo();
        String commandName = "Glue documentation update " + UUID.randomUUID();
        Prepared[] active = new Prepared[1];
        try {
            editing.execute(commandName, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                for (Resolved row : before.rows()) {
                    if (row.changed()) { row.documentation().setBody(row.update().desiredBody()); }
                }
                verify(project, before, true);
            });
            if (active[0] == null) { throw problem("The editing command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw problem("The documentation edit was not recorded as its own undo command");
            }
            verify(project, active[0], true);
            Map<String, Object> result = report(active[0], plan, true);
            result.put("undo_command", commandName);
            result.put("existing_element_ids_preserved", true);
            result.put("diagram_ids_preserved", true);
            result.put("save_required", true);
            return result;
        } catch (RuntimeException failure) {
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                if (head != null && head != previous && commandName.equals(head.getName())) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw problem("The documentation command has not finished");
                    }
                    editing.undo();
                }
                verify(project, before, false);
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("Documentation update failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect the command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("Documentation update failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Prepared prepare(Project project, DocumentationUpdatePlan plan) {
        Index index = new Index(project);
        List<Resolved> rows = new ArrayList<>();
        for (DocumentationUpdatePlan.Update update : plan.updates()) {
            Element target = index.identified(update.elementId());
            Element candidate = index.identified(update.documentationId());
            if (!(target instanceof Namespace owner) || !update.qualifiedName().equals(owner.getQualifiedName())
                    || !index.primary(owner) || ProjectUtilities.isElementInAttachedProject(owner) || !owner.isEditable()) {
                throw problem("Expected an existing editable primary-project namespace: " + update.qualifiedName());
            }
            if (!(candidate instanceof Documentation documentation) || !documentation.isEditable()
                    || documentation.getOwningNamespace() != owner
                    || documentation.getAnnotatedElement().size() != 1
                    || documentation.getAnnotatedElement().get(0) != owner) {
                throw problem("Expected existing owned Documentation annotating only " + update.qualifiedName());
            }
            rows.add(new Resolved(update, documentation,
                    DocumentationUpdatePlan.inspect(update, documentation.getBody())));
        }
        return new Prepared(List.copyOf(rows), index.signatures(), index.bodies(), diagramIds(project));
    }

    private static void verify(Project project, Prepared before, boolean applied) {
        Index current = new Index(project);
        if (!before.signatures().equals(current.signatures())) {
            throw problem("An existing element's identity, owner or declared name changed during documentation editing");
        }
        if (!before.diagrams().equals(diagramIds(project))) {
            throw problem("The set of diagram identities changed during documentation editing");
        }
        Map<String, String> expected = new LinkedHashMap<>(before.bodies());
        if (applied) {
            for (Resolved row : before.rows()) {
                expected.put(row.update().documentationId(), row.update().desiredBody());
            }
        }
        if (!expected.equals(current.bodies())) { throw problem("The resulting documentation bodies differ from the plan"); }
    }

    private static Set<String> diagramIds(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return Set.copyOf(result);
    }

    private static Map<String, Object> report(Prepared before, DocumentationUpdatePlan plan, boolean applied) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-documentation-update-report-v1");
        result.put("valid", true);
        result.put("description", plan.description());
        result.put("changes", before.rows().stream().map(row -> Map.of("element_id", row.update().elementId(),
                "qualified_name", row.update().qualifiedName(), "documentation_id", row.update().documentationId(),
                "kind", "documentation", "changed", row.changed(), "expected_body", row.update().expectedBody(),
                "desired_body", row.update().desiredBody())).toList());
        result.put("documentation_changed", before.changes());
        result.put("protected_element_count", before.signatures().size());
        result.put("diagram_count", before.diagrams().size());
        result.put("phase", applied ? "applied" : "preview");
        result.put("applied", applied);
        result.put("model_modified", applied && before.changes() != 0);
        result.put("presentation_api_mutations", 0);
        return result;
    }

    private static String identity(Element element) {
        String id = element.getElementId();
        if (id == null || id.isBlank()) { id = element.getLocalID(); }
        if (id == null || id.isBlank()) { throw problem("Element has no semantic identity"); }
        return id;
    }

    private static IllegalArgumentException problem(String message) { return new IllegalArgumentException(message); }

    private record Resolved(DocumentationUpdatePlan.Update update, Documentation documentation, boolean changed) { }
    private record Prepared(List<Resolved> rows, Map<String, String> signatures, Map<String, String> bodies,
                            Set<String> diagrams) {
        int changes() { return (int) rows.stream().filter(Resolved::changed).count(); }
    }

    private static final class Index {
        final Map<String, List<Element>> byId = new LinkedHashMap<>();
        final Set<String> primaryRoots = new LinkedHashSet<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());

        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { primaryRoots.add(identity(root)); }
            for (Namespace root : RootNamespaces.getAllRoots(project)) { collect(root); }
        }

        Element identified(String id) {
            List<Element> found = byId.getOrDefault(id, List.of());
            if (found.size() != 1) { throw problem("Expected one existing element with ID " + id); }
            return found.get(0);
        }

        boolean primary(Element element) {
            Namespace root = RootNamespaces.getRootNamespace(element);
            return root != null && primaryRoots.contains(identity(root));
        }

        Map<String, String> signatures() {
            Map<String, String> result = new LinkedHashMap<>();
            for (List<Element> values : byId.values()) {
                for (Element element : values) {
                    if (!primary(element)) { continue; }
                    String id = identity(element);
                    if (result.containsKey(id)) { throw problem("Ambiguous primary-project semantic identity"); }
                    Element owner = element.getOwner();
                    result.put(id, element.getClassType().getName() + "|" + String.valueOf(element.getDeclaredName())
                            + "|" + (owner == null ? "" : identity(owner)));
                }
            }
            return result;
        }

        Map<String, String> bodies() {
            Map<String, String> result = new LinkedHashMap<>();
            for (List<Element> values : byId.values()) {
                for (Element element : values) {
                    if (primary(element) && element instanceof Documentation documentation) {
                        result.put(identity(documentation), documentation.getBody());
                    }
                }
            }
            return result;
        }

        void collect(Element element) {
            if (!seen.add(element)) { return; }
            byId.computeIfAbsent(identity(element), key -> new ArrayList<>()).add(element);
            for (Element owned : element.getOwnedElement()) { collect(owned); }
            if (element instanceof Namespace namespace) {
                for (Import imported : namespace.getOwnedImport()) {
                    if (imported.getImportedElement() != null) { collect(imported.getImportedElement()); }
                }
                for (Membership member : namespace.getImportedMembership()) {
                    if (member.getMemberElement() != null) { collect(member.getMemberElement()); }
                }
            }
        }
    }
}
