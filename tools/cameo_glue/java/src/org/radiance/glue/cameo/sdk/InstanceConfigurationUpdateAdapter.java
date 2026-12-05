package org.radiance.glue.cameo.sdk;

import com.dassault_systemes.modeler.foundation.editing.CompositeCommand;
import com.dassault_systemes.modeler.foundation.editing.Editing;
import com.dassault_systemes.modeler.kerml.model.FeatureReferenceExpressions;
import com.dassault_systemes.modeler.kerml.model.Features;
import com.dassault_systemes.modeler.kerml.model.FeatureValues;
import com.dassault_systemes.modeler.kerml.model.LiteralExpressions;
import com.dassault_systemes.modeler.kerml.model.Parameters;
import com.dassault_systemes.modeler.kerml.model.RootNamespaces;
import com.dassault_systemes.modeler.kerml.model.Relationships;
import com.dassault_systemes.modeler.kerml.model.SequenceExpressions;
import com.dassault_systemes.modeler.kerml.model.Types;
import com.dassault_systemes.modeler.kerml.model.kerml.Element;
import com.dassault_systemes.modeler.kerml.model.kerml.Expression;
import com.dassault_systemes.modeler.kerml.model.kerml.Feature;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureChaining;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureMembership;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureReferenceExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.FeatureTyping;
import com.dassault_systemes.modeler.kerml.model.kerml.LiteralExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.Membership;
import com.dassault_systemes.modeler.kerml.model.kerml.Namespace;
import com.dassault_systemes.modeler.kerml.model.kerml.OperatorExpression;
import com.dassault_systemes.modeler.kerml.model.kerml.OwningMembership;
import com.dassault_systemes.modeler.kerml.model.kerml.Relationship;
import com.dassault_systemes.modeler.kerml.model.kerml.Type;
import com.dassault_systemes.modeler.sysml.model.ElementsFactory;
import com.dassault_systemes.modeler.sysml.model.sysml.PartDefinition;
import com.dassault_systemes.modeler.sysml.model.sysml.BindingConnectorAsUsage;
import com.dassault_systemes.modeler.sysml.model.sysml.PartUsage;
import com.dassault_systemes.modeler.sysml.model.sysml.Usage;
import com.dassault_systemes.modeler.sysml.model.sysml.ViewUsage;
import com.nomagic.magicdraw.core.Project;
import com.nomagic.magicdraw.core.ProjectUtilities;

import java.util.ArrayDeque;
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

import org.radiance.glue.cameo.InstanceConfigurationUpdatePlan;
import org.radiance.glue.cameo.Json;

/** Supported Refresh1 edits to instance values, references and explicitly identified parts.
 * Never synchronizes replacement text, changes a used-project definition or edits presentations.
 */
public final class InstanceConfigurationUpdateAdapter {
    /** Read-only saved primary instances, including local value-expression and file-resource references. */
    public static Map<String, Object> inventory(Project project) { return inventory(project, message -> { }); }

    public static Map<String, Object> inventory(Project project, java.util.function.Consumer<String> progress) {
        long[] pulse = {0, System.nanoTime()};
        Runnable tick = () -> {
            pulse[0]++;
            if ((pulse[0] & 31) != 0) { return; }
            long now = System.nanoTime();
            if (now - pulse[1] >= 100_000_000L) {
                pulse[1] = now;
                progress.accept("Reading instance inputs and references: " + pulse[0]);
            }
        };
        List<Map<String, Object>> parts = new ArrayList<>();
        walk(RootNamespaces.getRoots(project.getPrimaryProject()), element -> {
            tick.run();
            if (!(element instanceof PartUsage part)) { return; }
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("element_id", identity(part)); row.put("qualified_name", qualified(part));
            row.put("declared_name", part.getDeclaredName()); row.put("effective_name", part.effectiveName());
            row.put("is_reference", part.isReference()); row.put("owner_id", id(owner(part)));
            row.put("types", part.getType().stream().map(InstanceConfigurationUpdateAdapter::qualified).toList());
            List<Map<String, Object>> features = new ArrayList<>();
            for (Feature feature : part.getOwnedFeature()) {
                tick.run();
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("element_id", identity(feature)); item.put("qualified_name", qualified(feature));
                item.put("declared_name", feature.getDeclaredName()); item.put("effective_name", feature.effectiveName());
                item.put("kind", feature.getClassType().getName()); item.put("owner_id", id(owner(feature)));
                item.put("redefined_features", feature.getOwnedRedefinition().stream().map(link -> {
                    Feature base = link.getRedefinedFeature();
                    return Map.of("element_id", id(base), "qualified_name", qualified(base));
                }).toList());
                Expression expression = FeatureValues.getValueExpression(feature);
                item.put("expression_id", id(expression));
                item.put("expression_kind", expression == null ? "" : expression.getClassType().getName());
                List<Map<String, Object>> referents = new ArrayList<>(); Set<String> captured = new LinkedHashSet<>();
                if (expression != null) {
                    walk(List.of(expression), value -> {
                        tick.run();
                        List<Element> targets = new ArrayList<>();
                        if (value instanceof FeatureReferenceExpression reference && reference.getReferent() != null) {
                            targets.add(reference.getReferent());
                        }
                        if (value instanceof Relationship relationship) { targets.addAll(relationship.getTarget()); }
                        for (Element target : targets) {
                            if (target instanceof Feature && captured.add(identity(target))) {
                                referents.add(Map.of("element_id", identity(target), "qualified_name", qualified(target),
                                        "effective_name", string(((Feature) target).effectiveName()), "kind", target.getClassType().getName()));
                            }
                        }
                    });
                }
                item.put("expression_referenced_features", referents);
                try { item.put("value", literalValue(expression, part)); }
                catch (RuntimeException | StackOverflowError unsupported) { item.put("value_unavailable", string(unsupported.getMessage())); }
                if (feature instanceof PartUsage reference && reference.isReference()) {
                    try { item.put("reference_targets", referenceTargets(feature, part)); }
                    catch (RuntimeException | StackOverflowError unsupported) { item.put("reference_targets_unavailable", string(unsupported.getMessage())); }
                }
                features.add(item);
            }
            row.put("owned_features", features); parts.add(row);
        });
        return Map.of("schema", "glue-cameo-instance-configuration-inventory-v1", "scope", "saved-primary-owned-part-usages",
                "read_only", true, "parts", parts);
    }

