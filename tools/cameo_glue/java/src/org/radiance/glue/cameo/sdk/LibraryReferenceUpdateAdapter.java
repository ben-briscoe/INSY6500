package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.LiteralExpressions;
import com.dassault_systemes.modeler.kerml.model.Relationships;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Annotation;
import com.dassault_systemes.modeler.kerml.model.kerml.Conjugation;
import com.dassault_systemes.modeler.kerml.model.kerml.Dependency;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureChaining;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureReferenceExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureTyping;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.LiteralExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.MembershipImport;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.NamespaceImport;
import com.dassault_systemes.modeler.kerml.model.kerml.OwningMembership;
import com.dassault_systemes.modeler.kerml.model.kerml.Package;
import com.dassault_systemes.modeler.kerml.model.kerml.Redefinition;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.kerml.model.kerml.Subclassification;
import com.dassault_systemes.modeler.kerml.model.kerml.Subsetting;
import com.dassault_systemes.modeler.kerml.model.kerml.TypeFeaturing;
import com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage;
import com.dassault_systemes.modeler.sysml.model.sysml.InterfaceDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.PortUsage;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;
import com.nomagic.magicdraw.uml.symbols.PresentationElement;
import com.nomagic.magicdraw.uml.symbols.paths.PathElement;

import java.awt.Rectangle;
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

import org.radiance.glue.cameo.Json;
import org.radiance.glue.cameo.LibraryReferenceUpdatePlan;

/** Rebinds explicit references using the supported KerML API, retaining the study's native objects. */
public final class LibraryReferenceUpdateAdapter {
    public Map<String, Object> preview(Project project, LibraryReferenceUpdatePlan plan) {
        ModelEdits.requireIdle(project);
        return report(prepare(project, plan), plan, false);
    }

