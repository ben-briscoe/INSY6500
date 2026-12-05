package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.OwningMembership;
import com.dassault_systemes.modeler.kerml.model.kerml.Package;
import com.dassault_systemes.modeler.magic.sysml.textual.SysMLTextualNotationService;
import com.dassault_systemes.modeler.sysml.model.sysml.ActionUsage;
import com.dassault_systemes.modeler.sysml.model.sysml.AttributeUsage;
import com.dassault_systemes.modeler.sysml.model.sysml.ItemDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.PartDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.PartUsage;
import com.dassault_systemes.modeler.sysml.model.sysml.Usage;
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

import org.radiance.glue.cameo.CatalogAdditionPlan;

/** Uses Cameo's native textual importer, then moves only newly imported declarations. */
public final class CatalogAdditionAdapter {
    public Map<String, Object> preview(Project project, CatalogAdditionPlan plan) {
        requireIdle(project);
        return report(plan, prepare(project, plan), false, List.of());
    }

    public Map<String, Object> apply(Project project, CatalogAdditionPlan plan) {
        Editing editing = requireIdle(project);
        Prepared preview = prepare(project, plan);
        String commandName = "Glue catalog addition " + UUID.randomUUID();
        CompositeCommand previous = editing.getCommandForUndo();
        Prepared[] active = new Prepared[1];
        List<Added> added = new ArrayList<>();
        try {
            editing.execute(commandName, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                // This is the documented vendor parser/importer, not a textual merge.
                SysMLTextualNotationService.importTextual(project, plan.sysmlText());
                Index imported = new Index(project);
                verifyPreserved(project, before, imported);
                List<Namespace> newRoots = imported.roots.values().stream()
                        .filter(root -> !before.roots().contains(identity(root))).toList();
                if (newRoots.size() != 1) { throw problem("Native import must create exactly one new root namespace"); }
                Namespace importedRoot = newRoots.get(0);
                Package staging = imported.namedPackage(plan.stagingPackage());
                if (RootNamespaces.getRootNamespace(staging) != importedRoot
                        || importedRoot.getOwnedMember().size() != 1
                        || importedRoot.getOwnedMember().get(0) != staging) {
                    throw problem("The native import did not produce only the expected staging package");
                }
                List<Move> moves = resolveMoves(plan, before, imported, staging);
                for (Move move : moves) {
                    OwningMembership membership = move.element().getOwningMembership();
                    added.add(new Added(identity(move.element()), identity(membership), move.finalName(),
                            ownedIds(move.element()), move.kind(), identity(move.target())));
                    membership.setMembershipOwningNamespace(move.target());
                }
                for (CatalogAdditionPlan.Group group : plan.groups()) {
                    if (!imported.namedNamespace(group.sourceNamespace()).getOwnedMember().isEmpty()) {
                        throw problem("A staging group still owns declarations after relocation");
                    }
                }
                importedRoot.dispose();
                verifyAdded(project, before, added, plan.stagingPackage());
            });
            Prepared before = active[0];
            if (before == null) { throw problem("The editing command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw problem("The native import and relocation were not recorded as one undo command");
            }
            verifyAdded(project, before, added, plan.stagingPackage());
            Map<String, Object> result = report(plan, before, true, added);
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
                        throw problem("The native import command has not finished");
                    }
                    editing.undo();
                }
                Index restored = new Index(project);
                verifyPreserved(project, before, restored);
                if (!restored.roots.keySet().equals(before.roots())
                        || !restored.signatures().keySet().equals(before.elements().keySet())) {
                    throw problem("The original root and element sets were not restored");
                }
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("Catalog addition failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect the command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("Catalog addition failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Prepared prepare(Project project, CatalogAdditionPlan plan) {
        Index index = new Index(project);
        if (index.roots.isEmpty()) { throw problem("The open project has no native SysML root namespace"); }
        if (index.byName.containsKey(plan.stagingPackage())) { throw problem("The staging package name is already in use"); }
        Map<String, Namespace> targets = new LinkedHashMap<>();
        for (CatalogAdditionPlan.Group group : plan.groups()) {
            Element candidate = index.identified(group.targetElementId());
            if (!(candidate instanceof Namespace target) || !containerMatches(group, target)
                    || !group.targetQualifiedName().equals(target.getQualifiedName())
                    || !index.primary(target) || ProjectUtilities.isElementInAttachedProject(target) || !target.isEditable()) {
                throw problem("Expected an existing editable target " + (group.features() ? "part definition: " : "package: ")
                        + group.targetQualifiedName());
            }
            for (CatalogAdditionPlan.Declaration declaration : group.declarations()) {
                String name = group.targetQualifiedName() + "::" + declaration.name();
                if (index.byName.containsKey(name) || target.getOwnedMember().stream()
                        .anyMatch(member -> declaration.name().equals(member.getDeclaredName()))
                        || (target instanceof PartDefinition definition && definition.getFeature().stream()
                            .anyMatch(feature -> declaration.name().equals(feature.effectiveName())))) {
                    throw problem("A target declaration already exists: " + name);
                }
            }
            targets.put(group.sourceNamespace(), target);
        }
        return new Prepared(Map.copyOf(targets), Set.copyOf(index.roots.keySet()), index.signatures(), diagramIds(project));
    }

    private static List<Move> resolveMoves(CatalogAdditionPlan plan, Prepared before, Index imported, Package staging) {
        if (staging.getOwnedMember().size() != plan.groups().size()) {
            throw problem("The native staging package contains unexpected or missing groups");
        }
        List<Move> moves = new ArrayList<>();
        for (CatalogAdditionPlan.Group group : plan.groups()) {
            Namespace source = imported.namedNamespace(group.sourceNamespace());
            if (!containerMatches(group, source) || source.getOwningNamespace() != staging
                    || source.getOwnedMember().size() != group.declarations().size()) {
                throw problem("The native staging group contains unexpected or missing declarations: " + group.sourceNamespace());
            }
            for (CatalogAdditionPlan.Declaration declaration : group.declarations()) {
                String name = group.sourceNamespace() + "::" + declaration.name();
                Element element = imported.named(name);
                OwningMembership membership = element.getOwningMembership();
                if (!kindMatches(declaration.kind(), element) || before.elements().containsKey(identity(element)) || !element.isEditable()
                        || membership == null || !membership.isEditable()
                        || membership.getMembershipOwningNamespace() != source || membership.getOwnedMemberElement() != element
                        || before.elements().containsKey(identity(membership))) {
                    throw problem("The imported declaration is not a new editable owned " + declaration.kind() + ": " + name);
                }
                moves.add(new Move(element, before.targets().get(group.sourceNamespace()),
                        group.targetQualifiedName() + "::" + declaration.name(), declaration.kind()));
            }
        }
        return moves;
    }

    private static boolean containerMatches(CatalogAdditionPlan.Group group, Namespace namespace) {
        return group.features() ? namespace instanceof PartDefinition : namespace instanceof Package;
    }

    private static boolean kindMatches(String kind, Element element) {
        return switch (kind) {
            case "part" -> element instanceof PartDefinition;
            case "item" -> element instanceof ItemDefinition && !(element instanceof PartDefinition);
            case "package" -> element instanceof Package;
            case "attribute" -> element instanceof AttributeUsage;
            case "reference" -> element instanceof PartUsage part && part.isReference();
            case "action" -> element instanceof ActionUsage;
            default -> false;
        };
    }

    private static void verifyPreserved(Project project, Prepared before, Index current) {
        Map<String, String> signatures = current.signatures();
        for (Map.Entry<String, String> old : before.elements().entrySet()) {
            if (!old.getValue().equals(signatures.get(old.getKey()))) {
                throw problem("An existing element's identity, name or owner changed: " + old.getKey());
            }
        }
        if (!before.diagrams().equals(diagramIds(project))) { throw problem("The existing diagram identities changed"); }
    }

    private static void verifyAdded(Project project, Prepared before, List<Added> added, String stagingName) {
        Index current = new Index(project);
        verifyPreserved(project, before, current);
        if (!current.roots.keySet().equals(before.roots()) || current.byName.containsKey(stagingName)) {
            throw problem("The temporary import root or staging package was not removed");
        }
        for (Added declaration : added) {
            Element element = current.identified(declaration.id());
            if (!declaration.finalName().equals(element.getQualifiedName()) || element.getOwningMembership() == null
                    || !declaration.membershipId().equals(identity(element.getOwningMembership()))
                    || !declaration.targetId().equals(identity(element.getOwningNamespace()))
                    || !kindMatches(declaration.kind(), element)) {
                throw problem("A relocated declaration or its owning membership changed identity");
            }
            Namespace owner = element.getOwningNamespace();
            if (element instanceof Usage usage
                    && (usage.getOwningDefinition() != owner || usage.getOwningType() != owner)) {
                throw problem("A relocated feature is not owned by its target part definition");
            }
            if (!ownedIds(element).containsAll(declaration.ownedIds())) {
                throw problem("A relocated declaration lost an owned element during the move");
            }
        }
    }

    private static Set<String> ownedIds(Element element) {
        Set<String> result = new LinkedHashSet<>();
        collectIds(element, result);
        return Set.copyOf(result);
    }

    private static void collectIds(Element element, Set<String> result) {
        if (!result.add(identity(element))) { return; }
        for (Element child : element.getOwnedElement()) { collectIds(child, result); }
    }

    private static Editing requireIdle(Project project) {
        return ModelEdits.requireIdle(project);
    }

    private static Set<String> diagramIds(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return Set.copyOf(result);
    }

    private static Map<String, Object> report(CatalogAdditionPlan plan, Prepared prepared, boolean applied, List<Added> added) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-catalog-addition-report-v1");
        result.put("valid", true);
        result.put("phase", applied ? "applied" : "preview");
        result.put("validation_scope", applied ? "native import and relocation postconditions" : "manifest and target preconditions only");
        result.put("description", plan.description());
        result.put("declarations_to_add", plan.declarationCount());
        result.put("declarations_added", added.size());
        result.put("native_textual_imports", applied ? 1 : 0);
        result.put("native_diagnostics_contract", "The public import API returns void; exceptions and structural postconditions are checked");
        result.put("protected_element_count", prepared.elements().size());
        result.put("diagram_count", prepared.diagrams().size());
        result.put("changes", plan.groups().stream().flatMap(group -> group.declarations().stream().map(declaration ->
                Map.of("qualified_name", group.targetQualifiedName() + "::" + declaration.name(), "kind", declaration.kind(), "changed", true))).toList());
        result.put("added", added.stream().map(row -> Map.of("element_id", row.id(), "qualified_name", row.finalName(),
                "owning_membership_id", row.membershipId())).toList());
        result.put("applied", applied);
        result.put("model_modified", applied);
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

    private record Prepared(Map<String, Namespace> targets, Set<String> roots, Map<String, String> elements, Set<String> diagrams) { }
    private record Move(Element element, Namespace target, String finalName, String kind) { }
    private record Added(String id, String membershipId, String finalName, Set<String> ownedIds, String kind, String targetId) { }

    private static final class Index {
        final Map<String, List<Element>> byId = new LinkedHashMap<>();
        final Map<String, List<Element>> byName = new LinkedHashMap<>();
        final Map<String, Namespace> roots = new LinkedHashMap<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());

        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { roots.put(identity(root), root); }
            for (Namespace root : RootNamespaces.getAllRoots(project)) { collect(root); }
        }