    public Map<String, Object> preview(Project project, InstanceConfigurationUpdatePlan plan) {
        ModelEdits.requireIdle(project);
        return report(plan, prepare(project, plan), false, Map.of());
    }

    public Map<String, Object> apply(Project project, InstanceConfigurationUpdatePlan plan) {
        Editing editing = ModelEdits.requireIdle(project);
        Prepared preview = prepare(project, plan);
        CompositeCommand previous = editing.getCommandForUndo();
        String commandName = "Glue instance configuration update " + UUID.randomUUID();
        String restoreName = commandName + " - retain names";
        Prepared[] active = new Prepared[1];
        Map<String, PartUsage> created = new LinkedHashMap<>();
        try {
            editing.execute(commandName, () -> {
                Prepared before = prepare(project, plan);
                active[0] = before;
                ElementsFactory factory = ElementsFactory.get(project);
                // Create every declared object before resolving references between new objects.
                for (Resolved row : before.rows()) {
                    if (!row.spec().created()) { continue; }
                    PartUsage part = factory.createPartUsage();
                    part.setIsReference(false);
                    FeatureMembership membership = factory.createFeatureMembership();
                    membership.setOwningType(row.parent());
                    membership.setOwnedMemberFeature(part);
                    FeatureTyping typing = factory.createFeatureTyping();
                    typing.setTypedFeature(part);
                    typing.setType(row.desired());
                    typing.setOwningRelatedElement(part);
                    part.setDeclaredName(row.spec().name());
                    created.put(row.spec().key(), part);
                }
                for (Resolved row : before.rows()) {
                    PartUsage part = instance(row, created);
                    for (Feature feature : row.removed()) { feature.getOwningMembership().dispose(); }
                    if (row.typing() != null && !row.spec().expectedType().equals(row.spec().desiredType())) {
                        row.typing().setType(row.desired());
                    }
                    if (!row.spec().created()) { part.setDeclaredName(before.names().get(identity(part))); }
                    for (InstanceConfigurationUpdatePlan.Input input : row.spec().inputs()) {
                        Feature declaration = desiredFeature(row, input.name());
                        Object nativeValue = InstanceConfigurationUpdatePlan.nativeValue(input.value());
                        if (nativeValue instanceof List<?> values && values.isEmpty()) {
                            FeatureValues.setValue(part, declaration, null);
                        } else if (nativeValue instanceof List<?> values) {
                            List<Expression> leaves = values.stream().map(value -> LiteralExpressions.createExpression(value, part)).toList();
                            FeatureValues.setValue(part, declaration, balancedSequence(leaves));
                        } else { FeatureValues.setValue(part, declaration, nativeValue); }
                    }
                    for (InstanceConfigurationUpdatePlan.Reference reference : row.spec().references()) {
                        Feature declaration = desiredFeature(row, reference.name());
                        Feature old = effectiveFeature(part, reference.name());
                        if (old != null && old.getOwningType() == part && old.getOwnedReferenceSubsetting() != null) {
                            old.getOwnedReferenceSubsetting().dispose();
                        }
                        List<Expression> expressions = new ArrayList<>();
                        for (InstanceConfigurationUpdatePlan.Target target : reference.targets()) {
                            Feature destination = target.newPartKey() == null
                                    ? before.index().feature(target.elementId()) : created.get(target.newPartKey());
                            if (destination == null) { throw problem("A declared reference destination was not created"); }
                            expressions.add(FeatureReferenceExpressions.create(destination));
                        }
                        Expression value = expressions.isEmpty() ? null : balancedSequence(expressions);
                        FeatureValues.setValue(part, declaration, value);
                        if (declaration instanceof PartUsage declaredPart) {
                            Feature assigned = requiredFeature(part, reference.name());
                            if (!(assigned instanceof Usage assignedUsage)) {
                                throw problem("A part-reference assignment did not retain its usage semantics: " + reference.name());
                            }
                            // The SDK value helper can create a composed PartUsage redefinition by default.
                            // ReferenceUsage refinements are also valid; preserve the declared reference flag.
                            if (assigned.getOwningType() == part && assignedUsage.isReference() != declaredPart.isReference()) {
                                assignedUsage.setIsReference(declaredPart.isReference());
                            }
                            if (assignedUsage.isReference() != declaredPart.isReference()) {
                                throw problem("The assigned reference kind differs from its declaration: " + reference.name());
                            }
                        }
                    }
                }
                for (ResolvedRelationship row : before.relationships()) {
                    Element destination = row.spec().targets().get(0).newPartKey() == null ? row.destination()
                            : created.get(row.spec().targets().get(0).newPartKey());
                    if (destination == null || !Relationships.setTarget(row.relationship(), destination)
                            || Relationships.getTarget(row.relationship()) != destination) {
                        throw problem("The public API could not set the explicitly planned FeatureChaining target: " + row.spec().elementId());
                    }
                }
                // The planned surviving references are redirected before any obsolete object is disposed.
                requireNoIncoming(graph(new Index(project)), before.removedIds(), Set.of());
                for (ResolvedBindingRemoval removal : before.removedBindings()) { removal.membership().dispose(); }
                for (ResolvedRemoval removal : before.removals()) { removal.membership().dispose(); }
            });
            Prepared before = active[0];
            if (before == null) { throw problem("The instance update command did not run"); }
            CompositeCommand committed = editing.getCommandForUndo();
            if (committed == null || committed == previous || !commandName.equals(committed.getName())) {
                throw problem("The instance update was not recorded as its own undo command");
            }
            // Cameo can apply its default-name policy after a type edit finishes.
            List<PartUsage> renamed = before.rows().stream().map(row -> instance(row, created))
                    .filter(part -> !Objects.equals(expectedName(before, created, part), part.getDeclaredName())).toList();
            if (!renamed.isEmpty()) {
                editing.execute(restoreName, () -> renamed.forEach(part -> part.setDeclaredName(expectedName(before, created, part))));
                verify(project, before, created);
                editing.compactHistoryUntil(committed);
                CompositeCommand merged = editing.getCommandForUndo();
                if (merged == null || merged == previous || !merged.wasExecuted()) { throw problem("Name preservation could not be grouped for Undo"); }
                merged.setName(commandName);
            }
            verify(project, before, created);
            Map<String, Object> result = report(plan, before, true, created);
            result.put("undo_command", commandName);
            result.put("save_required", true);
            result.put("retained_instance_ids_preserved", true);
            result.put("explicitly_removed_part_ids", before.removals().stream().map(value -> value.spec().elementId()).toList());
            result.put("existing_view_ids_preserved", true);
            result.put("outside_plan_graph_preserved", true);
            result.put("textual_import_or_export_performed", false);
            return result;
        } catch (RuntimeException | StackOverflowError failure) {
            Prepared before = active[0] == null ? preview : active[0];
            try {
                CompositeCommand head = editing.getCommandForUndo();
                int undone = 0;
                while (head != null && head != previous && undone < 2
                        && (commandName.equals(head.getName()) || restoreName.equals(head.getName()))) {
                    if (editing.isBusy() || editing.getCommandForAppending() != null) { throw problem("The instance command has not finished"); }
                    editing.undo(); undone++; head = editing.getCommandForUndo();
                }
                if (head != previous) { throw problem("The command history did not return to its initial state"); }
                Graph restored = graph(new Index(project));
                if (!before.graph().equals(restored)) { throw problem("The original saved-containment graph was not restored"); }
            } catch (RuntimeException | StackOverflowError rollback) {
                failure.addSuppressed(rollback);
                throw new IllegalStateException("Instance update failed and automatic undo could not be confirmed. Leave the project unsaved. "
                        + failure.getMessage(), failure);
            }
            throw new IllegalStateException("Instance update failed; the original model state was verified. " + failure.getMessage(), failure);
        }
    }

