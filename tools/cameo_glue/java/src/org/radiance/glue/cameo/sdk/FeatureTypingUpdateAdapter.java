package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureTyping;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.kerml.model.kerml.Type;
import com.dassault_systemes.modeler.sysml.model.sysml.PartDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.PartUsage;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;

import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

import org.radiance.glue.cameo.FeatureTypingUpdatePlan;

/** Retargets one existing explicit typing per owned ref part; does not recreate any element. */
public final class FeatureTypingUpdateAdapter {

    public Map<String, Object> preview(Project project, FeatureTypingUpdatePlan plan) {
        requireIdle(project);
        return report(prepare(project, plan), plan, false);
    }

    public Map<String, Object> apply(Project project, FeatureTypingUpdatePlan plan) {
        Editing editing = requireIdle(project);
        Prepared preview = prepare(project, plan);
        if (preview.changes() == 0) { return report(preview, plan, false); }
        String commandName = "Glue reference type update " + UUID.randomUUID();
        String restoreName = commandName + " - preserve reference names";
        CompositeCommand previous = editing.getCommandForUndo();
        Prepared[] active = new Prepared[1];
        List<Map<String, Object>> restoredNames = new ArrayList<>();
        try {
            editing.execute(commandName, () -> {
                Prepared current = prepare(project, plan);
                active[0] = current;
                for (Resolved row : current.rows()) {
                    if (!row.changed()) { continue; }
                    ProtectedElement original = signature(row.feature());
                    row.typing().setType(row.desired());
                    String afterName = row.feature().getDeclaredName();
                    if (!Objects.equals(original.declaredName(), afterName)) {
                        // Retyping may invoke host naming behavior. This operation changes
                        // only the type, so retain the exact persisted name (including null).
                        row.feature().setDeclaredName(original.declaredName());
                        Map<String, Object> restored = new LinkedHashMap<>();
                        restored.put("element_id", row.update().elementId());
                        restored.put("qualified_name", row.update().qualifiedName());
                        restored.put("declared_name_before", original.declaredName());
                        restored.put("declared_name_after_retyping", afterName);
                        restoredNames.add(restored);
                    }
                    requireUnchanged(row.update().elementId(), original, signature(row.feature()),
                            row.update().qualifiedName());
                }
            });
            Prepared changed = active[0];
            if (changed == null) { throw new IllegalStateException("The editing command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw new IllegalStateException("The update was not recorded as its own undo command");
            }
            List<Resolved> renamed = new ArrayList<>();
            for (Resolved row : changed.rows()) {
                ProtectedElement original = changed.protectedElements().get(row.update().elementId());
                ProtectedElement now = signature(row.feature());
                if (!original.kind().equals(now.kind()) || !original.ownerId().equals(now.ownerId())) {
                    requireUnchanged(row.update().elementId(), original, now, row.update().qualifiedName());
                }
                if (!Objects.equals(original.declaredName(), now.declaredName())) { renamed.add(row); }
            }
            if (!renamed.isEmpty()) {
                // The host can rename a default-looking feature when it completes the
                // type command. Restore those names after that callback has finished.
                editing.execute(restoreName, () -> {
                    for (Resolved row : renamed) {
                        String original = changed.protectedElements().get(row.update().elementId()).declaredName();
                        Map<String, Object> restored = new LinkedHashMap<>();
                        restored.put("element_id", row.update().elementId());
                        restored.put("qualified_name", row.update().qualifiedName());
                        restored.put("declared_name_before", original);
                        restored.put("declared_name_after_retyping", row.feature().getDeclaredName());
                        restored.put("restored_after_type_command", true);
                        row.feature().setDeclaredName(original);
                        restoredNames.add(restored);
                    }
                });
                CompositeCommand restored = editing.getCommandForUndo();
                if (restored == null || restored == committed || !restoreName.equals(restored.getName())) {
                    throw new IllegalStateException("Name preservation was not recorded as its own undo command");
                }
                verifyState(project, changed, true);
                // Both commands are complete and are the only commands added by this
                // action. The supported history API makes them one Undo operation.
                editing.compactHistoryUntil(committed);
                CompositeCommand merged = editing.getCommandForUndo();
                if (merged == null || merged == previous || !merged.wasExecuted()) {
                    throw new IllegalStateException("The reference update could not be grouped for Undo");
                }
                merged.setName(commandName);
            }
            // Check the complete graph after the host has completed the command.
            // If any protected value differs, undo only this command and verify rollback.
            verifyState(project, changed, true);
            Map<String, Object> result = report(changed, plan, true);
            result.put("undo_command", commandName);
            result.put("existing_element_ids_preserved", true);
            result.put("typing_relationship_ids_preserved", true);
            result.put("diagram_ids_preserved", true);
            result.put("host_name_changes_restored", restoredNames);
            result.put("save_required", true);
            return result;
        } catch (RuntimeException failure) {
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                int undone = 0;
                while (head != null && head != previous
                        && (commandName.equals(head.getName()) || restoreName.equals(head.getName())) && undone < 2) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw new IllegalStateException("The update command has not finished");
                    }
                    editing.undo();
                    undone++;
                    head = editing.getCommandForUndo();
                }
                if (head != previous) {
                    throw new IllegalStateException("The command history did not return to the previous user command");
                }
                verifyState(project, before, false);
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("The reference update failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect the command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("The reference update failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Editing requireIdle(Project project) {
        return ModelEdits.requireIdle(project);
    }

    private static Prepared prepare(Project project, FeatureTypingUpdatePlan plan) {
        Index index = new Index(project);
        List<Resolved> rows = new ArrayList<>();
        for (FeatureTypingUpdatePlan.Update update : plan.updates()) {
            PartUsage feature = index.reference(update.elementId());
            PartDefinition owner = index.definition(update.ownerElementId());
            if (!index.primary(feature) || !index.primary(owner)
                    || ProjectUtilities.isElementInAttachedProject(feature)
                    || ProjectUtilities.isElementInAttachedProject(owner)
                    || !feature.isEditable() || !owner.isEditable()) {
                throw new IllegalArgumentException("The reference and its owner must be editable in the open project: "
                        + update.qualifiedName());
            }
            FeatureTyping typing = declared(feature, owner);
            FeatureTypingUpdatePlan.State state = state(feature, owner, typing);
            boolean changed = FeatureTypingUpdatePlan.inspect(update, state);
            List<PartDefinition> desired = index.byName.getOrDefault(update.desiredType(), List.of());
            if (desired.size() != 1) {
                throw new IllegalArgumentException("Expected one resolved part-definition type: " + update.desiredType());
            }
            rows.add(new Resolved(update, feature, owner, typing, desired.get(0), changed));
        }
        return new Prepared(List.copyOf(rows), protectedElements(index), diagramIds(project));
    }

    private static FeatureTyping declared(PartUsage feature, PartDefinition owner) {
        if (!feature.isReference() || feature.getOwningDefinition() != owner || feature.getOwningType() != owner) {
            throw new IllegalArgumentException("The target must be an owned reference part of the expected definition: "
                    + feature.getQualifiedName());
        }
        List<FeatureTyping> explicit = feature.getOwnedTyping().stream().filter(link -> !link.isImplied()).toList();
        if (explicit.size() != 1) {
            throw new IllegalArgumentException("Expected exactly one explicit owned typing: " + feature.getQualifiedName());
        }
        FeatureTyping result = explicit.get(0);
        if (result.getTypedFeature() != feature || result.getOwningFeature() != feature
                || result.getOwningRelatedElement() != feature || !result.isEditable()
                || !(result.getType() instanceof PartDefinition)) {
            throw new IllegalArgumentException("The declared typing must be editable and owned by the reference part: "
                    + feature.getQualifiedName());
        }
        return result;
    }

    private static FeatureTypingUpdatePlan.State state(PartUsage feature, PartDefinition owner, FeatureTyping typing) {
        return new FeatureTypingUpdatePlan.State(identity(feature), feature.getQualifiedName(), identity(owner),
                owner.getQualifiedName(), identity(typing), qualified(typing.getType()));
    }

    private static void verifyState(Project project, Prepared before, boolean applied) {
        Index index = new Index(project);
        Map<String, ProtectedElement> current = protectedElements(index);
        for (Map.Entry<String, ProtectedElement> entry : before.protectedElements().entrySet()) {
            List<Element> elements = index.byId.getOrDefault(entry.getKey(), List.of());
            String name = elements.size() == 1 ? elements.get(0).getQualifiedName() : null;
            requireUnchanged(entry.getKey(), entry.getValue(), current.get(entry.getKey()), name);
        }
        if (!before.diagrams().equals(diagramIds(project))) {
            throw new IllegalStateException("The set of diagram identities changed during the reference update");
        }
        for (Resolved row : before.rows()) {
            PartUsage feature = index.reference(row.update().elementId());
            PartDefinition owner = index.definition(row.update().ownerElementId());
            FeatureTyping link = declared(feature, owner);
            FeatureTypingUpdatePlan.State now = state(feature, owner, link);
            FeatureTypingUpdatePlan.Update expected = applied
                    ? new FeatureTypingUpdatePlan.Update(row.update().elementId(), row.update().qualifiedName(),
                            row.update().ownerElementId(), row.update().ownerQualifiedName(), row.update().typingElementId(),
                            row.update().desiredType(), row.update().desiredType())
                    : row.update();
            FeatureTypingUpdatePlan.inspect(expected, now);
        }
    }

    private static ProtectedElement signature(Element element) {
        Element owner = element.getOwner();
        return new ProtectedElement(element.getClassType().getName(), element.getDeclaredName(),
                owner == null ? "" : identity(owner));
    }

    private static void requireUnchanged(String id, ProtectedElement expected, ProtectedElement actual, String name) {
        if (expected.equals(actual)) { return; }
        throw new IllegalStateException("An existing element changed during the reference type update: "
                + (name == null ? id : name + " [" + id + "]")
                + "\nExpected: " + expected + "\nObserved: " + (actual == null ? "element missing" : actual));
    }

    private static Map<String, ProtectedElement> protectedElements(Index index) {
        Map<String, ProtectedElement> result = new LinkedHashMap<>();
        for (List<Element> values : index.byId.values()) {
            for (Element element : values) {
                if (element instanceof Relationship || !index.primary(element)) { continue; }
                result.put(identity(element), signature(element));
            }
        }
        return result;
    }

    private static Set<String> diagramIds(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return Set.copyOf(result);
    }

    private static Map<String, Object> report(Prepared prepared, FeatureTypingUpdatePlan plan, boolean applied) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-feature-typing-update-report-v1");
        result.put("valid", true);
        result.put("description", plan.description());
        result.put("features_changed", prepared.changes());
        result.put("protected_element_count", prepared.protectedElements().size());
        result.put("diagram_count", prepared.diagrams().size());
        result.put("changes", prepared.rows().stream().map(row -> row.update().report()).toList());
        result.put("phase", applied ? "applied" : "preview");
        result.put("applied", applied);
        result.put("model_modified", applied && prepared.changes() != 0);
        result.put("presentation_api_mutations", 0);
        return result;
    }

    private static String identity(Element element) {
        String id = element.getElementId();
        if (id == null || id.isBlank()) { id = element.getLocalID(); }
        if (id == null || id.isBlank()) { throw new IllegalArgumentException("Element has no semantic identity"); }
        return id;
    }

    private static String qualified(Type type) {
        if (type == null || type.getQualifiedName() == null || type.getQualifiedName().isBlank()) {
            throw new IllegalArgumentException("A reference type is unresolved or has no qualified name");
        }
        return type.getQualifiedName();
    }

    private record Resolved(FeatureTypingUpdatePlan.Update update, PartUsage feature, PartDefinition owner,
                            FeatureTyping typing, PartDefinition desired, boolean changed) { }

    private record ProtectedElement(String kind, String declaredName, String ownerId) { }

    private record Prepared(List<Resolved> rows, Map<String, ProtectedElement> protectedElements, Set<String> diagrams) {
        int changes() { return (int) rows.stream().filter(Resolved::changed).count(); }
    }

    private static final class Index {
        final Map<String, List<Element>> byId = new LinkedHashMap<>();
        final Map<String, List<PartDefinition>> byName = new LinkedHashMap<>();
        final Set<String> primaryRoots = new LinkedHashSet<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());

        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { primaryRoots.add(identity(root)); }
            for (Namespace root : RootNamespaces.getAllRoots(project)) { collect(root); }
        }