        boolean primary(Element element) {
            Namespace root = RootNamespaces.getRootNamespace(element);
            return root != null && roots.containsKey(identity(root));
        }

        Element identified(String id) {
            List<Element> found = byId.getOrDefault(id, List.of());
            if (found.size() != 1) { throw problem("Expected one existing element with ID " + id); }
            return found.get(0);
        }

        Element named(String name) {
            List<Element> found = byName.getOrDefault(name, List.of());
            if (found.size() != 1) { throw problem("Expected one resolved element named " + name); }
            return found.get(0);
        }

        Package namedPackage(String name) {
            Element element = named(name);
            if (!(element instanceof Package value)) { throw problem("Expected a package named " + name); }
            return value;
        }

        Namespace namedNamespace(String name) {
            Element element = named(name);
            if (!(element instanceof Namespace value)) { throw problem("Expected a namespace named " + name); }
            return value;
        }

        Map<String, String> signatures() {
            Map<String, String> result = new LinkedHashMap<>();
            for (List<Element> values : byId.values()) {
                for (Element element : values) {
                    if (!primary(element)) { continue; }
                    String id = identity(element);
                    if (result.containsKey(id)) { throw problem("Ambiguous semantic element identity " + id); }
                    Element owner = element.getOwner();
                    result.put(id, element.getClassType().getName() + "|" + String.valueOf(element.getDeclaredName())
                            + "|" + (owner == null ? "" : identity(owner)));
                }
            }
            return result;
        }

        void collect(Element element) {
            if (!seen.add(element)) { return; }
            byId.computeIfAbsent(identity(element), ignored -> new ArrayList<>()).add(element);
            if (element.getQualifiedName() != null) {
                byName.computeIfAbsent(element.getQualifiedName(), ignored -> new ArrayList<>()).add(element);
            }
            for (Element child : element.getOwnedElement()) { collect(child); }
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