    private static Prepared prepare(Project project, InstanceConfigurationUpdatePlan plan) {
        Map<String, Object> primary = Json.object(ProjectUsageInventory.capture(project).get("primary"));
        plan.inspectProject(string(primary.get("project_id")), string(primary.get("version")), string(primary.get("save_id")));
        Index index = new Index(project);
        List<Resolved> rows = new ArrayList<>();
        List<ResolvedRemoval> removals = new ArrayList<>();
        List<ResolvedRelationship> relationships = new ArrayList<>();
        List<ResolvedBindingRemoval> removedBindings = new ArrayList<>();
        Map<String, String> names = new LinkedHashMap<>();
        Set<String> mutable = new LinkedHashSet<>();
        Set<String> removedIds = new LinkedHashSet<>();
        Set<String> createdNames = new LinkedHashSet<>();
        for (InstanceConfigurationUpdatePlan.Part spec : plan.parts()) {
            PartDefinition desired = index.definition(spec.desiredType());
            PartUsage part = null;
            Type parent = null;
            FeatureTyping typing = null;
            List<Feature> removed = new ArrayList<>();
            if (spec.created()) {
                Element owner = index.primary(spec.parentId());
                editable(owner);
                if (!(owner instanceof Type type) || !spec.parentQualifiedName().equals(qualified(owner))) {
                    throw problem("The new part's parent kind or qualified name changed: " + spec.parentId());
                }
                parent = type;
                if (parent.getOwnedMember().stream().anyMatch(value -> spec.name().equals(value.getDeclaredName()))
                        || !createdNames.add(spec.parentId() + "\n" + spec.name())) {
                    throw problem("A part with the proposed local name already exists: " + spec.name());
                }
            } else {
                Element target = index.primary(spec.elementId());
                editable(target);
                if (!(target instanceof PartUsage usage)) { throw problem("Expected a captured primary PartUsage: " + spec.elementId()); }
                OwningMembership ownership = usage.getOwningMembership();
                boolean primaryOwned = ownership != null && ownership.getOwnedMemberElement() == usage
                        && index.primaryElements.get(identity(ownership)) == ownership;
                InstanceConfigurationUpdatePlan.inspectExistingPart(spec, target.getClassType().getName(), qualified(target),
                        usage.getType().stream().map(InstanceConfigurationUpdateAdapter::qualified).toList(), primaryOwned);
                editable(ownership);
                part = usage;
                names.put(identity(part), part.getDeclaredName());
                if (!spec.expectedType().equals(spec.desiredType())) {
                    List<FeatureTyping> explicit = part.getOwnedTyping().stream().filter(value -> !value.isImplied()).toList();
                    if (explicit.size() != 1 || !spec.expectedType().equals(qualified(explicit.get(0).getType()))) {
                        throw problem("Retyping requires exactly one captured explicit owned typing: " + spec.qualifiedName());
                    }
                    typing = explicit.get(0);
                    editable(typing); mutable.add(identity(typing));
                }
                for (InstanceConfigurationUpdatePlan.RemoveFeature removal : spec.removeFeatures()) {
                    Element value = removal.elementId() == null ? effectiveFeature(part, removal.expectedName()) : index.primary(removal.elementId());
                    if (!(value instanceof Feature feature) || feature.getOwningType() != part
                            || !removal.expectedName().equals(feature.effectiveName())
                            || feature instanceof PartUsage child && !child.isReference()) {
                        throw problem("Only an explicitly captured owned input/reference feature can be removed: " + removal.expectedName());
                    }
                    if (removal.valueGuard() && !InstanceConfigurationUpdatePlan.sameValue(removal.expectedValue(),
                            literalValue(FeatureValues.getValueExpression(feature), part))) {
                        throw problem("The removed input's expected value changed: " + removal.expectedName());
                    }
                    if (removal.expectedTargets() != null && !removal.expectedTargets().equals(referenceTargets(feature, part))) {
                        throw problem("The removed reference's expected targets changed: " + removal.expectedName());
                    }
                    editable(feature);
                    OwningMembership membership = feature.getOwningMembership();
                    if (membership == null) { throw problem("A removed feature has no owning membership"); }
                    editable(membership);
                    removed.add(feature);
                    removedIds.addAll(ownedIds(membership));
                }
                if (typing != null) {
                    for (Feature own : part.getOwnedFeature()) {
                        if (removed.contains(own)) { continue; }
                        for (var redefinition : own.getOwnedRedefinition()) {
                            Feature base = redefinition.getRedefinedFeature();
                            Type owner = base == null ? null : base.getOwningType();
                            if (owner != null && owner != desired && !Types.specializes(desired, owner)) {
                                throw problem("An incompatible owned redefinition must be explicitly removed before retyping: "
                                        + identity(own) + " " + own.effectiveName());
                            }
                        }
                    }
                }
            }
            Map<String, Feature> declarations = new LinkedHashMap<>();
            for (InstanceConfigurationUpdatePlan.Input input : spec.inputs()) {
                Feature declaration = requiredFeature(desired, input.name());
                declarations.put(input.name(), declaration);
                Feature current = part == null ? null : effectiveFeature(part, input.name());
                Object before = current == null ? null : literalValue(FeatureValues.getValueExpression(current), part);
                if (!InstanceConfigurationUpdatePlan.sameValue(input.expected(), before)) {
                    throw problem("The expected input value changed: " + spec.key() + "." + input.name());
                }
                allowOwnedValue(index, part, current, mutable);
            }
            for (InstanceConfigurationUpdatePlan.Reference reference : spec.references()) {
                Feature declaration = requiredFeature(desired, reference.name());
                if (!(declaration instanceof PartUsage ref) || !ref.isReference()) {
                    throw problem("A native part-reference declaration is required: " + reference.name());
                }
                declarations.put(reference.name(), declaration);
                Feature current = part == null ? null : effectiveFeature(part, reference.name());
                List<String> before = referenceTargets(current, part);
                if (!before.equals(reference.expectedTargets())) {
                    throw problem("The expected reference targets changed: " + spec.key() + "." + reference.name());
                }
                allowOwnedValue(index, part, current, mutable);
                for (InstanceConfigurationUpdatePlan.Target destination : reference.targets()) {
                    if (destination.newPartKey() != null) { continue; }
                    Feature value = index.feature(destination.elementId());
                    if (!destination.qualifiedName().equals(qualified(value))) { throw problem("A reference destination's qualified name changed"); }
                }
            }
            rows.add(new Resolved(spec, part, parent, desired, typing, List.copyOf(removed),
                    removed.stream().map(InstanceConfigurationUpdateAdapter::identity).toList(), Map.copyOf(declarations)));
        }
        for (InstanceConfigurationUpdatePlan.RemovePart spec : plan.removeParts()) {
            Element target = index.primary(spec.elementId()); editable(target);
            if (!(target instanceof PartUsage part) || !spec.qualifiedName().equals(qualified(part))
                    || part.getType().stream().noneMatch(type -> spec.expectedType().equals(qualified(type)))) {
                throw problem("The removed leaf part's identity, name, owner or type changed: " + spec.elementId());
            }
            for (Feature feature : part.getOwnedFeature()) {
                if (feature instanceof PartUsage child && child.isComposite()) { throw problem("Only leaf parts without owned composed children can be removed"); }
            }
            for (Map.Entry<String, Object> guard : spec.expectedInputs().entrySet()) {
                Feature feature = requiredFeature(part, guard.getKey());
                if (!InstanceConfigurationUpdatePlan.sameValue(guard.getValue(), literalValue(FeatureValues.getValueExpression(feature), part))) {
                    throw problem("The removed part's expected input value changed: " + spec.qualifiedName() + "." + guard.getKey());
                }
            }
            for (Map.Entry<String, List<String>> guard : spec.expectedReferences().entrySet()) {
                Feature feature = requiredFeature(part, guard.getKey());
                if (!guard.getValue().equals(referenceTargets(feature, part))) {
                    throw problem("The removed part's expected reference targets changed: " + spec.qualifiedName() + "." + guard.getKey());
                }
            }
            OwningMembership membership = part.getOwningMembership();
            Element actualOwner = membership == null ? null : membership.getMembershipOwningNamespace();
            if (membership == null || membership.getOwnedMemberElement() != part
                    || index.primaryElements.get(identity(membership)) != membership
                    || !spec.ownerId().equals(id(actualOwner)) || !spec.ownerQualifiedName().equals(qualified(actualOwner))) {
                throw problem("The removed leaf part's owning membership or namespace changed");
            }
            editable(membership);
            removedIds.addAll(ownedIds(membership)); removals.add(new ResolvedRemoval(spec, part, membership));
        }
        for (InstanceConfigurationUpdatePlan.RemoveRelationship spec : plan.removeRelationships()) {
            Element element = index.primary(spec.elementId()); editable(element);
            if (!(element instanceof BindingConnectorAsUsage binding) || binding.isImplied()) {
                throw problem("An explicit native BindingConnectorAsUsage is required: " + spec.elementId());
            }
            InstanceConfigurationUpdatePlan.inspectRelationshipState(spec.expectedKind(), spec.expectedSourceIds(), spec.expectedTargetIds(),
                    element.getClassType().getName(), binding.getSource().stream().map(InstanceConfigurationUpdateAdapter::identity).toList(),
                    binding.getTarget().stream().map(InstanceConfigurationUpdateAdapter::identity).toList());
            OwningMembership membership = binding.getOwningMembership();
            Element actualOwner = membership == null ? null : membership.getMembershipOwningNamespace();
            if (membership == null || !spec.membershipId().equals(identity(membership)) || membership.getOwnedMemberElement() != binding
                    || !spec.ownerId().equals(id(actualOwner)) || !spec.ownerQualifiedName().equals(qualified(actualOwner))) {
                throw problem("The removed binding's owning membership or namespace changed: " + spec.elementId());
            }
            editable(membership); editable(actualOwner);
            removedIds.addAll(ownedIds(membership)); removedBindings.add(new ResolvedBindingRemoval(spec, membership));
        }
        for (Resolved row : rows) {
            if (row.parent() != null && removedIds.contains(identity(row.parent()))) { throw problem("A new part cannot be added below a removed part"); }
            for (InstanceConfigurationUpdatePlan.Reference reference : row.spec().references()) {
                for (InstanceConfigurationUpdatePlan.Target destination : reference.targets()) {
                    if (destination.elementId() != null && removedIds.contains(destination.elementId())) {
                        throw problem("A desired reference cannot target a removed part/feature");
                    }
                }
            }
        }
        for (InstanceConfigurationUpdatePlan.RelationshipTarget spec : plan.relationshipTargets()) {
            Element element = index.primary(spec.elementId()); editable(element);
            if (!(element instanceof FeatureChaining relationship) || relationship.isImplied()) {
                throw problem("An explicit native FeatureChaining is required: " + spec.elementId());
            }
            InstanceConfigurationUpdatePlan.inspectRelationshipState(spec.expectedKind(), spec.expectedSourceIds(), spec.expectedTargetIds(),
                    element.getClassType().getName(), relationship.getSource().stream().map(InstanceConfigurationUpdateAdapter::identity).toList(),
                    relationship.getTarget().stream().map(InstanceConfigurationUpdateAdapter::identity).toList());
            if (Relationships.getTarget(relationship) != relationship.getTarget().get(0)) {
                throw problem("The public relationship target differs from its target collection: " + spec.elementId());
            }
            if (removedIds.contains(spec.elementId()) || spec.expectedSourceIds().stream().anyMatch(removedIds::contains)) {
                throw problem("A relationship target edit must retain its source and owning relationship");
            }
            InstanceConfigurationUpdatePlan.Target requested = spec.targets().get(0);
            Feature destination = null;
            if (requested.newPartKey() == null) {
                destination = index.anyFeature(requested.elementId());
                if (!requested.qualifiedName().equals(qualified(destination)) || removedIds.contains(identity(destination))) {
                    throw problem("The planned relationship destination name changed or is being removed");
                }
            }
            if (mutable.contains(spec.elementId())) { throw problem("A relationship cannot be edited both directly and through another planned value/type edit"); }
            mutable.add(spec.elementId());
            relationships.add(new ResolvedRelationship(spec, relationship, destination, element.getDeclaredName(), id(owner(element))));
        }
        mutable.addAll(removedIds);
        Graph before = graph(index);
        requireNoIncoming(before, removedIds, mutable);
        return new Prepared(index, List.copyOf(rows), List.copyOf(removals), List.copyOf(relationships), List.copyOf(removedBindings), before,
                Set.copyOf(mutable), Set.copyOf(removedIds), names);
    }

