package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Classifier;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.kerml.model.kerml.Specialization;
import com.dassault_systemes.modeler.kerml.model.kerml.Subclassification;
import com.dassault_systemes.modeler.sysml.model.ElementsFactory;
import com.dassault_systemes.modeler.sysml.model.sysml.PartDefinition;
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

import org.radiance.glue.cameo.DefinitionUpdatePlan;

/** Guarded edits through the documented Refresh1 model API; never edits presentations. */
public final class DefinitionUpdateAdapter {

    public Map<String, Object> preview(Project project, DefinitionUpdatePlan plan) {
        requireIdle(project);
        return report(prepare(project, plan), plan, false);
    }

    public Map<String, Object> apply(Project project, DefinitionUpdatePlan plan) {
        Editing editing = requireIdle(project);
        Prepared preview = prepare(project, plan);
        if (preview.changes() == 0) { return report(preview, plan, false); }
        String commandName = "Glue definition update " + UUID.randomUUID();
        CompositeCommand previous = editing.getCommandForUndo();
        Prepared[] active = new Prepared[1];
        try {
            editing.execute(commandName, () -> {
                // Resolve again inside the command before the first write.
                // A used-project refresh must not leave stale object targets.
                Prepared current = prepare(project, plan);
                active[0] = current;
                ElementsFactory factory = ElementsFactory.get(project);
                for (Resolved row : current.rows()) { update(factory, row); }
                verifyApplied(project, current);
            });
            Prepared changed = active[0];
            if (changed == null) { throw new IllegalStateException("The editing command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw new IllegalStateException("The update was not recorded as its own undo command");
            }
            verifyApplied(project, changed);
            Map<String, Object> result = report(changed, plan, true);
            result.put("undo_command", commandName);
            result.put("existing_element_ids_preserved", true);
            result.put("diagram_ids_preserved", true);
            result.put("save_required", true);
            return result;
        } catch (RuntimeException failure) {
            // Editing documents cancellation for a vendor exception that is
            // not public API. Use documented undo only for our own new command.
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                if (head != null && head != previous && commandName.equals(head.getName())) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw new IllegalStateException("The update command has not finished");
                    }
                    editing.undo();
                }
                verifyRestored(project, before);
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("The update failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect the command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("The update failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Editing requireIdle(Project project) {
        return ModelEdits.requireIdle(project);
    }

    private static Prepared prepare(Project project, DefinitionUpdatePlan plan) {
        Index index = new Index(project);
        List<Resolved> rows = new ArrayList<>();
        for (DefinitionUpdatePlan.Update update : plan.updates()) {
            List<Element> found = index.byId.getOrDefault(update.elementId(), List.of());
            if (found.size() != 1 || !(found.get(0) instanceof PartDefinition definition)) {
                throw new IllegalArgumentException("Expected one existing part definition with ID " + update.elementId());
            }
            if (!update.qualifiedName().equals(definition.getQualifiedName())) {
                throw new IllegalArgumentException("Definition name differs for ID " + update.elementId()
                        + "; expected " + update.qualifiedName() + ", found " + definition.getQualifiedName());
            }
            if (!index.primary(definition) || ProjectUtilities.isElementInAttachedProject(definition)
                    || !definition.isEditable()) {
                throw new IllegalArgumentException("The update target is not an editable definition of the open project: "
                        + update.qualifiedName());
            }
            List<Classifier> desired = new ArrayList<>();
            for (String name : update.desiredBases()) {
                List<Classifier> matches = index.byName.getOrDefault(name, List.of());
                if (matches.size() != 1) {
                    throw new IllegalArgumentException("Expected one resolved base definition: " + name);
                }
                desired.add(matches.get(0));
            }
            List<Subclassification> declared = declared(definition);
            DefinitionUpdatePlan.Change change = DefinitionUpdatePlan.inspect(update, bases(definition),
                    declared.stream().map(link -> qualified(link.getSuperclassifier())).toList(), definition.isAbstract());
            rows.add(new Resolved(update, definition, List.copyOf(desired), declared,
                    declared.stream().map(DefinitionUpdateAdapter::identity).toList(), definition.isAbstract(), change));
        }
        return new Prepared(List.copyOf(rows), protectedElements(index), diagramIds(project));
    }

    private static List<String> bases(PartDefinition definition) {
        List<String> result = new ArrayList<>();
        for (Specialization link : definition.getOwnedSpecialization()) { result.add(qualified(link.getGeneral())); }
        return List.copyOf(result);
    }

    private static List<Subclassification> declared(PartDefinition definition) {
        List<Subclassification> result = new ArrayList<>();
        for (Specialization link : definition.getOwnedSpecialization()) {
            if (link.isImplied()) { continue; }
            if (!(link instanceof Subclassification subclassification)
                    || subclassification.getSubclassifier() != definition
                    || subclassification.getOwningRelatedElement() != definition || !link.isEditable()) {
                throw new IllegalArgumentException("An explicit specialization is not an editable owned subclassification: "
                        + definition.getQualifiedName());
            }
            qualified(subclassification.getSuperclassifier());
            result.add(subclassification);
        }
        return List.copyOf(result);
    }

    private static void update(ElementsFactory factory, Resolved row) {
        if (!row.change().changed()) { return; }
        int overlap = Math.min(row.declared().size(), row.desired().size());
        for (int index = 0; index < overlap; index++) {
            Subclassification link = row.declared().get(index);
            if (link.getSuperclassifier() != row.desired().get(index)) {
                link.setSuperclassifier(row.desired().get(index));
            }
        }
        for (int index = overlap; index < row.desired().size(); index++) {
            Subclassification link = factory.createSubclassification();
            link.setSubclassifier(row.definition());
            link.setSuperclassifier(row.desired().get(index));
            link.setOwningRelatedElement(row.definition());
        }
        for (int index = row.declared().size() - 1; index >= overlap; index--) {
            row.declared().get(index).dispose();
        }
        if (row.update().desiredAbstract() != null
                && row.definition().isAbstract() != row.update().desiredAbstract()) {
            row.definition().setIsAbstract(row.update().desiredAbstract());
        }
    }

    private static void verifyApplied(Project project, Prepared before) {
        verifyProtected(project, before);
        for (Resolved row : before.rows()) {
            List<Subclassification> now = declared(row.definition());
            List<String> names = now.stream().map(link -> qualified(link.getSuperclassifier())).toList();
            if (!names.equals(row.update().desiredBases())) {
                throw new IllegalStateException("The resulting declared bases differ for " + row.update().qualifiedName());
            }
            boolean expectedAbstract = row.update().desiredAbstract() == null
                    ? row.originalAbstract() : row.update().desiredAbstract();
            if (row.definition().isAbstract() != expectedAbstract) {
                throw new IllegalStateException("The resulting abstract flag differs for " + row.update().qualifiedName());
            }
            int overlap = Math.min(row.declared().size(), row.desired().size());
            for (int index = 0; index < overlap; index++) {
                if (!row.declaredIds().get(index).equals(identity(now.get(index)))) {
                    throw new IllegalStateException("An existing base relationship was replaced unexpectedly");
                }
            }
        }
    }

    private static void verifyRestored(Project project, Prepared before) {
        verifyProtected(project, before);
        Index index = new Index(project);
        for (Resolved row : before.rows()) {
            List<Element> matches = index.byId.getOrDefault(row.update().elementId(), List.of());
            if (matches.size() != 1 || !(matches.get(0) instanceof PartDefinition restoredDefinition)
                    || !row.update().qualifiedName().equals(restoredDefinition.getQualifiedName())) {
                throw new IllegalStateException("Original definition identity was not restored");
            }
            if (!row.update().expectedBases().equals(bases(restoredDefinition))) {
                throw new IllegalStateException("Original bases were not restored for " + row.update().qualifiedName());
            }
            if (restoredDefinition.isAbstract() != row.originalAbstract()) {
                throw new IllegalStateException("Original abstract flag was not restored for " + row.update().qualifiedName());
            }
            List<String> restored = declared(restoredDefinition).stream().map(DefinitionUpdateAdapter::identity).toList();
            if (!row.declaredIds().equals(restored)) {
                throw new IllegalStateException("Original base relationship IDs were not restored");
            }
        }
    }

    private static void verifyProtected(Project project, Prepared before) {
        Map<String, String> current = protectedElements(new Index(project));
        for (Map.Entry<String, String> entry : before.protectedElements().entrySet()) {
            if (!entry.getValue().equals(current.get(entry.getKey()))) {
                throw new IllegalStateException("An existing element's identity, owner or declared name changed: " + entry.getKey());
            }
        }
        if (!before.diagrams().equals(diagramIds(project))) {
            throw new IllegalStateException("The set of diagram identities changed during the definition update");
        }
    }

    private static Map<String, String> protectedElements(Index index) {
        Map<String, String> result = new LinkedHashMap<>();
        for (List<Element> values : index.byId.values()) {
            for (Element element : values) {
                if (element instanceof Relationship || !index.primary(element)) { continue; }
                Element owner = element.getOwner();
                result.put(identity(element), element.getClassType().getName() + "|"
                        + String.valueOf(element.getDeclaredName()) + "|" + (owner == null ? "" : identity(owner)));
            }
        }
        return result;
    }

    private static Set<String> diagramIds(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return Set.copyOf(result);
    }

    private static Map<String, Object> report(Prepared prepared, DefinitionUpdatePlan plan, boolean applied) {
        List<Map<String, Object>> updates = new ArrayList<>();
        for (Resolved row : prepared.rows()) {
            Map<String, Object> entry = new LinkedHashMap<>(row.change().report());
            entry.put("element_id", row.update().elementId());
            entry.put("qualified_name", row.update().qualifiedName());
            updates.add(entry);
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-definition-update-report-v1");
        result.put("valid", true);
        result.put("description", plan.description());
        result.put("definitions_changed", prepared.changes());
        result.put("protected_element_count", prepared.protectedElements().size());
        result.put("diagram_count", prepared.diagrams().size());
        result.put("changes", updates);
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

    private static String qualified(com.dassault_systemes.modeler.kerml.model.kerml.Type type) {
        if (type == null || type.getQualifiedName() == null || type.getQualifiedName().isBlank()) {
            throw new IllegalArgumentException("A base type is unresolved or has no qualified name");
        }
        return type.getQualifiedName();
    }

    private record Resolved(DefinitionUpdatePlan.Update update, PartDefinition definition,
                            List<Classifier> desired, List<Subclassification> declared,
                            List<String> declaredIds, boolean originalAbstract,
                            DefinitionUpdatePlan.Change change) { }

    private record Prepared(List<Resolved> rows, Map<String, String> protectedElements, Set<String> diagrams) {
        int changes() { return (int) rows.stream().filter(row -> row.change().changed()).count(); }
    }

    private static final class Index {
        final Map<String, List<Element>> byId = new LinkedHashMap<>();
        final Map<String, List<Classifier>> byName = new LinkedHashMap<>();
        final Set<String> primaryRoots = new LinkedHashSet<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());

        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { primaryRoots.add(identity(root)); }
            for (Namespace root : RootNamespaces.getAllRoots(project)) { collect(root); }
        }

        boolean primary(Element element) {
            Namespace root = RootNamespaces.getRootNamespace(element);
            return root != null && primaryRoots.contains(identity(root));
        }

        void collect(Element element) {
            if (!seen.add(element)) { return; }
            byId.computeIfAbsent(identity(element), key -> new ArrayList<>()).add(element);
            if (element instanceof Classifier classifier && element.getQualifiedName() != null) {
                byName.computeIfAbsent(element.getQualifiedName(), key -> new ArrayList<>()).add(classifier);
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
