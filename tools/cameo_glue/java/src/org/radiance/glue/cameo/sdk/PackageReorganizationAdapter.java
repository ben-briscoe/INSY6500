package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.LiteralExpressions;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Documentation;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureReferenceExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Import;
import com.dassault_systemes.modeler.kerml.model.kerml.LiteralExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.OwningMembership;
import com.dassault_systemes.modeler.kerml.model.kerml.Package;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.sysml.model.ElementsFactory;
import com.dassault_systemes.modeler.sysml.model.sysml.Definition;
import com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage;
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
import java.util.Set;
import java.util.UUID;

import org.radiance.glue.cameo.PackageReorganizationPlan;

/** Moves existing semantic objects through public ownership APIs; never reimports a library. */
public final class PackageReorganizationAdapter {
    public Map<String, Object> inventory(Project project) {
        ModelEdits.requireIdle(project);
        return inventory(project, primary(project), diagrams(project));
    }

    /** Read-only model traversal using project/presentation values previously obtained on the UI thread. */
    public Map<String, Object> inventory(Project project, Map<String, Object> primary, Set<String> diagramIds) {
        Index index = new Index(project);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-package-structure-v1");
        result.put("primary", primary);
        result.put("roots", index.roots.values().stream().map(PackageReorganizationAdapter::describe).toList());
        result.put("packages", index.elements.values().stream().filter(e -> e instanceof Package)
                .map(PackageReorganizationAdapter::describe).toList());
        result.put("declarations", index.elements.values().stream().filter(e -> e instanceof Definition)
                .map(PackageReorganizationAdapter::describe).toList());
        result.put("memberships", index.elements.values().stream().filter(e -> e instanceof Membership)
                .map(PackageReorganizationAdapter::describe).toList());
        result.put("imports", index.elements.values().stream().filter(e -> e instanceof Import)
                .map(PackageReorganizationAdapter::describe).toList());
        result.put("view_usages", index.elements.values().stream()
                .filter(e -> e instanceof com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage)
                .map(PackageReorganizationAdapter::describe).toList());
        result.put("diagram_ids", diagramIds);
        result.put("read_only", true);
        return result;
    }

    public Map<String, Object> preview(Project project, PackageReorganizationPlan plan) {
        ModelEdits.requireIdle(project);
        return report(plan, prepare(project, plan), false, Map.of(), Set.of());
    }