    private static void requireNoIncoming(Graph graph, Set<String> removed, Set<String> plannedMutable) {
        for (Map.Entry<String, Node> row : graph.nodes().entrySet()) {
            if (removed.contains(row.getKey()) || plannedMutable.contains(row.getKey())) { continue; }
            if (row.getValue().references().stream().anyMatch(removed::contains)) {
                throw problem("An element outside the explicit update still references a part/feature selected for removal: " + row.getKey());
            }
        }
    }

    private static void allowOwnedValue(Index index, PartUsage part, Feature feature, Set<String> allowed) {
        if (feature == null || part == null || feature.getOwningType() != part) { return; }
        if (index.primaryElements.get(identity(feature)) != feature) { throw problem("An assigned input is not owned in the primary project"); }
        var value = FeatureValues.getOwnedFeatureValue(feature);
        if (value != null) { allowed.addAll(ownedIds(value)); }
        var reference = feature.getOwnedReferenceSubsetting();
        if (reference != null) { allowed.addAll(ownedIds(reference)); }
    }

    private static Feature desiredFeature(Resolved row, String name) {
        Feature result = row.declarations().get(name);
        if (result == null) { throw problem("Unplanned feature assignment: " + name); }
        return result;
    }

    private static void verify(Project project, Prepared before, Map<String, PartUsage> created) {
        Index after = new Index(project);
        Graph actual = graph(after);
        InstanceConfigurationUpdatePlan.inspectProtected(before.graph().nodes(), actual.nodes(), before.mutable(), before.removedIds());
        if (!before.graph().views().equals(actual.views())) { throw problem("The persisted study view identities changed"); }
        Set<String> containers = new LinkedHashSet<>();
        for (Resolved row : before.rows()) { containers.add(identity(instance(row, created))); }
        for (String id : actual.nodes().keySet()) {
            if (before.graph().nodes().containsKey(id)) { continue; }
            Element value = after.primaryElements.get(id);
            if (value instanceof OwningMembership membership && created.values().contains(membership.getOwnedMemberElement())) { continue; }
            if (!inside(value, containers)) { throw problem("An unplanned element was created outside the updated instances: " + id); }
        }
        for (ResolvedRelationship row : before.relationships()) {
            Relationship relationship = row.relationship();
            Element destination = row.spec().targets().get(0).newPartKey() == null ? row.destination()
                    : created.get(row.spec().targets().get(0).newPartKey());
            if (after.primaryElements.get(row.spec().elementId()) != relationship
                    || !row.spec().expectedKind().equals(relationship.getClassType().getName())
                    || !Objects.equals(row.declaredName(), relationship.getDeclaredName()) || !row.ownerId().equals(id(owner(relationship)))
                    || !row.spec().expectedSourceIds().equals(relationship.getSource().stream().map(InstanceConfigurationUpdateAdapter::identity).toList())
                    || !relationship.getTarget().equals(List.of(destination)) || Relationships.getTarget(relationship) != destination) {
                throw problem("A planned relationship edit changed more than its explicit target: " + row.spec().elementId());
            }
        }
        for (Resolved row : before.rows()) {
            PartUsage part = instance(row, created);
            if (after.primaryElements.get(identity(part)) != part) { throw problem("An instance identity was lost"); }
            if (!Objects.equals(expectedName(before, created, part), part.getDeclaredName())) { throw problem("An instance's persisted declared name changed"); }
            if (part.getType().stream().noneMatch(type -> row.spec().desiredType().equals(qualified(type)))) {
                throw problem("The resulting instance type differs: " + row.spec().key());
            }
            if (row.spec().created() && (part.getOwningType() != row.parent() || part.isReference())) {
                throw problem("A new part's owner or composition kind differs");
            }
            for (InstanceConfigurationUpdatePlan.Input input : row.spec().inputs()) {
                Feature feature = requiredFeature(part, input.name());
                if (feature.getOwningType() != part
                        || !InstanceConfigurationUpdatePlan.sameValue(input.value(), literalValue(FeatureValues.getValueExpression(feature), part))) {
                    throw problem("The resulting owned input value differs: " + row.spec().key() + "." + input.name());
                }
            }
            for (InstanceConfigurationUpdatePlan.Reference reference : row.spec().references()) {
                List<String> expected = reference.targets().stream().map(value -> value.newPartKey() == null
                        ? value.elementId() : identity(created.get(value.newPartKey()))).toList();
                Feature feature = requiredFeature(part, reference.name());
                Feature declaration = desiredFeature(row, reference.name());
                if (declaration instanceof PartUsage declared
                        && (!(feature instanceof Usage referenceUsage) || referenceUsage.isReference() != declared.isReference())) {
                    throw problem("The resulting reference kind differs: " + row.spec().key() + "." + reference.name());
                }
                if (!expected.equals(referenceTargets(feature, part))) {
                    throw problem("The resulting reference sequence differs: " + row.spec().key() + "." + reference.name());
                }
            }
        }
    }

