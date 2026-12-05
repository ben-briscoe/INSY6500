package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureTyping;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.Package;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.kerml.model.kerml.Specialization;
import com.dassault_systemes.modeler.sysml.model.sysml.Definition;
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

import org.radiance.glue.cameo.NamespaceRenamePlan;

/** Renames one existing primary library package; never saves, imports or reloads a project. */
public final class NamespaceRenameAdapter {
    public Map<String, Object> preview(Project project, NamespaceRenamePlan plan) {
        requireIdle(project);
        return report(plan, prepare(project, plan), false);
    }

    public Map<String, Object> apply(Project project, NamespaceRenamePlan plan) {
        Editing editing = requireIdle(project);
        Prepared preview = prepare(project, plan);
        if (plan.expectedNamespace().equals(plan.desiredNamespace())) { return report(plan, preview, false); }
        String name = "Glue namespace rename " + UUID.randomUUID();
        CompositeCommand previous = editing.getCommandForUndo();
        Prepared[] active = new Prepared[1];
        try {
            editing.execute(name, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                before.namespace().setDeclaredName(plan.desiredName());
                verify(project, plan, before, true);
            });
            CompositeCommand head = editing.getCommandForUndo();
            if (active[0] == null || head == null || head == previous || !name.equals(head.getName())) {
                throw new IllegalStateException("The rename was not recorded as its own undo command");
            }
            verify(project, plan, active[0], true);
            Map<String, Object> result = report(plan, active[0], true);
            result.put("undo_command", name);
            // Rendering is an independent operation, not a rename postcondition.
            // The host renderer can recurse through unrelated unnamed elements.
            result.put("canonical_export", Map.of("requested", false, "available", false,
                    "reason", "Not requested during namespace editing; semantic identities, names and references are verified directly."));
            result.put("namespace_declaration", Map.of("declared_name", active[0].namespace().getDeclaredName(),
                    "qualified_name", active[0].namespace().getQualifiedName(), "semantic_name_verified", true));
            result.put("save_required", true);
            result.put("saved_namespace_verified", false);
            return result;
        } catch (RuntimeException | StackOverflowError failure) {
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                if (head != null && head != previous && name.equals(head.getName())) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw new IllegalStateException("The rename command has not finished");
                    }
                    editing.undo();
                }
                verify(project, plan, before, false);
            } catch (RuntimeException | StackOverflowError rollback) {
                if (failure != rollback) { failure.addSuppressed(rollback); }
                throw new IllegalStateException("Namespace rename failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect the command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("Namespace rename failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Prepared prepare(Project project, NamespaceRenamePlan plan) {
        Index index = new Index(project);
        List<Element> matches = index.byName.getOrDefault(plan.expectedNamespace(), List.of());
        if (matches.size() != 1 || !(matches.get(0) instanceof Package namespace)
                || !index.primary.containsKey(identity(namespace)) || !namespace.isEditable()
                || ProjectUtilities.isElementInAttachedProject(namespace)) {
            throw new IllegalArgumentException("Expected one editable primary package named " + plan.expectedNamespace());
        }
        plan.inspect(project.getPrimaryProject().getProjectID(), namespace.getQualifiedName(), identity(namespace),
                directDefinitions(namespace));
        for (Element other : index.byName.getOrDefault(plan.desiredNamespace(), List.of())) {
            if (other != namespace) { throw new IllegalArgumentException("The desired namespace is already in use"); }
        }
        Map<String, Signature> signatures = new LinkedHashMap<>();
        for (Element element : index.primary.values()) { signatures.put(identity(element), signature(element)); }
        return new Prepared(namespace, Map.copyOf(signatures), references(index), Set.copyOf(index.roots), diagramIds(project));
    }

    private static void verify(Project project, NamespaceRenamePlan plan, Prepared before, boolean applied) {
        Index index = new Index(project);
        if (!plan.projectId().equals(project.getPrimaryProject().getProjectID()) || !before.roots().equals(index.roots)) {
            throw new IllegalStateException("The project or its root identities changed during the rename");
        }
        for (Map.Entry<String, Signature> entry : before.elements().entrySet()) {
            Element element = index.primary.get(entry.getKey());
            Signature expected = entry.getValue();
            if (applied && entry.getKey().equals(identity(before.namespace()))) {
                expected = new Signature(expected.kind(), plan.desiredName(), expected.ownerId());
            }
            if (element == null || !expected.equals(signature(element))) {
                throw new IllegalStateException("An existing element's identity, declared name or owner changed: " + entry.getKey());
            }
        }
        if (!before.references().equals(references(index)) || !before.diagrams().equals(diagramIds(project))) {
            throw new IllegalStateException("Existing reference targets or diagram identities changed during the rename");
        }
        Element current = index.primary.get(identity(before.namespace()));
        String expectedName = applied ? plan.desiredNamespace() : plan.expectedNamespace();
        if (!(current instanceof Package namespace) || !expectedName.equals(namespace.getQualifiedName())) {
            throw new IllegalStateException("The package identity or qualified name differs after the rename");
        }
        Map<String, String> definitions = new LinkedHashMap<>();
        plan.expectedDirectDefinitionIds().forEach((oldName, id) ->
                definitions.put(applied ? plan.renamedDefinition(oldName) : oldName, id));
        if (!definitions.equals(directDefinitions(namespace))) {
            throw new IllegalStateException("The direct definitions lost identity or have incorrect qualified names");
        }
    }

    private static Map<String, String> directDefinitions(Package namespace) {
        Map<String, String> result = new LinkedHashMap<>();
        for (Element member : namespace.getOwnedMember()) {
            if (!(member instanceof Definition)) { continue; }
            if (member.getOwningNamespace() != namespace || member.getQualifiedName() == null
                    || result.put(member.getQualifiedName(), identity(member)) != null) {
                throw new IllegalArgumentException("Direct library definition ownership or name is ambiguous");
            }
        }
        return result;
    }

    private static Map<String, String> references(Index index) {
        Map<String, String> result = new LinkedHashMap<>();
        for (Element element : index.primary.values()) {
            String id = identity(element);
            if (element instanceof Specialization link) { result.put(id + ":general", nullableId(link.getGeneral())); }
            if (element instanceof FeatureTyping link) {
                result.put(id + ":type", nullableId(link.getType()));
                result.put(id + ":typed_feature", nullableId(link.getTypedFeature()));
            }
            if (element instanceof Membership link) { result.put(id + ":member", nullableId(link.getMemberElement())); }
            if (element instanceof Import link) { result.put(id + ":imported", nullableId(link.getImportedElement())); }
        }
        return Map.copyOf(result);
    }

    private static Map<String, Object> report(NamespaceRenamePlan plan, Prepared before, boolean applied) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-namespace-rename-report-v1");
        result.put("valid", true);
        result.put("description", plan.description());
        result.put("phase", applied ? "applied" : "preview");
        result.put("project_id", plan.projectId());
        result.put("namespace_element_id", identity(before.namespace()));
        result.put("expected_namespace", plan.expectedNamespace());
        result.put("desired_namespace", plan.desiredNamespace());
        result.put("direct_definitions_guarded", plan.expectedDirectDefinitionIds().size());
        result.put("protected_element_count", before.elements().size());
        result.put("protected_reference_count", before.references().size());
        result.put("reference_scope", "persisted primary-owned membership/import/specialization/typing targets; implied relationships excluded");
        result.put("diagram_count", before.diagrams().size());
        result.put("changes", List.of(Map.of("qualified_name", plan.expectedNamespace(),
                "desired_qualified_name", plan.desiredNamespace(), "changed", !plan.expectedNamespace().equals(plan.desiredNamespace()))));
        result.put("applied", applied);
        result.put("model_modified", applied);
        result.put("presentation_api_mutations", 0);
        return result;
    }

    private static Editing requireIdle(Project project) {
        return ModelEdits.requireIdle(project);
    }

    private static Signature signature(Element element) {
        Element owner = element instanceof Relationship relationship
                ? relationship.getOwningRelatedElement() : element.getOwner();
        return new Signature(element.getClassType().getName(), element.getDeclaredName(), nullableId(owner));
    }
    private static String nullableId(Element element) { return element == null ? "" : identity(element); }
    private static String identity(Element element) {
        String id = element.getElementId();
        if (id == null || id.isBlank()) { id = element.getLocalID(); }
        if (id == null || id.isBlank()) { throw new IllegalArgumentException("Element has no semantic identity"); }
        return id;
    }
    private static Set<String> diagramIds(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return Set.copyOf(result);
    }

    private record Signature(String kind, String declaredName, String ownerId) { }
    private record Prepared(Package namespace, Map<String, Signature> elements, Map<String, String> references,
                            Set<String> roots, Set<String> diagrams) { }

    private static final class Index {
        final Map<String, List<Element>> byName = new LinkedHashMap<>();
        final Map<String, Element> primary = new LinkedHashMap<>();
        final Set<String> roots = new LinkedHashSet<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { roots.add(identity(root)); }
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { collect(root, true); }
            for (Namespace root : RootNamespaces.getAllRoots(project)) { collect(root, false); }
        }
        void collect(Element element, boolean primaryOwned) {
            // Implied relationships belong to the derived semantic graph, not
            // saved containment. Do not expand their compiled descendants.
            if (element instanceof Relationship relationship && relationship.isImplied()) { return; }
            if (!seen.add(element)) { return; }
            if (element instanceof Namespace && element.getQualifiedName() != null) {
                byName.computeIfAbsent(element.getQualifiedName(), ignored -> new ArrayList<>()).add(element);
            }
            if (primaryOwned && primary.put(identity(element), element) != null) {
                throw new IllegalArgumentException("Ambiguous primary element identity");
            }
            // ownedElement is derived from ownedRelatedElement and omits the
            // relationship objects. Walk actual containment to protect links.
            for (var relationship : element.getOwnedRelationship()) {
                if (!relationship.isImplied()) { collect(relationship, primaryOwned); }
            }
            if (element instanceof Relationship relationship) {
                for (Element child : relationship.getOwnedRelatedElement()) { collect(child, primaryOwned); }
            }
        }
    }
}