    public Map<String, Object> apply(Project project, PackageReorganizationPlan plan) {
        Editing editing = ModelEdits.requireIdle(project);
        Prepared preview = prepare(project, plan);
        String commandName = "Glue package reorganization " + UUID.randomUUID();
        CompositeCommand previous = editing.getCommandForUndo();
        Prepared[] active = new Prepared[1];
        Map<String, Package> targets = new LinkedHashMap<>();
        Set<String> created = new LinkedHashSet<>();
        Set<String> removed = new LinkedHashSet<>();
        try {
            editing.execute(commandName, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                ElementsFactory factory = ElementsFactory.get(project);
                for (PackageReorganizationPlan.PackageSpec row : plan.packages()) {
                    Namespace parent = row.parentKey() != null ? targets.get(row.parentKey())
                            : namespace(before.index(), row.parentElementId());
                    Package target = factory.createPackage();
                    target.setDeclaredName(row.name());
                    OwningMembership membership = factory.createOwningMembership();
                    membership.setOwnedMemberElement(target);
                    membership.setMembershipOwningNamespace(parent);
                    if (!row.qualifiedName().equals(target.getQualifiedName())) {
                        throw problem("New package has a different qualified name: " + row.qualifiedName());
                    }
                    targets.put(row.key(), target);
                    created.add(identity(target)); created.add(identity(membership));
                }
                for (ResolvedMove row : before.moves()) {
                    row.membership().setMembershipOwningNamespace(moveTarget(row, targets));
                }
                for (Import value : before.imports()) {
                    removed.addAll(ownedIds(value));
                    value.dispose();
                }
                for (Package value : before.retired()) {
                    Set<String> expectedDocs = before.documentationIds().get(identity(value));
                    if (value.getOwnedMember().stream().anyMatch(member -> !packageDocumentation(member, value))
                            || !value.getOwnedMember().stream().map(PackageReorganizationAdapter::identity)
                                .collect(java.util.stream.Collectors.toSet()).equals(expectedDocs)
                            || !value.getOwnedImport().isEmpty()) {
                        throw problem("Retired package is not empty: " + value.getQualifiedName());
                    }
                    Set<String> disposal = ownedIds(value);
                    OwningMembership membership = value.getOwningMembership();
                    disposal.add(identity(membership));
                    assertNoIncomingReferences(new Index(project), disposal);
                    removed.addAll(disposal);
                    membership.dispose();
                }
                verify(project, before, targets, created, removed, true);
            });
            if (active[0] == null || editing.getCommandForUndo() == null
                    || editing.getCommandForUndo() == previous || !commandName.equals(editing.getCommandForUndo().getName())) {
                throw problem("Reorganization was not recorded as its own undo command");
            }
            verify(project, active[0], targets, created, removed, true);
            Map<String, Object> result = report(plan, active[0], true, targets, removed);
            result.put("undo_command", commandName);
            result.put("save_required", true);
            result.put("canonical_text_exported", false);
            result.put("canonical_text_status", "Not requested during this model edit; semantic postconditions are recorded independently of textual rendering");
            return result;
        } catch (RuntimeException | StackOverflowError failure) {
            Prepared before = active[0] == null ? preview : active[0];
            boolean undoAttempted = false;
            try {
                CompositeCommand head = editing.getCommandForUndo();
                if (head != null && head != previous && commandName.equals(head.getName())) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw problem("Reorganization command has not finished");
                    }
                    undoAttempted = true;
                    editing.undo();
                }
                verify(project, before, Map.of(), Set.of(), Set.of(), false);
            } catch (RuntimeException | StackOverflowError rollback) {
                if (failure != rollback) { failure.addSuppressed(rollback); }
                return failureReport(plan, failure, undoAttempted, false);
            }
            return failureReport(plan, failure, undoAttempted, true);
        }
    }

    private static Map<String, Object> failureReport(PackageReorganizationPlan plan, Throwable failure,
            boolean undoAttempted, boolean originalVerified) {
        // This report deliberately reads no model objects after a failed edit.
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-package-reorganization-report-v1");
        result.put("valid", false); result.put("phase", "failed"); result.put("project_id", plan.projectId());
        result.put("failure_type", failure.getClass().getSimpleName()); result.put("failure_message", string(failure.getMessage()));
        result.put("undo_attempted", undoAttempted); result.put("original_state_verified", originalVerified);
        result.put("recovery_required", !originalVerified); result.put("canonical_text_exported", false);
        result.put("request_error", originalVerified
                ? "Reorganization failed; the original model state was verified. " + failure.getClass().getSimpleName() + ": " + string(failure.getMessage())
                : "Reorganization failed and the original state could not be verified. Leave the project unsaved and inspect command history. "
                    + failure.getClass().getSimpleName() + ": " + string(failure.getMessage()));
        return result;
    }

    private static Prepared prepare(Project project, PackageReorganizationPlan plan) {
        Map<String, Object> primary = primary(project);
        plan.inspectProject(string(primary.get("project_id")), string(primary.get("version")), string(primary.get("save_id")));
        Index index = new Index(project);
        Set<String> targets = new LinkedHashSet<>();
        for (PackageReorganizationPlan.PackageSpec row : plan.packages()) {
            if (index.named.contains(row.qualifiedName())) { throw problem("Target package already exists: " + row.qualifiedName()); }
            if (row.parentElementId() != null) { editable(index, namespace(index, row.parentElementId())); }
            targets.add(row.key());
        }
        List<ResolvedMove> moves = new ArrayList<>();
        Map<String, Set<String>> names = new LinkedHashMap<>();
        for (PackageReorganizationPlan.PackageSpec row : plan.packages()) {
            if (row.parentKey() != null) { names.computeIfAbsent("new:" + row.parentKey(), k -> new LinkedHashSet<>()).add(row.name()); }
        }
        for (PackageReorganizationPlan.Move row : plan.moves()) {
            Element value = index.identified(row.elementId());
            editable(index, value);
            OwningMembership membership = ownedMembership(index, value, row.membershipId(), row.ownerId(), row.qualifiedName());
            if (!(value instanceof Definition) && !(value instanceof Package) && !(value instanceof ViewUsage)) {
                throw problem("Only existing definitions, packages and views can be relocated: " + row.qualifiedName());
            }
            Package existing = null;
            String targetKey = "new:" + row.targetKey();
            if (row.targetElementId() != null) {
                Element destination = index.identified(row.targetElementId());
                editable(index, destination);
                if (!(destination instanceof Package target) || !row.targetQualifiedName().equals(target.getQualifiedName())) {
                    throw problem("The existing move destination's kind or qualified name changed: " + row.targetElementId());
                }
                if (ownedIds(value).contains(identity(target))) {
                    throw problem("A member cannot be moved into its own containment: " + row.qualifiedName());
                }
                existing = target;
                targetKey = "existing:" + row.targetElementId();
                names.computeIfAbsent(targetKey, k -> target.getOwnedMember().stream()
                        .map(Element::getDeclaredName).collect(java.util.stream.Collectors.toCollection(LinkedHashSet::new)));
            }
            if (!names.computeIfAbsent(targetKey, k -> new LinkedHashSet<>()).add(value.getDeclaredName())) {
                throw problem("A member already has the planned target name: " + value.getDeclaredName());
            }
            moves.add(new ResolvedMove(row, value, membership, existing));
        }
        List<Import> imports = new ArrayList<>();
        for (PackageReorganizationPlan.RemoveImport row : plan.imports()) {
            Element value = index.identified(row.elementId());
            editable(index, value);
            if (!(value instanceof Import link) || !row.ownerId().equals(id(link.getImportOwningNamespace()))
                    || !row.importedElementId().equals(id(link.getImportedElement()))) {
                throw problem("The import's owner or target changed: " + row.elementId());
            }
            imports.add(link);
        }
        List<Package> retired = new ArrayList<>();
        Map<String, Set<String>> documentationIds = new LinkedHashMap<>();
        for (PackageReorganizationPlan.RemovePackage row : plan.emptyPackages()) {
            Element value = index.identified(row.elementId());
            editable(index, value);
            if (!(value instanceof Package old)) { throw problem("Retired element is not a package"); }
            ownedMembership(index, value, row.membershipId(), row.ownerId(), row.qualifiedName());
            Set<String> docs = new LinkedHashSet<>(row.expectedDocumentationIds());
            for (String documentationId : docs) {
                Element documentation = index.identified(documentationId);
                if (!packageDocumentation(documentation, old)) {
                    throw problem("A proposed metadata retirement is not actual package-owned Documentation annotating only that package: " + documentationId);
                }
            }
            documentationIds.put(identity(old), Set.copyOf(docs));
            retired.add(old);
        }
        // Reject impossible cleanup in preview, before any native model write.
        Set<String> leaving = new LinkedHashSet<>();
        Set<String> disposal = new LinkedHashSet<>();
        for (Import value : imports) { disposal.addAll(ownedIds(value)); }
        for (ResolvedMove row : moves) { leaving.add(identity(row.value())); }
        Set<String> retiredFirst = new LinkedHashSet<>();
        for (Package value : retired) {
            Set<String> observedDocs = new LinkedHashSet<>();
            for (Element child : value.getOwnedMember()) {
                if (!leaving.contains(identity(child)) && !retiredFirst.contains(identity(child))) {
                    if (!documentationIds.get(identity(value)).contains(identity(child)) || !packageDocumentation(child, value)) {
                        throw problem("Retired package would retain an unplanned member; move it or explicitly guard actual Documentation: " + identity(child));
                    }
                    observedDocs.add(identity(child));
                }
            }
            if (!observedDocs.equals(documentationIds.get(identity(value)))) { throw problem("Documentation candidates differ from actual remaining package members"); }
            for (Import link : value.getOwnedImport()) {
                if (!imports.contains(link)) { throw problem("Retired package would retain an unplanned import: " + identity(link)); }
            }
            disposal.addAll(ownedIds(value));
            disposal.add(identity(value.getOwningMembership()));
            retiredFirst.add(identity(value));
        }
        for (ResolvedMove row : moves) {
            disposal.removeAll(ownedIds(row.value()));
            disposal.remove(identity(row.membership()));
        }
        Set<String> movedMembershipSources = new LinkedHashSet<>();
        for (ResolvedMove row : moves) { movedMembershipSources.add(identity(row.membership()) + ":source"); }
        for (Map.Entry<String, List<String>> row : references(index).entrySet()) {
            if (movedMembershipSources.contains(row.getKey())
                    || disposal.stream().anyMatch(value -> row.getKey().startsWith(value + ":"))) { continue; }
            if (row.getValue().stream().anyMatch(disposal::contains)) {
                throw problem("Planned cleanup still has an incoming reference or import: " + row.getKey());
            }
        }
        return new Prepared(index, List.copyOf(moves), List.copyOf(imports), List.copyOf(retired),
                Map.copyOf(documentationIds), signatures(index), references(index), literalValues(index), diagrams(project), presentations(project));
    }

    private static void verify(Project project, Prepared before, Map<String, Package> targets,
            Set<String> created, Set<String> removed, boolean applied) {
        Index current = new Index(project);
        if (!before.index().roots.keySet().equals(current.roots.keySet())) { throw problem("Native root identities changed"); }
        Map<String, Signature> expected = new LinkedHashMap<>(before.signatures());
        Map<String, List<String>> refs = new LinkedHashMap<>(before.references());
        Map<String, String> literals = new LinkedHashMap<>(before.literals());
        if (applied) {
            for (ResolvedMove row : before.moves()) {
                Package target = moveTarget(row, targets);
                if (target == null || row.value().getOwningNamespace() != target
                        || row.value().getOwningMembership() != row.membership()) { throw problem("A move lost its exact owning membership"); }
                if (row.existingTarget() != null && !row.plan().targetQualifiedName().equals(target.getQualifiedName())) {
                    throw problem("An existing move destination changed its qualified name");
                }
                for (String changed : List.of(identity(row.value()), identity(row.membership()))) {
                    Signature old = expected.get(changed);
                    expected.put(changed, new Signature(old.kind(), old.name(), identity(target)));
                }
                String sourceKey = identity(row.membership()) + ":source";
                List<String> old = refs.get(sourceKey);
                if (old != null) { refs.put(sourceKey, old.stream().map(v -> v.equals(row.plan().ownerId()) ? identity(target) : v).toList()); }
            }
            for (String value : removed) {
                expected.remove(value); literals.remove(value);
                refs.keySet().removeIf(key -> key.startsWith(value + ":"));
            }
        }
        for (Map.Entry<String, Signature> entry : expected.entrySet()) {
            Element value = current.elements.get(entry.getKey());
            if (value == null || !entry.getValue().equals(signature(value))) {
                throw problem("An existing identity, declared name or owner changed unexpectedly: " + entry.getKey());
            }
        }
        Set<String> expectedIds = new LinkedHashSet<>(expected.keySet());
        if (applied) { expectedIds.addAll(created); }
        if (!expectedIds.equals(current.elements.keySet())) { throw problem("Unexpected semantic elements were added or removed"); }
        Map<String, List<String>> actualRefs = references(current);
        Map<String, String> actualLiterals = literalValues(current);
        if (applied) {
            actualRefs.keySet().removeIf(key -> created.stream().anyMatch(value -> key.startsWith(value + ":")));
            created.forEach(actualLiterals::remove);
        }
        if (!refs.equals(actualRefs) || !literals.equals(actualLiterals)) {
            throw problem("Existing semantic reference targets or literal feature values changed");
        }
        if (!before.diagrams().equals(diagrams(project))) { throw problem("Existing diagram identities changed"); }
        Map<String, String> actualPresentations = presentations(project);
        for (Map.Entry<String, String> entry : before.presentations().entrySet()) {
            if (!entry.getValue().equals(actualPresentations.get(entry.getKey()))) { throw problem("An existing displayed diagram position or path changed"); }
        }
    }

    private static OwningMembership ownedMembership(Index index, Element value, String membershipId, String ownerId, String name) {
        OwningMembership membership = value.getOwningMembership();
        if (!name.equals(value.getQualifiedName()) || membership == null || !membershipId.equals(identity(membership))
                || membership.getOwnedMemberElement() != value || !ownerId.equals(id(membership.getMembershipOwningNamespace()))) {
            throw problem("The source's qualified name, owner or owning membership changed: " + name);
        }
        editable(index, membership);
        return membership;
    }

    private static Namespace namespace(Index index, String identity) {
        Element result = index.identified(identity);
        if (!(result instanceof Namespace namespace)) { throw problem("Expected an existing namespace: " + identity); }
        return namespace;
    }

    private static void editable(Index index, Element value) {
        if (!index.elements.containsKey(identity(value)) || !value.isEditable() || ProjectUtilities.isElementInAttachedProject(value)) {
            throw problem("Edit target must belong to the editable primary project: " + value.getQualifiedName());
        }
    }

    private static Map<String, Object> primary(Project project) {
        return new LinkedHashMap<>(org.radiance.glue.cameo.Json.object(ProjectUsageInventory.capture(project).get("primary")));
    }

    private static Map<String, Object> describe(Element value) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("element_id", identity(value)); row.put("kind", value.getClassType().getName());
        row.put("qualified_name", string(value.getQualifiedName())); row.put("declared_name", string(value.getDeclaredName()));
        row.put("owner_id", id(owner(value))); row.put("owning_namespace_id", id(value.getOwningNamespace()));
        row.put("owning_membership_id", id(value.getOwningMembership())); row.put("editable", value.isEditable());
        if (value instanceof Namespace namespace) {
            row.put("owned_member_ids", namespace.getOwnedMember().stream().map(PackageReorganizationAdapter::identity).toList());
            row.put("owned_members", namespace.getOwnedMember().stream().map(member -> Map.of(
                    "element_id", identity(member), "kind", member.getClassType().getName(),
                    "declared_name", string(member.getDeclaredName()), "qualified_name", string(member.getQualifiedName()),
                    "owning_namespace_id", id(member.getOwningNamespace()), "owning_membership_id", id(member.getOwningMembership()),
                    "annotated_element_ids", member instanceof Documentation doc ? doc.getAnnotatedElement().stream().map(PackageReorganizationAdapter::identity).toList() : List.of(),
                    "retirable_package_documentation", packageDocumentation(member, namespace))).toList());
        }
        if (value instanceof Membership membership) { row.put("member_element_id", id(membership.getMemberElement())); row.put("membership_owning_namespace_id", id(membership.getMembershipOwningNamespace())); }
        if (value instanceof Import link) { row.put("imported_element_id", id(link.getImportedElement())); row.put("import_owning_namespace_id", id(link.getImportOwningNamespace())); }
        return row;
    }

    private static Map<String, Signature> signatures(Index index) {
        Map<String, Signature> result = new LinkedHashMap<>();
        index.elements.forEach((id, value) -> result.put(id, signature(value)));
        return result;
    }
    private static boolean packageDocumentation(Element value, Namespace owner) {
        return value instanceof Documentation documentation && value.getOwningNamespace() == owner
                && documentation.getAnnotatedElement().size() == 1 && documentation.getAnnotatedElement().get(0) == owner;
    }
    private static Signature signature(Element value) { return new Signature(value.getClassType().getName(), value.getDeclaredName(), id(owner(value))); }
    private static Element owner(Element value) { return value instanceof Relationship link ? link.getOwningRelatedElement() : value.getOwner(); }

    private static Map<String, List<String>> references(Index index) {
        Map<String, List<String>> result = new LinkedHashMap<>();
        for (Element value : index.elements.values()) {
            String key = identity(value);
            if (value instanceof Relationship link) {
                result.put(key + ":source", link.getSource().stream().map(PackageReorganizationAdapter::id).toList());
                result.put(key + ":target", link.getTarget().stream().map(PackageReorganizationAdapter::id).toList());
            }
            if (value instanceof FeatureReferenceExpression expression) { result.put(key + ":referent", List.of(id(expression.getReferent()))); }
            if (value instanceof Membership membership) { result.put(key + ":member", List.of(id(membership.getMemberElement()))); }
            if (value instanceof Import link) { result.put(key + ":imported", List.of(id(link.getImportedElement()))); }
        }
        return result;
    }

    private static Map<String, String> literalValues(Index index) {
        Map<String, String> result = new LinkedHashMap<>();
        for (Element value : index.elements.values()) {
            if (value instanceof LiteralExpression literal) {
                Object scalar = LiteralExpressions.getValue(literal);
                result.put(identity(value), scalar == null ? "null" : scalar.getClass().getName() + ":" + scalar);
            }
        }
        return result;
    }

    private static void assertNoIncomingReferences(Index index, Set<String> disposal) {
        for (Map.Entry<String, List<String>> row : references(index).entrySet()) {
            if (disposal.stream().anyMatch(value -> row.getKey().startsWith(value + ":"))) { continue; }
            if (row.getValue().stream().anyMatch(disposal::contains)) { throw problem("An old package still has an incoming semantic reference: " + row.getKey()); }
        }
    }

    private static Set<String> ownedIds(Element element) {
        Set<String> result = new LinkedHashSet<>();
        collectOwned(element, result, Collections.newSetFromMap(new IdentityHashMap<>()));
        return result;
    }
    private static void collectOwned(Element value, Set<String> ids, Set<Element> seen) {
        if (value instanceof Relationship link && link.isImplied()) { return; }
        if (!seen.add(value)) { return; }
        ids.add(identity(value));
        for (Relationship child : value.getOwnedRelationship()) {
            if (!child.isImplied()) { collectOwned(child, ids, seen); }
        }
        if (value instanceof Relationship link) { for (Element child : link.getOwnedRelatedElement()) { collectOwned(child, ids, seen); } }
    }

    private static Set<String> diagrams(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return result;
    }
    private static Map<String, String> presentations(Project project) {
        Map<String, String> result = new LinkedHashMap<>();
        Set<PresentationElement> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        for (var diagram : project.getDiagrams()) {
            for (PresentationElement child : diagram.getPresentationElements()) {
                capturePresentation(child, diagram.getDiagram().getID(), result, seen);
            }
        }
        return result;
    }
    private static void capturePresentation(PresentationElement value, String diagram, Map<String, String> result, Set<PresentationElement> seen) {
        if (!seen.add(value)) { return; }
        String geometry;
        try { Rectangle bounds = value.getBounds(); geometry = bounds.x + "," + bounds.y + "," + bounds.width + "," + bounds.height; }
        catch (RuntimeException noBounds) { geometry = "no-public-bounds"; }
        if (value instanceof PathElement path) {
            geometry += ":" + path.getBreakPoints().stream().map(point -> point.x + "," + point.y).toList();
        }
        result.put(diagram + ":" + value.getID(), geometry);
        for (PresentationElement child : value.getPresentationElements()) { capturePresentation(child, diagram, result, seen); }
    }

    private static Map<String, Object> report(PackageReorganizationPlan plan, Prepared before, boolean applied,
            Map<String, Package> targets, Set<String> removed) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-package-reorganization-report-v1"); result.put("valid", true);
        result.put("phase", applied ? "applied" : "preview"); result.put("description", plan.description());
        result.put("project_id", plan.projectId()); result.put("expected_project_version", plan.expectedVersion());
        result.put("moves", plan.moves().size()); result.put("packages_to_create", plan.packages().size());
        result.put("imports_to_remove", plan.imports().size()); result.put("empty_packages_to_remove", plan.emptyPackages().size());
        result.put("protected_element_count", before.signatures().size()); result.put("protected_reference_count", before.references().size());
        result.put("literal_values_guarded", before.literals().size()); result.put("diagram_count", before.diagrams().size());
        result.put("existing_presentation_positions_guarded", before.presentations().size());
        result.put("native_view_usages_guarded", before.index().elements.values().stream()
                .filter(value -> value instanceof com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage).count());
        result.put("native_view_guard_scope", "Persisted semantic ViewUsage identities, owners, names and reference edges are included in the all-element guards; empty legacy diagram inventory proves no visual coordinates");
        result.put("native_view_usage_ids", before.index().elements.values().stream()
                .filter(value -> value instanceof com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage)
                .map(PackageReorganizationAdapter::identity).toList());
        result.put("documentation_candidates_verified", before.documentationIds());
        result.put("presentation_scope", "Existing public presentation bounds and path points, when exposed by the host; no presentation setters are called");
        result.put("created_packages", targets.entrySet().stream().map(row -> Map.of("key", row.getKey(), "element_id", identity(row.getValue()), "qualified_name", row.getValue().getQualifiedName())).toList());
        result.put("removed_element_ids", List.copyOf(removed)); result.put("applied", applied); result.put("model_modified", applied);
        result.put("native_textual_imports", 0); result.put("presentation_api_mutations", 0);
        result.put("changes", plan.moves().stream().map(row -> Map.of("element_id", row.elementId(), "qualified_name", row.qualifiedName(),
                "target_package", row.targetKey() != null ? row.targetKey() : row.targetQualifiedName(), "changed", true)).toList());
        return result;
    }

    private static String id(Element value) { return value == null ? "" : identity(value); }
    private static String identity(Element value) {
        String result = value.getElementId();
        if (result == null || result.isBlank()) { result = value.getLocalID(); }
        if (result == null || result.isBlank()) { throw problem("An existing semantic element has no identity"); }
        return result;
    }
    private static String string(Object value) { return value == null ? "" : value.toString(); }
    private static IllegalArgumentException problem(String text) { return new IllegalArgumentException(text); }
    private record Signature(String kind, String name, String owner) { }
    private static Package moveTarget(ResolvedMove row, Map<String, Package> created) {
        return row.existingTarget() != null ? row.existingTarget() : created.get(row.plan().targetKey());
    }
    private record ResolvedMove(PackageReorganizationPlan.Move plan, Element value, OwningMembership membership, Package existingTarget) { }
    private record Prepared(Index index, List<ResolvedMove> moves, List<Import> imports, List<Package> retired,
            Map<String, Set<String>> documentationIds,
            Map<String, Signature> signatures, Map<String, List<String>> references, Map<String, String> literals,
            Set<String> diagrams, Map<String, String> presentations) { }

    private static final class Index {
        final Map<String, Element> elements = new LinkedHashMap<>();
        final Set<String> named = new LinkedHashSet<>();
        final Map<String, Namespace> roots = new LinkedHashMap<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { roots.put(identity(root), root); collect(root, true); }
        }
        Element identified(String key) {
            Element result = elements.get(key);
            if (result == null) { throw problem("Expected an existing primary element ID: " + key); }
            return result;
        }
        void collect(Element value, boolean persistent) {
            // Saved containment excludes the derived graph behind implied links.
            if (value instanceof Relationship link && link.isImplied()) { return; }
            if (!seen.add(value)) { return; }
            if (persistent) {
                if (elements.put(identity(value), value) != null) { throw problem("Ambiguous semantic identity"); }
                if (value.getQualifiedName() != null && (value instanceof Namespace)) {
                    named.add(value.getQualifiedName());
                }
            }
            for (Relationship child : value.getOwnedRelationship()) {
                if (!child.isImplied()) { collect(child, persistent); }
            }
            if (value instanceof Relationship link) { for (Element child : link.getOwnedRelatedElement()) { collect(child, persistent); } }
        }
    }
}