    private static String expectedName(Prepared before, Map<String, PartUsage> created, PartUsage part) {
        if (before.names().containsKey(identity(part))) { return before.names().get(identity(part)); }
        for (Resolved row : before.rows()) { if (row.spec().created() && created.get(row.spec().key()) == part) { return row.spec().name(); } }
        throw problem("The instance has no captured name");
    }

    private static boolean inside(Element value, Set<String> containers) {
        Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        for (Element current = value; current != null && seen.add(current); current = owner(current)) {
            if (containers.contains(identity(current))) { return true; }
        }
        return false;
    }
    private static PartUsage instance(Resolved row, Map<String, PartUsage> created) {
        PartUsage value = row.spec().created() ? created.get(row.spec().key()) : row.part();
        if (value == null) { throw problem("A declared instance is missing"); }
        return value;
    }
    private static Feature requiredFeature(Type context, String name) {
        Feature result = effectiveFeature(context, name);
        if (result == null) { throw problem("The selected type has no unique feature named " + name + ": " + qualified(context)); }
        return result;
    }
    private static Feature effectiveFeature(Type context, String name) {
        Map<String, Feature> matches = new LinkedHashMap<>();
        for (Feature feature : context.getFeature()) {
            if (!name.equals(feature.effectiveName())) { continue; }
            Feature redefined = Features.getRedefiningFeatureInType(feature, context);
            Feature effective = redefined == null ? feature : redefined;
            matches.put(identity(effective), effective);
        }
        if (matches.size() > 1) { throw problem("Ambiguous inherited feature: " + name); }
        return matches.isEmpty() ? null : matches.values().iterator().next();
    }

