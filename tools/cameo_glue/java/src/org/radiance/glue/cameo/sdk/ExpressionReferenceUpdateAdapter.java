package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.FeatureValues;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Expression;
import com.dassault_systemes.modeler.kerml.model.kerml.Feature;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureReferenceExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.OwningMembership;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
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
import java.util.Set;
import java.util.UUID;

import org.radiance.glue.cameo.ExpressionReferenceUpdatePlan;
import org.radiance.glue.cameo.Json;

/** Changes only a discovered nonowning Membership target; uses no text parser or replacement AST.
 * Native value redefinitions can be ReferenceUsage rather than AttributeUsage, so lookup uses Feature.
 */
public final class ExpressionReferenceUpdateAdapter {
    public Map<String, Object> preview(Project project, ExpressionReferenceUpdatePlan plan) {
        ModelEdits.requireIdle(project);
        return report(prepare(project, plan), plan, false);
    }

    public Map<String, Object> apply(Project project, ExpressionReferenceUpdatePlan plan) {
        Editing editing = ModelEdits.requireIdle(project);
        Prepared preview = prepare(project, plan);
        if (preview.changes() == 0) { return report(preview, plan, false); }
        CompositeCommand previous = editing.getCommandForUndo();
        String commandName = "Glue expression reference update " + UUID.randomUUID();
        Prepared[] active = new Prepared[1];
        try {
            editing.execute(commandName, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                for (Resolved row : before.rows()) {
                    if (row.changed()) { row.candidate().membership().setMemberElement(row.desired()); }
                }
            });
            if (active[0] == null) { throw problem("The expression editing command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw problem("The expression update was not recorded as its own undo command");
            }
            verify(project, active[0], true);
            Map<String, Object> result = report(active[0], plan, true);
            result.put("undo_command", commandName);
            result.put("existing_element_ids_preserved", true);
            result.put("expression_ids_preserved", true);
            result.put("membership_ids_preserved", true);
            result.put("diagram_ids_preserved", true);
            result.put("save_required", true);
            return result;
        } catch (RuntimeException failure) {
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                if (head != null && head != previous && commandName.equals(head.getName())) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) {
                        throw problem("The expression update command has not finished");
                    }
                    editing.undo();
                }
                if (editing.getCommandForUndo() != previous) {
                    throw problem("The command history did not return to the previous user command");
                }
                verify(project, before, false);
            } catch (RuntimeException rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("Expression update failed and automatic undo could not be confirmed. "
                        + "Leave the project unsaved and inspect command history. " + failure.getMessage(), failure);
            }
            throw new IllegalStateException("Expression update failed; the original model state was verified. "
                    + failure.getMessage(), failure);
        }
    }

    private static Prepared prepare(Project project, ExpressionReferenceUpdatePlan plan) {
        Index index = new Index(project);
        List<Resolved> rows = new ArrayList<>();
        Set<String> memberships = new LinkedHashSet<>();
        for (ExpressionReferenceUpdatePlan.Update update : plan.updates()) {
            Element target = index.identified(update.attributeId());
            Element expected = index.identified(update.expectedReferentId());
            Element desired = index.identified(update.desiredReferentId());
            if (!(target instanceof Feature attribute) || !index.primary(attribute)
                    || ProjectUtilities.isElementInAttachedProject(attribute) || !attribute.isEditable()) {
                throw problem("Expected an existing editable primary-project attribute: " + update.attributeId());
            }
            if (!(expected instanceof Feature) || !(desired instanceof Feature desiredFeature)
                    || !update.desiredReferentQualifiedName().equals(qualified(desired))) {
                throw problem("Expected uniquely resolved source and destination features");
            }
            Expression value = FeatureValues.getOwnedFeatureValueExpression(attribute);
            if (value == null || !index.primary(value) || !value.isEditable()) {
                throw problem("The attribute has no editable owned value expression: " + qualified(attribute));
            }
            List<Candidate> candidates = references(value).stream()
                    .filter(row -> row.expression().getReferent() == expected
                            && row.membership().getMemberElement() == expected && supported(row)).toList();
            ExpressionReferenceUpdatePlan.inspect(update, identity(attribute), qualified(attribute),
                    identity(expected), qualified(expected), candidates.size());
            Candidate candidate = candidates.get(0);
            if (!index.primary(candidate.membership()) || !memberships.add(identity(candidate.membership()))) {
                throw problem("Expression updates must target distinct primary-project memberships");
            }
            rows.add(new Resolved(update, attribute, value, candidate, desiredFeature,
                    !update.expectedReferentId().equals(update.desiredReferentId())));
        }
        Map<String, String> indexedTargets = index.membershipTargets();
        for (Resolved row : rows) {
            String memberId = identity(row.candidate().membership());
            if (index.identified(memberId) != row.candidate().membership()) {
                throw problem("The selected expression membership is not the indexed persistent element: " + memberId);
            }
            ExpressionReferenceUpdatePlan.requireIndexedMembership(memberId,
                    row.update().expectedReferentId(), indexedTargets);
        }
        return new Prepared(List.copyOf(rows), index.signatures(), indexedTargets,
                index.membershipTargetNames(), diagramIds(project));
    }

    private static boolean supported(Candidate row) {
        Membership membership = row.membership();
        return !(membership instanceof OwningMembership) && !membership.isImplied() && membership.isEditable()
                && membership.getMembershipOwningNamespace() == row.expression() && row.expression().isEditable();
    }

    private static List<Candidate> references(Expression root) {
        return references(root, new LinkedHashMap<>());
    }

    private static List<Candidate> references(Expression root, Map<String, Integer> counts) {
        List<Candidate> result = new ArrayList<>();
        Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        collectReferences(root, seen, result, counts);
        return List.copyOf(result);
    }

    private static void collectReferences(Element element, Set<Element> seen, List<Candidate> result,
                                          Map<String, Integer> counts) {
        if (!seen.add(element) || element instanceof Relationship relationship && relationship.isImplied()) { return; }
        counts.merge("owned_nodes", 1, Integer::sum);
        if (element instanceof Expression) { counts.merge("expressions", 1, Integer::sum); }
        if (element instanceof Membership) { counts.merge("explicit_memberships", 1, Integer::sum); }
        if (element instanceof FeatureReferenceExpression reference) {
            counts.merge("reference_expressions", 1, Integer::sum);
            for (Membership membership : reference.getOwnedMembership()) {
                if (!membership.isImplied()) {
                    counts.merge("explicit_reference_memberships", 1, Integer::sum);
                    result.add(new Candidate(reference, membership));
                }
            }
        }
        // ownedElement omits the relationship objects themselves. Follow actual
        // saved containment so membership IDs are available to both guards.
        for (Relationship child : element.getOwnedRelationship()) {
            if (!child.isImplied()) { collectReferences(child, seen, result, counts); }
        }
        if (element instanceof Relationship relationship) {
            for (Element child : relationship.getOwnedRelatedElement()) { collectReferences(child, seen, result, counts); }
        }
    }

    private static void verify(Project project, Prepared before, boolean applied) {
        Index current = new Index(project);
        if (!before.signatures().equals(current.signatures())) {
            throw problem("An existing element's identity, owner or declared name changed during expression editing");
        }
        if (!before.diagrams().equals(diagramIds(project))) {
            throw problem("The set of diagram identities changed during expression editing");
        }
        Map<String, String> expected = new LinkedHashMap<>(before.membershipTargets());
        if (applied) {
            for (Resolved row : before.rows()) {
                expected.put(identity(row.candidate().membership()), row.update().desiredReferentId());
            }
        }
        Map<String, String> observed = current.membershipTargets();
        if (!expected.equals(observed)) {
            throw problem("A membership target outside the explicit expression plan changed. Diagnostics: "
                    + Json.write(membershipDifferences(current, before, expected, observed)));
        }
        for (Resolved row : before.rows()) {
            String desired = applied ? row.update().desiredReferentId() : row.update().expectedReferentId();
            Element expression = current.identified(identity(row.candidate().expression()));
            if (!(expression instanceof FeatureReferenceExpression reference) || reference.getReferent() == null
                    || !desired.equals(identity(reference.getReferent()))) {
                throw problem("The resulting expression does not reference the requested feature");
            }
        }
    }

    private static Map<String, Object> membershipDifferences(Index current, Prepared before,
            Map<String, String> expected, Map<String, String> observed) {
        Map<String, Set<String>> astOwners = new LinkedHashMap<>();
        for (Resolved row : before.rows()) {
            Set<Element> owned = Collections.newSetFromMap(new IdentityHashMap<>());
            collectReferences(row.value(), owned, new ArrayList<>(), new LinkedHashMap<>());
            for (Element element : owned) {
                astOwners.computeIfAbsent(identity(element), key -> new LinkedHashSet<>())
                        .add(row.update().attributeId());
            }
        }
        Set<String> all = new LinkedHashSet<>(expected.keySet());
        all.addAll(observed.keySet());
        List<Map<String, Object>> differences = new ArrayList<>();
        int changed = 0;
        for (String id : all) {
            if (java.util.Objects.equals(expected.get(id), observed.get(id))) { continue; }
            changed++;
            if (differences.size() >= 20) { continue; }
            List<Element> found = current.byId.getOrDefault(id, List.of());
            Membership membership = found.size() == 1 && found.get(0) instanceof Membership value ? value : null;
            Namespace owner = membership == null ? null : membership.getMembershipOwningNamespace();
            String originalTarget = before.membershipTargets().getOrDefault(id, "");
            String expectedTarget = expected.getOrDefault(id, "");
            String actualTarget = observed.getOrDefault(id, "");
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("membership_id", id);
            row.put("membership_kind", membership == null ? "unavailable" : membership.getClassType().getName());
            row.put("owner_id", owner == null ? "" : identity(owner));
            row.put("owner_qualified_name", owner == null ? "" : qualified(owner));
            row.put("owner_kind", owner == null ? "" : owner.getClassType().getName());
            row.put("initial_target_id", originalTarget);
            row.put("initial_target_name", before.targetNames().getOrDefault(originalTarget, current.targetName(originalTarget)));
            row.put("expected_target_id", expectedTarget);
            row.put("expected_target_name", before.targetNames().getOrDefault(expectedTarget, current.targetName(expectedTarget)));
            row.put("actual_target_id", actualTarget);
            row.put("actual_target_name", current.targetName(actualTarget));
            row.put("owning_membership", membership instanceof OwningMembership);
            row.put("return_parameter_membership", membership != null
                    && membership.getClassType().getName().endsWith(".ReturnParameterMembership"));
            row.put("planned_direct_membership", before.rows().stream()
                    .anyMatch(update -> identity(update.candidate().membership()).equals(id)));
            row.put("within_planned_value_ast", astOwners.containsKey(id));
            row.put("value_attribute_ids", new ArrayList<>(astOwners.getOrDefault(id, Set.of())));
            differences.add(row);
        }
        return Map.of("schema", "glue-cameo-expression-membership-differences-v1",
                "changed_memberships", changed, "reported_memberships", differences.size(),
                "expected_membership_count", expected.size(), "actual_membership_count", observed.size(),
                "differences", differences);
    }

    /** Read-only discovery, including unsupported shapes, to prepare identity-pinned plans. */
    public static Map<String, Object> inventory(Project project) {
        Index index = new Index(project);
        List<Map<String, Object>> attributes = new ArrayList<>();
        List<Map<String, Object>> parts = new ArrayList<>();
        Map<String, Integer> featureKinds = new LinkedHashMap<>();
        Map<String, Integer> expressionKinds = new LinkedHashMap<>();
        Map<String, Integer> expressionCounts = new LinkedHashMap<>();
        int valueFeatures = 0;
        for (Element element : index.elements()) {
            if (!(element instanceof Feature attribute) || !index.primary(attribute)) { continue; }
            featureKinds.merge(attribute.getClassType().getName(), 1, Integer::sum);
            if (attribute instanceof PartUsage && !qualified(attribute).isEmpty()) {
                parts.add(Map.of("element_id", identity(attribute), "qualified_name", qualified(attribute),
                        "owner_element_id", attribute.getOwner() == null ? "" : identity(attribute.getOwner())));
            }
            Expression value = FeatureValues.getOwnedFeatureValueExpression(attribute);
            if (value == null) { continue; }
            valueFeatures++;
            expressionKinds.merge(value.getClassType().getName(), 1, Integer::sum);
            Map<String, Integer> counts = new LinkedHashMap<>();
            List<Candidate> references = references(value, counts);
            counts.forEach((key, count) -> expressionCounts.merge(key, count, Integer::sum));
            if (references.isEmpty() && counts.getOrDefault("reference_expressions", 0) == 0) { continue; }
            List<Map<String, Object>> rows = new ArrayList<>();
            for (Candidate candidate : references) {
                Membership member = candidate.membership();
                Element referent = member.getMemberElement();
                Map<String, Object> row = new LinkedHashMap<>();
                row.put("expression_id", identity(candidate.expression()));
                row.put("membership_id", identity(member));
                row.put("membership_kind", member.getClassType().getName());
                row.put("member_element_id", referent == null ? "" : identity(referent));
                row.put("member_qualified_name", referent == null ? "" : qualified(referent));
                row.put("derived_referent_id", candidate.expression().getReferent() == null ? ""
                        : identity(candidate.expression().getReferent()));
                row.put("editable_nonowning_membership", supported(candidate));
                rows.add(row);
            }
            attributes.add(Map.of("attribute_id", identity(attribute), "attribute_qualified_name", qualified(attribute),
                    "attribute_effective_name", attribute.effectiveName() == null ? "" : attribute.effectiveName(),
                    "native_feature_kind", attribute.getClassType().getName(),
                    "owner_element_id", attribute.getOwner() == null ? "" : identity(attribute.getOwner()),
                    "owner_qualified_name", attribute.getOwner() == null ? "" : qualified(attribute.getOwner()),
                    "value_expression_id", identity(value), "value_expression_kind", value.getClassType().getName(),
                    "expression_counts", counts, "references", rows));
        }
        return Map.of("schema", "glue-cameo-expression-reference-inventory-v1", "attributes", attributes,
                "part_usages", parts, "diagnostics", Map.of("primary_feature_kinds", featureKinds,
                        "primary_features", featureKinds.values().stream().mapToInt(Integer::intValue).sum(),
                        "owned_value_features", valueFeatures, "owned_value_expression_kinds", expressionKinds,
                        "owned_expression_counts", expressionCounts, "reference_value_features", attributes.size()),
                "model_modified", false);
    }

    private static Set<String> diagramIds(Project project) {
        Set<String> result = new LinkedHashSet<>();
        for (var diagram : project.getDiagrams()) { result.add(diagram.getDiagram().getID()); }
        return Set.copyOf(result);
    }

    private static Map<String, Object> report(Prepared before, ExpressionReferenceUpdatePlan plan, boolean applied) {
        List<Map<String, Object>> changes = new ArrayList<>();
        for (Resolved row : before.rows()) {
            Map<String, Object> change = new LinkedHashMap<>();
            change.put("qualified_name", row.update().attributeQualifiedName());
            change.put("attribute_id", row.update().attributeId());
            change.put("value_expression_id", identity(row.value()));
            change.put("reference_expression_id", identity(row.candidate().expression()));
            change.put("membership_id", identity(row.candidate().membership()));
            change.put("expected_type", row.update().expectedReferentQualifiedName());
            change.put("desired_type", row.update().desiredReferentQualifiedName());
            change.put("expected_referent_id", row.update().expectedReferentId());
            change.put("desired_referent_id", row.update().desiredReferentId());
            change.put("changed", row.changed());
            changes.add(change);
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-expression-reference-update-report-v1");
        result.put("valid", true);
        result.put("description", plan.description());
        result.put("changes", changes);
        result.put("memberships_changed", before.changes());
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

    private static String qualified(Element element) {
        return element.getQualifiedName() == null ? "" : element.getQualifiedName();
    }

    private static IllegalArgumentException problem(String message) { return new IllegalArgumentException(message); }
    private record Candidate(FeatureReferenceExpression expression, Membership membership) { }
    private record Resolved(ExpressionReferenceUpdatePlan.Update update, Feature attribute, Expression value,
                            Candidate candidate, Feature desired, boolean changed) { }
    private record Prepared(List<Resolved> rows, Map<String, String> signatures,
                            Map<String, String> membershipTargets, Map<String, String> targetNames,
                            Set<String> diagrams) {
        int changes() { return (int) rows.stream().filter(Resolved::changed).count(); }
    }

    private static final class Index {
        final Map<String, List<Element>> byId = new LinkedHashMap<>();
        final Set<String> primaryOwnedIds = new LinkedHashSet<>();
        final Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());

        Index(Project project) {
            for (Namespace root : RootNamespaces.getRoots(project.getPrimaryProject())) { collect(root, true); }
            for (Namespace root : RootNamespaces.getAllRoots(project)) { collect(root, false); }
        }

        Element identified(String id) {
            List<Element> found = byId.getOrDefault(id, List.of());
            if (found.size() != 1) { throw problem("Expected one existing element with ID " + id); }
            return found.get(0);
        }

        List<Element> elements() { return byId.values().stream().flatMap(List::stream).toList(); }

        boolean primary(Element element) {
            return primaryOwnedIds.contains(identity(element));
        }

        Map<String, String> signatures() {
            Map<String, String> result = new LinkedHashMap<>();
            for (Element element : elements()) {
                if (!primary(element)) { continue; }
                String id = identity(element);
                if (result.containsKey(id)) { throw problem("Ambiguous primary-project semantic identity"); }
                Element owner = element instanceof Relationship relationship
                        ? relationship.getOwningRelatedElement() : element.getOwner();
                result.put(id, element.getClassType().getName() + "|" + String.valueOf(element.getDeclaredName())
                        + "|" + (owner == null ? "" : identity(owner)));
            }
            return result;
        }

        Map<String, String> membershipTargets() {
            Map<String, String> result = new LinkedHashMap<>();
            for (Element element : elements()) {
                if (primary(element) && element instanceof Membership membership) {
                    Element member = membership.getMemberElement();
                    result.put(identity(membership), member == null ? "" : identity(member));
                }
            }
            return result;
        }

        Map<String, String> membershipTargetNames() {
            Map<String, String> result = new LinkedHashMap<>();
            for (Element element : elements()) {
                if (primary(element) && element instanceof Membership membership
                        && membership.getMemberElement() != null) {
                    Element member = membership.getMemberElement();
                    result.put(identity(member), qualified(member));
                }
            }
            return result;
        }

        String targetName(String id) {
            List<Element> matches = byId.getOrDefault(id, List.of());
            return matches.size() == 1 ? qualified(matches.get(0)) : "";
        }

        void collect(Element element, boolean primaryOwned) {
            if (element instanceof Relationship relationship && relationship.isImplied()) { return; }
            if (!seen.add(element)) { return; }
            byId.computeIfAbsent(identity(element), key -> new ArrayList<>()).add(element);
            if (primaryOwned && !primaryOwnedIds.add(identity(element))) {
                throw problem("Ambiguous primary-project persistent identity");
            }
            for (Relationship child : element.getOwnedRelationship()) {
                if (!child.isImplied()) { collect(child, primaryOwned); }
            }
            if (element instanceof Relationship relationship) {
                for (Element child : relationship.getOwnedRelatedElement()) { collect(child, primaryOwned); }
            }
        }
    }
}