    public Map<String, Object> apply(Project project, LibraryReferenceUpdatePlan plan) {
        Editing editing = ModelEdits.requireIdle(project);
        Prepared preview = prepare(project, plan);
        if (preview.rows().isEmpty() && !plan.retireSourcePackages()) { return report(preview, plan, false); }
        CompositeCommand previous = editing.getCommandForUndo();
        String commandName = "Glue component library references " + UUID.randomUUID();
        String namesCommand = commandName + " - preserve declared names";
        Prepared[] active = new Prepared[1];
        try {
            editing.execute(commandName, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                for (Resolved row : before.rows()) {
                    if (!Relationships.setTarget(row.relationship(), row.destination())
                            || Relationships.getTarget(row.relationship()) != row.destination()) {
                        throw problem("The public API could not set the requested relationship target: "
                                + identity(row.relationship()));
                    }
                }
                restoreNames(new Index(project), before, false);
                if (plan.retireSourcePackages()) {
                    Index updated = new Index(project);
                    requireNoExternalReferences(updated, before.disposal());
                    for (Package source : before.packages()) { source.getOwningMembership().dispose(); }
                }
            });
            if (active[0] == null) { throw problem("The library reference command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw problem("The library update was not recorded as its own undo command");
            }
            // Native type updates can rename default-looking usages when the transaction completes.
            Index after = new Index(project);
            if (restoreNames(after, active[0], true)) {
                editing.execute(namesCommand, () -> restoreNames(new Index(project), active[0], false));
                if (editing.getCommandForUndo() == null || !namesCommand.equals(editing.getCommandForUndo().getName())) {
                    throw problem("Name preservation was not recorded as its own undo command");
                }
                editing.compactHistoryUntil(committed);
                editing.getCommandForUndo().setName(commandName);
            }
            verify(project, active[0], true);
            Map<String, Object> result = report(active[0], plan, true);
            result.put("undo_command", commandName);
            result.put("save_required", true);
            return result;
        } catch (RuntimeException failure) {
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                int undone = 0;
                while (head != null && head != previous && undone < 2
                        && (commandName.equals(head.getName()) || namesCommand.equals(head.getName()))) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw problem("The library reference command has not finished");
                    }
                    editing.undo();
                    undone++;
                    head = editing.getCommandForUndo();
                }
                if (head != previous) { throw problem("The previous user command could not be restored"); }
                verify(project, before, false);
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("Library reference update failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("Library reference update failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Prepared prepare(Project project, LibraryReferenceUpdatePlan plan) {
        Map<String, Object> primary = Json.object(ProjectUsageInventory.capture(project).get("primary"));
        plan.inspectProject(string(primary.get("project_id")), string(primary.get("version")), string(primary.get("save_id")));
        Index index = new Index(project);
        List<Package> packages = new ArrayList<>();
        Set<String> sourceIds = new LinkedHashSet<>();
        Set<String> disposal = new LinkedHashSet<>();
        for (String id : plan.sourcePackageIds()) {
            Element source = index.identified(id);
            if (!(source instanceof Package catalog) || !index.primary(source) || !source.isEditable()
                    || ProjectUtilities.isElementInAttachedProject(source)) {
                throw problem("Expected an editable primary-project source package: " + id);
            }
            Set<String> owned = ownedIds(source);
            if (owned.stream().anyMatch(sourceIds::contains)) { throw problem("Source packages must not overlap"); }
            sourceIds.addAll(owned);
            disposal.addAll(owned);
            OwningMembership membership = source.getOwningMembership();
            // An expose may target the package's owning membership rather than the package itself.
            if (membership != null) { sourceIds.add(identity(membership)); disposal.add(identity(membership)); }
            if (plan.retireSourcePackages()) {
                if (membership == null || !index.primary(membership) || !membership.isEditable()) {
                    throw problem("A retired package must have an editable primary owning membership: " + id);
                }
                for (String child : owned) {
                    if (index.identified(child) instanceof ViewUsage) {
                        throw problem("Move existing views out of the source catalogs before retirement: " + child);
                    }
                }
            }
            packages.add(catalog);
        }
        Map<String, Element> replacements = new LinkedHashMap<>();
        for (LibraryReferenceUpdatePlan.Mapping mapping : plan.mappings()) {
            Element old = index.identified(mapping.oldElementId());
            Element replacement = index.identified(mapping.newElementId());
            LibraryReferenceUpdatePlan.inspectMapping(mapping, qualified(old), kind(old), index.primary(old),
                    qualified(replacement), kind(replacement), !index.primary(replacement)
                            && ProjectUtilities.isElementInAttachedProject(replacement));
            if (!sourceIds.contains(identity(old))) {
                throw problem("A mapped source is outside the explicitly selected source packages: " + identity(old));
            }
            replacements.put(identity(old), replacement);
        }
        List<Resolved> rows = new ArrayList<>();
        Set<String> derivedInterfaces = new LinkedHashSet<>();
        for (Element element : index.elements.values()) {
            if (!(element instanceof Relationship relationship) || relationship.isImplied()
                    || !index.primary(element) || sourceIds.contains(identity(element))) { continue; }
            if (relationship instanceof OwningMembership) { continue; }
            if (relationship instanceof InterfaceDefinition definition
                    && (relationship.getSource().stream().anyMatch(target -> sourceIds.contains(identity(target)))
                        || relationship.getTarget().stream().anyMatch(target -> sourceIds.contains(identity(target))))) {
                derivedInterfaceEndTypes(definition);
                derivedInterfaces.add(identity(definition));
                continue;
            }
            List<Element> oldTargets = relationship.getTarget().stream()
                    .filter(target -> sourceIds.contains(identity(target))).toList();
            if (oldTargets.isEmpty()) { continue; }
            if (!relationship.isEditable() || ProjectUtilities.isElementInAttachedProject(relationship)) {
                throw problem("An external source-library reference is not editable: " + identity(relationship));
            }
            if (relationship.getTarget().size() != 1 || oldTargets.size() != 1 || !supported(relationship)) {
                throw problem("Unsupported or multiple-target source-library relationship: " + kind(relationship)
                        + " [" + identity(relationship) + "]");
            }
            Element original = oldTargets.get(0);
            Element desired = replacements.get(identity(original));
            if (desired == null) {
                throw problem("Unmapped external reference to a source-library element: " + qualified(original)
                        + " [" + identity(original) + "] via " + identity(relationship));
            }
            if (Relationships.getTarget(relationship) != original) {
                throw problem("The relationship's public target disagrees with its target collection: " + identity(relationship));
            }
            rows.add(new Resolved(relationship, original, desired, qualified(original)));
        }
        Map<String, List<String>> references = index.references();
        for (Map.Entry<String, List<String>> row : references.entrySet()) {
            String id = referenceOwner(row.getKey());
            if (sourceIds.contains(id) || index.identified(id) instanceof OwningMembership) { continue; }
            for (String target : row.getValue()) {
                if (!sourceIds.contains(target)) { continue; }
                if (row.getKey().endsWith(":source") && !derivedInterfaces.contains(id)) {
                    throw problem("A retained relationship uses a source-library element as its source: " + row.getKey());
                }
                if (!replacements.containsKey(target)) { throw problem("Unmapped source-library reference: " + row.getKey()); }
            }
        }
        Map<String, Signature> signatures = index.signatures();
        Map<String, String> literals = index.literalValues();
        List<PackageRemoval> removals = plan.retireSourcePackages()
                ? packages.stream().map(source -> new PackageRemoval(identity(source), qualified(source))).toList()
                : List.of();
        return new Prepared(index, List.copyOf(packages), Set.copyOf(sourceIds), Set.copyOf(disposal),
                Map.copyOf(replacements), List.copyOf(rows), signatures, references, literals,
                diagramIds(project), presentations(project), Set.copyOf(derivedInterfaces), removals, plan.retireSourcePackages());
    }

    private static List<String> derivedInterfaceEndTypes(InterfaceDefinition definition) {
        List<String> types = new ArrayList<>();
        for (PortUsage end : definition.getInterfaceEnd()) {
            List<FeatureTyping> typings = end.getOwnedTyping().stream().filter(typing -> !typing.isImplied()).toList();
            if (end.getOwner() != definition || typings.size() != 1 || typings.get(0).getType() == null
                    || typings.get(0).getTypedFeature() != end) {
                throw problem("Interface endpoints require explicit owned port typings: " + identity(definition));
            }
            types.add(identity(typings.get(0).getType()));
        }
        LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(
                definition.getSource().stream().map(LibraryReferenceUpdateAdapter::identity).toList(),
                definition.getTarget().stream().map(LibraryReferenceUpdateAdapter::identity).toList(), types);
        return List.copyOf(types);
    }

    private static boolean supported(Relationship link) {
        return link instanceof Annotation || link instanceof Redefinition || link instanceof Subsetting
                || link instanceof FeatureTyping || link instanceof Subclassification || link instanceof TypeFeaturing
                || link instanceof Conjugation || link instanceof FeatureChaining || link instanceof Dependency
                || link instanceof NamespaceImport || link instanceof MembershipImport
                || (link instanceof Membership && !(link instanceof OwningMembership));
    }

    private static boolean restoreNames(Index index, Prepared before, boolean inspectOnly) {
        boolean changed = false;
        for (Map.Entry<String, Signature> row : before.signatures().entrySet()) {
            if (before.retire() && before.disposal().contains(row.getKey())) { continue; }
            Element element = index.identified(row.getKey());
            if (!Objects.equals(row.getValue().declaredName(), element.getDeclaredName())) {
                changed = true;
                if (!inspectOnly) { element.setDeclaredName(row.getValue().declaredName()); }
            }
        }
        return changed;
    }

    private static void verify(Project project, Prepared before, boolean applied) {
        Index current = new Index(project);
        Set<String> removed = applied && before.retire() ? before.disposal() : Set.of();
        Map<String, Signature> expectedSignatures = without(before.signatures(), removed);
        if (!expectedSignatures.equals(current.signatures())) {
            Set<String> all = new LinkedHashSet<>(expectedSignatures.keySet()); all.addAll(current.signatures().keySet());
            String first = all.stream().filter(id -> !Objects.equals(expectedSignatures.get(id), current.signatures().get(id)))
                    .findFirst().orElse("unknown");
            throw problem("An existing element's identity, kind, owner or declared name changed: " + first
                    + "; expected " + expectedSignatures.get(first) + ", observed " + current.signatures().get(first));
        }
        if (!without(before.literals(), removed).equals(current.literalValues())) {
            throw problem("A recorded literal value changed during library rebinding");
        }
        Map<String, List<String>> expectedReferences = new LinkedHashMap<>();
        for (Map.Entry<String, List<String>> row : before.references().entrySet()) {
            String owner = referenceOwner(row.getKey());
            if (removed.contains(owner)) { continue; }
            List<String> expected = row.getValue();
            if (applied && !before.sourceIds().contains(owner)
                    && (!row.getKey().endsWith(":source") || before.derivedInterfaces().contains(owner))
                    && !(before.index().identified(owner) instanceof OwningMembership)) {
                expected = expected.stream().map(id -> before.replacements().containsKey(id)
                        ? identity(before.replacements().get(id)) : id).toList();
            }
            expectedReferences.put(row.getKey(), expected);
        }
        Map<String, List<String>> observedReferences = current.references();
        if (!expectedReferences.equals(observedReferences)) {
            Set<String> all = new LinkedHashSet<>(expectedReferences.keySet()); all.addAll(observedReferences.keySet());
            String first = all.stream().filter(key -> !Objects.equals(expectedReferences.get(key), observedReferences.get(key)))
                    .findFirst().orElse("unknown");
            throw problem("A semantic reference differs from the explicit library mapping: " + first
                    + "; expected " + expectedReferences.get(first) + ", observed " + observedReferences.get(first));
        }
        if (!before.diagrams().equals(diagramIds(project)) || !before.presentations().equals(presentations(project))) {
            throw problem("Existing diagram identities, symbol identities or layout geometry changed during library rebinding");
        }
        if (applied) {
            for (String id : before.derivedInterfaces()) {
                if (!(current.identified(id) instanceof InterfaceDefinition definition)) {
                    throw problem("A derived interface carrier changed kind: " + id);
                }
                derivedInterfaceEndTypes(definition);
            }
            for (Resolved row : before.rows()) {
                Element value = current.identified(identity(row.relationship()));
                if (!(value instanceof Relationship link) || Relationships.getTarget(link) != row.destination()) {
                    throw problem("A rebound relationship no longer targets its attached-library replacement");
                }
            }
        }
    }

    private static void requireNoExternalReferences(Index index, Set<String> disposal) {
        for (Map.Entry<String, List<String>> row : index.references().entrySet()) {
            if (!disposal.contains(referenceOwner(row.getKey())) && row.getValue().stream().anyMatch(disposal::contains)) {
                throw problem("A source package still has an incoming semantic reference: " + row.getKey());
            }
        }
        // Read incoming relationships from the full graph too: attached libraries cannot be edited here.
        for (String id : disposal) {
            Element target = index.identified(id);
            for (Relationship link : Relationships.getIncoming(target)) {
                if (!link.isImplied() && !disposal.contains(identity(link))) {
                    throw problem("A retained or attached element still references a retired source: " + identity(link));
                }
            }
        }
    }

    /** Identity and relationship inventory for planning; no parser, export, or model mutation. */
    public static Map<String, Object> inventory(Project project) {
        return inventory(project, ProjectUsageInventory.capture(project));
    }

    /** Read-only model traversal with project metadata obtained before the worker was started. */
    public static Map<String, Object> inventory(Project project, Map<String, Object> projectUsage) {
        if (project == null || project.getPrimaryProject() == null) { throw problem("Open a project before capture"); }
        Index index = new Index(project);
        Set<String> primaryNames = new LinkedHashSet<>();
        for (Element element : index.elements.values()) {
            if (index.primary(element) && !qualified(element).isEmpty()) {
                primaryNames.add(kind(element) + "|" + qualified(element));
            }
        }
        Set<String> usefulAttached = new LinkedHashSet<>();
        for (Element element : index.elements.values()) {
            if (!index.primary(element) && !qualified(element).isEmpty()
                    && primaryNames.contains(kind(element) + "|" + qualified(element))) {
                usefulAttached.addAll(ownedIds(element));
            }
        }
        List<Map<String, Object>> elements = new ArrayList<>();
        List<Map<String, Object>> incoming = new ArrayList<>();
        for (Element element : index.elements.values()) {
            if (!index.primary(element) && !usefulAttached.contains(identity(element))) { continue; }
            Map<String, Object> row = describe(index, element);
            elements.add(row);
            if (element instanceof Relationship link && index.primary(element) && !link.isImplied()
                    && !(link instanceof OwningMembership)) {
                Map<String, Object> relation = new LinkedHashMap<>(row);
                relation.put("supported_target_setter", supported(link));
                incoming.add(relation);
            }
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-library-reference-inventory-v1");
        result.put("project_usage", projectUsage);
        result.put("elements", elements);
        result.put("explicit_primary_relationships", incoming);
        result.put("model_modified", false);
        return result;
    }

    private static Map<String, Object> describe(Index index, Element element) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("element_id", identity(element)); row.put("qualified_name", qualified(element));
        row.put("kind", kind(element)); row.put("declared_name", element.getDeclaredName());
        row.put("owner_id", id(owner(element))); row.put("owning_membership_id", id(element.getOwningMembership()));
        row.put("primary", index.primary(element));
        row.put("attached", !index.primary(element) && ProjectUtilities.isElementInAttachedProject(element));
        row.put("owned_relationship_ids", element.getOwnedRelationship().stream().filter(link -> !link.isImplied())
                .map(LibraryReferenceUpdateAdapter::identity).toList());
        if (element instanceof Relationship link) {
            row.put("source_ids", link.getSource().stream().map(LibraryReferenceUpdateAdapter::identity).toList());
            row.put("target_ids", link.getTarget().stream().map(LibraryReferenceUpdateAdapter::identity).toList());
            row.put("owned_related_element_ids", link.getOwnedRelatedElement().stream()
                    .map(LibraryReferenceUpdateAdapter::identity).toList());
            if (link instanceof InterfaceDefinition definition) {
                try {
                    row.put("derived_interface_end_type_ids", derivedInterfaceEndTypes(definition));
                    row.put("derived_interface_endpoints_verified", true);
                } catch (IllegalArgumentException unsupported) {
                    row.put("derived_interface_endpoints_verified", false);
                }
            }
        }
        if (element instanceof Membership membership) { row.put("member_element_id", id(membership.getMemberElement())); }
        return row;
    }

    private static Map<String, Object> report(Prepared before, LibraryReferenceUpdatePlan plan, boolean applied) {
        List<Map<String, Object>> rows = new ArrayList<>();
        for (Resolved resolved : before.rows()) {
            rows.add(Map.of("relationship_id", identity(resolved.relationship()), "kind", kind(resolved.relationship()),
                    "qualified_name", resolved.originalName(), "old_element_id", identity(resolved.original()),
                    "new_element_id", identity(resolved.destination()), "changed", true));
        }
        // Retirement remains an edit even when all references were rebound earlier.
        // These identities and names were captured before the packages were disposed.
        for (PackageRemoval removal : before.removals()) {
            rows.add(Map.of("element_id", removal.elementId(), "kind", "package-removal",
                    "qualified_name", removal.qualifiedName(), "expected_type", "Existing primary package",
                    "desired_type", "Removed after reference verification", "changed", true));
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-library-reference-update-report-v1");
        result.put("valid", true); result.put("description", plan.description());
        result.put("project_id", plan.projectId()); result.put("changes", rows);
        result.put("relationships_changed", before.rows().size()); result.put("source_package_ids", plan.sourcePackageIds());
        result.put("source_packages_to_retire", before.removals().size());
        result.put("source_packages_retired", applied && plan.retireSourcePackages());
        result.put("retire_source_packages", plan.retireSourcePackages());
        result.put("protected_element_count", before.signatures().size());
        result.put("diagram_count", before.diagrams().size()); result.put("presentation_api_mutations", 0);
        result.put("phase", applied ? "applied" : "preview"); result.put("applied", applied);
        result.put("model_modified", applied); result.put("canonical_text_exported", false);
        return result;
    }

    private static <V> Map<String, V> without(Map<String, V> values, Set<String> removed) {
        Map<String, V> result = new LinkedHashMap<>();
        values.forEach((key, value) -> { if (!removed.contains(key)) { result.put(key, value); } });
        return result;
    }
    private static String referenceOwner(String key) { return key.substring(0, key.lastIndexOf(':')); }
    private static String string(Object value) { return value == null ? "" : value.toString(); }
    private static String qualified(Element element) { return string(element.getQualifiedName()); }
    private static String kind(Element element) { return element.getClassType().getName(); }
    private static String id(Element element) { return element == null ? "" : identity(element); }
    private static String identity(Element element) {
        String value = element.getElementId();
        if (value == null || value.isBlank()) { value = element.getLocalID(); }
        if (value == null || value.isBlank()) { throw problem("A semantic element has no persistent identity"); }
        return value;
    }
    private static Element owner(Element element) {
        return element instanceof Relationship link ? link.getOwningRelatedElement() : element.getOwner();
    }
    private static Set<String> ownedIds(Element element) {
        Map<String, Element> elements = new LinkedHashMap<>();
        collect(element, elements, Collections.newSetFromMap(new IdentityHashMap<>()));
        return new LinkedHashSet<>(elements.keySet());
    }
    private static void collect(Element element, Map<String, Element> output, Set<Element> seen) {
        if (element instanceof Relationship link && link.isImplied()) { return; }
        if (!seen.add(element)) { return; }
        Element previous = output.putIfAbsent(identity(element), element);
        if (previous != null && previous != element) { throw problem("Ambiguous semantic element ID: " + identity(element)); }
        for (Relationship child : element.getOwnedRelationship()) {
            if (!child.isImplied()) { collect(child, output, seen); }
        }
        if (element instanceof Relationship link) {
            for (Element child : link.getOwnedRelatedElement()) { collect(child, output, seen); }
        }
    }
    private static Set<String> diagramIds(Project project) {
        Set<String> ids = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { ids.add(diagram.getDiagram().getID()); }
        return ids;
    }
    private static Map<String, String> presentations(Project project) {
        Map<String, String> values = new LinkedHashMap<>();
        Set<PresentationElement> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        for (var diagram : project.getDiagrams()) {
            for (PresentationElement child : diagram.getPresentationElements()) {
                capturePresentation(child, diagram.getDiagram().getID(), values, seen);
            }
        }
        return values;
    }
    private static void capturePresentation(PresentationElement value, String diagram,
            Map<String, String> values, Set<PresentationElement> seen) {
        if (!seen.add(value)) { return; }
        String geometry;
        try {
            Rectangle bounds = value.getBounds(); geometry = bounds.x + "," + bounds.y + "," + bounds.width + "," + bounds.height;
        } catch (RuntimeException noBounds) { geometry = "no-public-bounds"; }
        if (value instanceof PathElement path) {
            geometry += ":" + path.getBreakPoints().stream().map(point -> point.x + "," + point.y).toList();
        }
        values.put(diagram + ":" + value.getID(), geometry);
        for (PresentationElement child : value.getPresentationElements()) { capturePresentation(child, diagram, values, seen); }
    }
    private static IllegalArgumentException problem(String message) { return new IllegalArgumentException(message); }
    private record Resolved(Relationship relationship, Element original, Element destination, String originalName) { }
    private record PackageRemoval(String elementId, String qualifiedName) { }
    private record Signature(String kind, String declaredName, String ownerId) { }
    private record Prepared(Index index, List<Package> packages, Set<String> sourceIds, Set<String> disposal,
            Map<String, Element> replacements, List<Resolved> rows, Map<String, Signature> signatures,
            Map<String, List<String>> references, Map<String, String> literals, Set<String> diagrams,
            Map<String, String> presentations, Set<String> derivedInterfaces, List<PackageRemoval> removals, boolean retire) { }

    private static final class Index {
        final Map<String, Element> elements = new LinkedHashMap<>();
        final Set<String> primaryIds = new LinkedHashSet<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) {
                Map<String, Element> primary = new LinkedHashMap<>();
                collect(root, primary, Collections.newSetFromMap(new IdentityHashMap<>()));
                primaryIds.addAll(primary.keySet());
                collect(root, elements, seen);
            }
            for (Namespace root : RootNamespaces.getAllRoots(project)) {
                var resourceProject = ProjectUtilities.getProjectFor(root);
                if (resourceProject != null && ProjectUtilities.isStandardSystemProfile(resourceProject)) { continue; }
                collect(root, elements, seen);
            }
        }
        Element identified(String id) {
            Element value = elements.get(id);
            if (value == null) { throw problem("Expected one existing semantic element with ID " + id); }
            return value;
        }
        boolean primary(Element element) { return primaryIds.contains(identity(element)); }
        Map<String, Signature> signatures() {
            Map<String, Signature> result = new LinkedHashMap<>();
            for (Element element : elements.values()) {
                if (primary(element)) { result.put(identity(element), new Signature(kind(element), element.getDeclaredName(), id(owner(element)))); }
            }
            return result;
        }
        Map<String, List<String>> references() {
            Map<String, List<String>> result = new LinkedHashMap<>();
            for (Element element : elements.values()) {
                if (!primary(element)) { continue; }
                String key = identity(element);
                if (element instanceof Relationship link) {
                    result.put(key + ":source", link.getSource().stream().map(LibraryReferenceUpdateAdapter::identity).toList());
                    result.put(key + ":target", link.getTarget().stream().map(LibraryReferenceUpdateAdapter::identity).toList());
                }
                if (element instanceof FeatureReferenceExpression reference) { result.put(key + ":referent", List.of(id(reference.getReferent()))); }
                if (element instanceof Membership member) { result.put(key + ":member", List.of(id(member.getMemberElement()))); }
                if (element instanceof Import link) { result.put(key + ":imported", List.of(id(link.getImportedElement()))); }
            }
            return result;
        }
        Map<String, String> literalValues() {
            Map<String, String> result = new LinkedHashMap<>();
            for (Element element : elements.values()) {
                if (primary(element) && element instanceof LiteralExpression literal) {
                    Object value = LiteralExpressions.getValue(literal);
                    result.put(identity(element), value == null ? "null" : value.getClass().getName() + ":" + value);
                }
            }
            return result;
        }
    }
}