    private static Object literalValue(Expression expression, Element context) {
        if (expression == null) { return null; }
        List<Object> values = new ArrayList<>();
        for (Expression value : sequence(expression)) {
            List<Element> evaluated;
            if (value instanceof LiteralExpression) { evaluated = List.of(value); }
            else {
                if (!value.isModelLevelEvaluable()) { throw problem("The existing input expression is not model-level evaluable"); }
                evaluated = value.evaluate(context);
                if (evaluated.isEmpty()) { throw problem("An input expression did not resolve to a value"); }
            }
            for (Element result : evaluated) {
                if (!(result instanceof LiteralExpression literal)) { throw problem("An input expression resolved to an unsupported nonliteral/quantity value"); }
                Object scalar = LiteralExpressions.getValue(literal);
                if (scalar == null || scalar instanceof Number number && !Double.isFinite(number.doubleValue())) { throw problem("Unsupported literal input value"); }
                values.add(scalar);
            }
        }
        return values.size() == 1 ? values.get(0) : List.copyOf(values);
    }

    private static List<String> referenceTargets(Feature feature, Element context) {
        if (feature == null) { return List.of(); }
        Expression expression = FeatureValues.getValueExpression(feature);
        if (expression == null) {
            var reference = feature.getOwnedReferenceSubsetting();
            return reference == null || reference.getReferencedFeature() == null ? List.of() : List.of(identity(reference.getReferencedFeature()));
        }
        List<String> result = new ArrayList<>();
        for (Expression value : sequence(expression)) {
            if (value instanceof FeatureReferenceExpression ref && ref.getReferent() != null) {
                result.add(identity(ref.getReferent().getFeatureTarget()));
            } else {
                if (!value.isModelLevelEvaluable()) { throw problem("A reference expression is not model-level evaluable"); }
                List<Element> evaluated = value.evaluate(context);
                if (evaluated.isEmpty()) { throw problem("A reference expression resolved to no target"); }
                for (Element target : evaluated) {
                    if (!(target instanceof Feature destination)) { throw problem("A reference did not resolve to a feature occurrence"); }
                    result.add(identity(destination.getFeatureTarget()));
                }
            }
        }
        return List.copyOf(result);
    }