        PartUsage reference(String id) {
            List<Element> found = byId.getOrDefault(id, List.of());
            if (found.size() != 1 || !(found.get(0) instanceof PartUsage feature)) {
                throw new IllegalArgumentException("Expected one existing reference part with ID " + id);
            }
            return feature;
        }

        PartDefinition definition(String id) {
            List<Element> found = byId.getOrDefault(id, List.of());
            if (found.size() != 1 || !(found.get(0) instanceof PartDefinition definition)) {
                throw new IllegalArgumentException("Expected one existing part definition with ID " + id);
            }
            return definition;
        }

        boolean primary(Element element) {
            Namespace root = RootNamespaces.getRootNamespace(element);
            return root != null && primaryRoots.contains(identity(root));
        }

        void collect(Element element) {
            if (!seen.add(element)) { return; }
            byId.computeIfAbsent(identity(element), key -> new ArrayList<>()).add(element);
            if (element instanceof PartDefinition definition && element.getQualifiedName() != null) {
                byName.computeIfAbsent(element.getQualifiedName(), key -> new ArrayList<>()).add(definition);
            }
            for (Element owned : element.getOwnedElement()) { collect(owned); }
            if (element instanceof Namespace namespace) {
                for (Import imported : namespace.getOwnedImport()) {
                    if (imported.getImportedElement() != null) { collect(imported.getImportedElement()); }
                }
                for (Membership membership : namespace.getImportedMembership()) {
                    if (membership.getMemberElement() != null) { collect(membership.getMemberElement()); }
                }
            }
        }
    }
}