    private static Expression balancedSequence(List<Expression> expressions) {
        // The two-argument documented helper makes one comma node, avoiding its N-argument left fold.
        return InstanceConfigurationUpdatePlan.balancedSequence(expressions,
                (left, right) -> SequenceExpressions.createCommaOperatorExpression(left, right));
    }

    /** Owned input operands exclude the native return parameter; both N-ary and nested commas are ordered. */
    static List<Expression> sequence(Expression root) {
        return InstanceConfigurationUpdatePlan.orderedLeaves(root, value -> {
            if (!(value instanceof OperatorExpression operator) || !SequenceExpressions.isCommaOperatorExpression(value)) { return null; }
            List<Expression> expressions = new ArrayList<>();
            for (Feature parameter : Parameters.getOwnedInputParameters(operator)) {
                Expression expression = FeatureValues.getOwnedFeatureValueExpression(parameter);
                if (expression == null) { throw problem("An expression sequence has an unset input parameter"); }
                expressions.add(expression);
            }
            return expressions;
        });
    }

    private static Map<String, Object> report(InstanceConfigurationUpdatePlan plan, Prepared before,
            boolean applied, Map<String, PartUsage> created) {
        List<Map<String, Object>> changes = new ArrayList<>();
        for (Resolved row : before.rows()) {
            Map<String, Object> value = new LinkedHashMap<>();
            value.put("qualified_name", row.spec().created() ? row.spec().parentQualifiedName() + "::" + row.spec().name() : row.spec().qualifiedName());
            value.put("key", row.spec().key()); value.put("expected_type", row.spec().expectedType());
            value.put("desired_type", row.spec().desiredType()); value.put("kind", row.spec().created() ? "new part usage" : "instance configuration");
            value.put("inputs", row.spec().inputs().stream().map(InstanceConfigurationUpdatePlan.Input::name).toList());
            value.put("references", row.spec().references().stream().map(InstanceConfigurationUpdatePlan.Reference::name).toList());
            value.put("removed_feature_ids", row.removedFeatureIds());
            value.put("changed", true);
            if (applied) { value.put("element_id", identity(instance(row, created))); }
            changes.add(value);
        }
        for (ResolvedRemoval removal : before.removals()) {
            changes.add(Map.of("qualified_name", removal.spec().qualifiedName(), "element_id", removal.spec().elementId(),
                    "expected_type", removal.spec().expectedType(), "desired_type", "<removed>", "kind", "remove leaf part", "changed", true));
        }
        for (ResolvedRelationship row : before.relationships()) {
            Map<String, Object> value = new LinkedHashMap<>();
            value.put("qualified_name", "relationship " + row.spec().elementId()); value.put("element_id", row.spec().elementId());
            value.put("expected_type", row.spec().expectedKind()); value.put("desired_type", row.spec().expectedKind());
            value.put("kind", "FeatureChaining target"); value.put("changed", true);
            value.put("expected_source_ids", row.spec().expectedSourceIds()); value.put("expected_target_ids", row.spec().expectedTargetIds());
            value.put("desired_target", row.spec().targets().get(0).newPartKey() == null ? row.spec().targets().get(0).elementId()
                    : "new:" + row.spec().targets().get(0).newPartKey());
            changes.add(value);
        }
        for (ResolvedBindingRemoval row : before.removedBindings()) {
            changes.add(Map.of("qualified_name", "binding " + row.spec().elementId(), "element_id", row.spec().elementId(),
                    "expected_type", row.spec().expectedKind(), "desired_type", "<removed>", "kind", "remove binding", "changed", true));
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", "glue-cameo-instance-configuration-update-report-v1"); result.put("description", plan.description());
        result.put("valid", true); result.put("phase", applied ? "applied" : "preview");
        result.put("project_id", plan.projectId()); result.put("expected_project_version", plan.expectedVersion());
        result.put("expected_save_id", plan.expectedSaveId()); result.put("applied", applied); result.put("undoable", true);
        result.put("changes", changes); result.put("before_element_count", before.graph().nodes().size());
        result.put("before_view_ids", before.graph().views()); result.put("allowed_changed_existing_element_ids", before.mutable());
        return result;
    }

    private static Graph graph(Index index) {
        Map<String, Node> result = new LinkedHashMap<>(); Set<String> views = new LinkedHashSet<>();
        for (Element value : index.primaryElements.values()) {
            List<String> refs = new ArrayList<>();
            if (value instanceof Relationship link) {
                link.getSource().forEach(target -> refs.add("source:" + id(target)));
                link.getTarget().forEach(target -> refs.add("target:" + id(target)));
            }
            if (value instanceof Membership member) { refs.add("member:" + id(member.getMemberElement())); }
            if (value instanceof FeatureReferenceExpression expression) { refs.add("referent:" + id(expression.getReferent())); }
            List<String> rawRefs = refs.stream().map(item -> item.substring(item.indexOf(':') + 1)).toList();
            String literal = value instanceof LiteralExpression leaf ? Json.write(LiteralExpressions.getValue(leaf)) : null;
            result.put(identity(value), new Node(value.getClassType().getName(), value.getDeclaredName(), id(owner(value)), List.copyOf(refs), rawRefs, literal));
            if (value instanceof ViewUsage) { views.add(identity(value)); }
        }
        return new Graph(Map.copyOf(result), Set.copyOf(views));
    }
    private static Set<String> ownedIds(Element value) {
        Set<String> result = new LinkedHashSet<>();
        walk(List.of(value), element -> result.add(identity(element)));
        return result;
    }
    private static void walk(List<? extends Element> roots, java.util.function.Consumer<Element> visit) {
        ArrayDeque<Element> pending = new ArrayDeque<>(roots);
        Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        while (!pending.isEmpty()) {
            Element value = pending.removeLast();
            if (value instanceof Relationship link && link.isImplied() || !seen.add(value)) { continue; }
            visit.accept(value);
            for (Relationship child : value.getOwnedRelationship()) { if (!child.isImplied()) { pending.add(child); } }
            if (value instanceof Relationship link) { pending.addAll(link.getOwnedRelatedElement()); }
        }
    }
    private static void editable(Element value) {
        if (!value.isEditable() || ProjectUtilities.isElementInAttachedProject(value)) { throw problem("The edit target is not an editable primary-project element"); }
    }
    private static Element owner(Element value) { return value instanceof Relationship link ? link.getOwningRelatedElement() : value.getOwner(); }
    private static String identity(Element value) {
        if (value == null) { throw problem("A required native element is null"); }
        String id = value.getElementId(); if (id == null || id.isBlank()) { id = value.getLocalID(); }
        if (id == null || id.isBlank()) { throw problem("A native element has no persistent identity"); }
        return id;
    }
    private static String id(Element value) { return value == null ? "" : identity(value); }
    private static String qualified(Element value) { return value == null || value.getQualifiedName() == null ? "" : value.getQualifiedName(); }
    private static String string(Object value) { return value == null ? "" : value.toString(); }
    private static IllegalArgumentException problem(String value) { return new IllegalArgumentException(value); }

    private record Resolved(InstanceConfigurationUpdatePlan.Part spec, PartUsage part, Type parent,
                            PartDefinition desired, FeatureTyping typing, List<Feature> removed,
                            List<String> removedFeatureIds, Map<String, Feature> declarations) { }
    private record Node(String kind, String name, String owner, List<String> edges, List<String> references, String literal) { }
    private record Graph(Map<String, Node> nodes, Set<String> views) { }
    private record ResolvedRemoval(InstanceConfigurationUpdatePlan.RemovePart spec, PartUsage part, OwningMembership membership) { }
    private record ResolvedRelationship(InstanceConfigurationUpdatePlan.RelationshipTarget spec, Relationship relationship,
                                        Feature destination, String declaredName, String ownerId) { }
    private record ResolvedBindingRemoval(InstanceConfigurationUpdatePlan.RemoveRelationship spec, OwningMembership membership) { }
    private record Prepared(Index index, List<Resolved> rows, List<ResolvedRemoval> removals,
                            List<ResolvedRelationship> relationships, List<ResolvedBindingRemoval> removedBindings, Graph graph, Set<String> mutable,
                            Set<String> removedIds, Map<String, String> names) { }

    private static final class Index {
        final Map<String, Element> primaryElements = new LinkedHashMap<>();
        final Map<String, List<PartDefinition>> definitions = new LinkedHashMap<>();
        final Map<String, Feature> allFeatures = new LinkedHashMap<>();
        Index(Project project) {
            walk(RootNamespaces.getRoots(project.getPrimaryProject()), value -> {
                if (primaryElements.put(identity(value), value) != null) { throw problem("Ambiguous persistent primary identity"); }
            });
            Set<Element> seen = Collections.newSetFromMap(new IdentityHashMap<>());
            walk(RootNamespaces.getAllRoots(project), value -> {
                if (value instanceof Feature feature) {
                    Feature prior = allFeatures.putIfAbsent(identity(feature), feature);
                    if (prior != null && prior != feature) { throw problem("Ambiguous existing relationship target identity"); }
                }
                if (value instanceof PartDefinition definition && seen.add(value)) {
                    definitions.computeIfAbsent(qualified(value), key -> new ArrayList<>()).add(definition);
                }
            });
        }
        Element primary(String id) {
            Element value = primaryElements.get(id);
            if (value == null) { throw problem("A captured primary-project element ID is absent: " + id); }
            return value;
        }
        Feature feature(String id) {
            Element value = primary(id);
            if (!(value instanceof Feature feature)) { throw problem("A reference destination must be an existing primary feature"); }
            return feature;
        }
        Feature anyFeature(String id) {
            Feature feature = allFeatures.get(id);
            if (feature == null) { throw problem("A planned relationship destination feature is absent: " + id); }
            return feature;
        }
        PartDefinition definition(String name) {
            List<PartDefinition> matches = definitions.getOrDefault(name, List.of());
            if (matches.size() != 1 || matches.get(0).isAbstract()) { throw problem("Expected one nonabstract part definition: " + name); }
            return matches.get(0);
        }
    }
}
