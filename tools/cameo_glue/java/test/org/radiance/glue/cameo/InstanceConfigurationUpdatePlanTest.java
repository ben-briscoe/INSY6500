package org.radiance.glue.cameo;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Migration contract checks, including stale plans and protected graph corruption. No substitute SDK model. */
public final class InstanceConfigurationUpdatePlanTest {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++; if (!value) { throw new AssertionError(message); }
    }
    private static void rejected(Runnable action, String message) {
        try { action.run(); }
        catch (IllegalArgumentException failure) {
            check(failure.getMessage().contains(message), "Expected " + message + ": " + failure.getMessage()); return;
        }
        throw new AssertionError("Expected rejection: " + message);
    }
    private static Map<String, Object> existing() {
        return new LinkedHashMap<>(Map.of("key", "wfs", "element_id", "wfs-uuid",
                "expected_qualified_name", "Study::Bench::WFS", "expected_type", "Optics::Wfs",
                "desired_type", "Optics::Wfs", "inputs", List.of(Map.of("name", "rows", "expected", 5, "value", 16))));
    }
    private static Map<String, Object> created() {
        Map<String, Object> value = new LinkedHashMap<>(); value.put("key", "projection");
        value.put("name", "Projection"); value.put("parent_id", "bench-uuid");
        value.put("expected_parent_qualified_name", "Study::Bench"); value.put("desired_type", "Optics::Projection");
        Map<String, Object> input = new LinkedHashMap<>(); input.put("name", "projection");
        input.put("expected", null); input.put("value", List.of(1.0, 0.0, 0.0, 1.0));
        value.put("inputs", List.of(input)); return value;
    }
    private static Map<String, Object> plan(List<Map<String, Object>> parts) {
        return new LinkedHashMap<>(Map.of("schema", InstanceConfigurationUpdatePlan.SCHEMA, "description", "Update instances",
                "project_id", "project", "expected_project_version", "49", "expected_save_id", "save-49", "parts", parts));
    }
    private static InstanceConfigurationUpdatePlan parse(Map<String, Object> value) {
        return InstanceConfigurationUpdatePlan.fromJson(Json.object(Json.parse(Json.write(value))));
    }
    /** Replay an actual exported capture, not a substitute native metamodel or fabricated SDK object. */
    private static void nativeCapture(java.nio.file.Path snapshotPath, java.nio.file.Path planPath) throws Exception {
        Map<String, Object> snapshot = Json.object(Json.parse(java.nio.file.Files.readString(snapshotPath)));
        InstanceConfigurationUpdatePlan plan = fromFile(planPath);
        Map<String, Object> primary = Json.object(Json.object(snapshot.get("project_usage")).get("primary"));
        plan.inspectProject(Json.string(primary.get("project_id")), Json.string(primary.get("version")), Json.string(primary.get("save_id")));
        Map<String, Map<String, Object>> elements = new LinkedHashMap<>(), parts = new LinkedHashMap<>();
        for (Object raw : Json.array(Json.object(snapshot.get("library_references")).get("elements"))) {
            Map<String, Object> row = Json.object(raw); elements.put(Json.string(row.get("element_id")), row);
        }
        for (Object raw : Json.array(Json.object(snapshot.get("instance_configuration_inventory")).get("parts"))) {
            Map<String, Object> row = Json.object(raw); parts.put(Json.string(row.get("element_id")), row);
        }
        int captured = 0, referenceFlags = 0, planRows = 0, valueGuards = 0, referenceGuards = 0;
        for (Map<String, Object> row : parts.values()) {
            List<String> types = Json.array(row.get("types")).stream().map(Json::string).toList();
            if (types.isEmpty()) { continue; }
            String id = Json.string(row.get("element_id"));
            var spec = new InstanceConfigurationUpdatePlan.Part("captured-" + id, id, Json.string(row.get("qualified_name")),
                    types.get(0), types.get(0), null, null, null, List.of(), List.of(), List.of());
            if (!"com.dassault_systemes.modeler.sysml.model.sysml.PartUsage".equals(elements.get(id).get("kind"))) {
                rejected(() -> capturedPart(spec, row, elements), "primary-owned");
                continue; // Native View/Connection/InterfaceUsage also implement PartUsage; they are protected, not component edits.
            }
            capturedPart(spec, row, elements); captured++;
            if (Boolean.TRUE.equals(row.get("is_reference"))) { referenceFlags++; }
        }
        for (var spec : plan.parts()) {
            if (spec.created()) {
                Map<String, Object> parent = elements.get(spec.parentId());
                check(parent != null && Boolean.TRUE.equals(parent.get("primary"))
                        && spec.parentQualifiedName().equals(parent.get("qualified_name")), "Captured new-part parent is primary and exact");
                continue;
            }
            Map<String, Object> row = parts.get(spec.elementId());
            check(row != null, "Planned existing PartUsage is captured"); capturedPart(spec, row, elements); planRows++;
            Map<String, Map<String, Object>> features = new LinkedHashMap<>();
            for (Object raw : Json.array(row.get("owned_features"))) {
                Map<String, Object> f = Json.object(raw); features.put(Json.string(f.get("effective_name")), f);
            }
            for (var input : spec.inputs()) {
                Map<String, Object> feature = features.get(input.name());
                check(feature == null || !feature.containsKey("value_unavailable"), "Expected input is directly readable in captured native values: " + spec.key() + "." + input.name());
                Object value = feature == null ? null : feature.get("value");
                check(InstanceConfigurationUpdatePlan.sameValue(input.expected(), value), "Native input guard matches capture: " + spec.key() + "." + input.name()); valueGuards++;
            }
            for (var reference : spec.references()) {
                Map<String, Object> feature = features.get(reference.name());
                List<String> targets;
                if (feature != null && feature.containsKey("reference_targets")) {
                    targets = Json.array(feature.get("reference_targets")).stream().map(Json::string).toList();
                } else if (feature != null && "com.dassault_systemes.modeler.kerml.model.kerml.FeatureReferenceExpression".equals(feature.get("expression_kind"))) {
                    // Local :>> ref redefinitions are ReferenceUsage, not PartUsage; the capture still records their actual referent.
                    targets = Json.array(feature.get("expression_referenced_features")).stream().map(Json::object)
                            .filter(value -> "com.dassault_systemes.modeler.sysml.model.sysml.PartUsage".equals(value.get("kind")))
                            .map(value -> Json.string(value.get("element_id"))).toList();
                } else { targets = List.of(); }
                check(targets.equals(reference.expectedTargets()), "Native reference guard matches capture: " + spec.key() + "." + reference.name()); referenceGuards++;
            }
        }
        System.out.println("Actual native capture replay: " + captured + " typed PartUsages (" + referenceFlags + " derived reference flags accepted), "
                + planRows + " existing plan rows, " + valueGuards + " input guards, " + referenceGuards + " reference guards");
    }
    private static InstanceConfigurationUpdatePlan fromFile(java.nio.file.Path path) throws Exception {
        return InstanceConfigurationUpdatePlan.fromJson(Json.object(Json.parse(java.nio.file.Files.readString(path))));
    }
    private static void capturedPart(InstanceConfigurationUpdatePlan.Part spec, Map<String, Object> part,
            Map<String, Map<String, Object>> elements) {
        Map<String, Object> element = elements.get(spec.elementId());
        Map<String, Object> membership = element == null ? null : elements.get(element.get("owning_membership_id"));
        boolean primaryOwned = element != null && Boolean.TRUE.equals(element.get("primary")) && membership != null
                && Boolean.TRUE.equals(membership.get("primary"))
                && Json.array(membership.get("target_ids")).contains(spec.elementId());
        InstanceConfigurationUpdatePlan.inspectExistingPart(spec, element == null ? "" : Json.string(element.get("kind")),
                Json.string(part.get("qualified_name")), Json.array(part.get("types")).stream().map(Json::string).toList(), primaryOwned);
        check(true, "An actual captured part passes the same primary-membership eligibility guard");
    }

    public static void main(String[] args) throws Exception {
        InstanceConfigurationUpdatePlan parsed = parse(plan(List.of(existing(), created())));
        check(parsed.parts().size() == 2 && parsed.parts().get(1).created(), "Existing and explicit new parts survive JSON");
        parsed.inspectProject("project", "49", "save-49"); check(true, "Exact saved project accepted");
        rejected(() -> parsed.inspectProject("other", "49", "save-49"), "differs");
        rejected(() -> parsed.inspectProject("project", "50", "save-49"), "differs");
        rejected(() -> parsed.inspectProject("project", "49", "new-save"), "differs");
        check(InstanceConfigurationUpdatePlan.sameValue(new BigDecimal("1.0"), 1), "JSON/native numeric classes compare exactly");
        check(InstanceConfigurationUpdatePlan.sameValue(List.of(new BigDecimal("1")), 1.0), "Vendor single-element sequence collapse accepted");
        check(!InstanceConfigurationUpdatePlan.sameValue(List.of(1, 2), List.of(2, 1)), "Ordered input values cannot be reordered");
        check(!InstanceConfigurationUpdatePlan.sameValue(1, 1.00000001), "Small actual numeric differences remain guarded");
        check(InstanceConfigurationUpdatePlan.nativeValue(new BigDecimal("16")) instanceof Integer, "Integral input uses int32 literal");
        check(InstanceConfigurationUpdatePlan.nativeValue(new BigDecimal("0.125")) instanceof Double, "Fractional input uses real literal");
        rejected(() -> InstanceConfigurationUpdatePlan.nativeValue(new BigDecimal("18446744073709551615")), "32-bit");
        rejected(() -> InstanceConfigurationUpdatePlan.nativeValue(new BigDecimal("2147483648")), "32-bit");
        check(InstanceConfigurationUpdatePlan.nativeValue(new BigDecimal("2147483647")).equals(Integer.MAX_VALUE), "Int32 upper boundary preserved");
        check(InstanceConfigurationUpdatePlan.nativeValue(new BigDecimal("-2147483648")).equals(Integer.MIN_VALUE), "Int32 lower boundary preserved");
        Map<String, Object> wrongSchema = plan(List.of(existing())); wrongSchema.put("schema", "other");
        rejected(() -> parse(wrongSchema), "Expected update schema");
        Map<String, Object> extra = plan(List.of(existing())); extra.put("replace_text", "unsafe");
        rejected(() -> parse(extra), "Unknown instance-update field");
        Map<String, Object> unknown = existing(); unknown.put("replace_all", true);
        rejected(() -> parse(plan(List.of(unknown))), "Unknown instance-update field");
        rejected(() -> parse(plan(List.of())), "nonempty parts");
        rejected(() -> parse(plan(List.of(existing(), existing()))), "Duplicate part key");
        Map<String, Object> duplicateId = existing(); duplicateId.put("key", "another");
        rejected(() -> parse(plan(List.of(existing(), duplicateId))), "Duplicate existing part ID");
        Map<String, Object> rename = existing(); rename.put("name", "NewName");
        rejected(() -> parse(plan(List.of(rename))), "cannot be moved or renamed");
        Map<String, Object> newWithOldType = created(); newWithOldType.put("expected_type", "Old");
        rejected(() -> parse(plan(List.of(newWithOldType))), "no existing-part guards");
        Map<String, Object> removedNew = created(); removedNew.put("remove_features", List.of(Map.of("element_id", "old", "expected_name", "old")));
        rejected(() -> parse(plan(List.of(removedNew))), "cannot remove existing");
        Map<String, Object> missingExpected = existing(); missingExpected.put("inputs", List.of(Map.of("name", "rows", "value", 16)));
        rejected(() -> parse(plan(List.of(missingExpected))), "explicit expected");
        Map<String, Object> nested = existing(); nested.put("inputs", List.of(Map.of("name", "response", "expected", 0, "value", List.of(List.of(1, 2)))));
        rejected(() -> parse(plan(List.of(nested))), "must be flat");
        Map<String, Object> empty = existing(); empty.put("inputs", List.of(Map.of("name", "response", "expected", 0, "value", List.of())));
        check(((List<?>) parse(plan(List.of(empty))).parts().get(0).inputs().get(0).value()).isEmpty(), "An explicit empty desired sequence clears an optional input");
        check(InstanceConfigurationUpdatePlan.sameValue(List.of(), null), "Native empty sequence and absent literal expression compare consistently");
        Map<String, Object> noTarget = existing(); noTarget.put("references", List.of(Map.of("name", "input", "expected_targets", List.of(),
                "targets", List.of(Map.of("new_part_key", "absent")))));
        rejected(() -> parse(plan(List.of(noTarget))), "Unknown new_part_key");
        Map<String, Object> reference = existing(); reference.put("references", List.of(Map.of("name", "input", "expected_targets", List.of("old-uuid"),
                "targets", List.of(Map.of("new_part_key", "projection")))));
        InstanceConfigurationUpdatePlan linked = parse(plan(List.of(reference, created())));
        check(linked.parts().get(0).references().get(0).targets().get(0).newPartKey().equals("projection"), "New-part forward reference resolves by explicit key");
        Map<String, Object> ambiguousTarget = existing(); ambiguousTarget.put("references", List.of(Map.of("name", "input", "expected_targets", List.of(),
                "targets", List.of(Map.of("element_id", "id", "expected_qualified_name", "Name", "new_part_key", "projection")))));
        rejected(() -> parse(plan(List.of(ambiguousTarget, created()))), "exactly one");
        Map<String, Object> duplicateField = existing(); duplicateField.put("references", List.of(Map.of("name", "rows", "expected_targets", List.of(), "targets", List.of())));
        rejected(() -> parse(plan(List.of(duplicateField))), "Duplicate input/reference");
        Map<String, Object> anonymous = existing(); anonymous.put("expected_qualified_name", "");
        check(parse(plan(List.of(anonymous))).parts().get(0).qualifiedName().isEmpty(), "Anonymous redefinitions retain UUID guards");
        List<Object> supplied = new ArrayList<>(List.of(1, 2));
        var input = new InstanceConfigurationUpdatePlan.Input("array", null, supplied); supplied.clear();
        check(((List<?>) input.value()).size() == 2, "Nested caller values cannot be mutated after capture");
        Map<String, String> before = Map.of("instance", "same", "literal", "old", "view", "view-state");
        InstanceConfigurationUpdatePlan.inspectProtected(before, Map.of("instance", "same", "literal", "new", "view", "view-state"), Set.of("literal"), Set.of());
        check(true, "Explicit literal update preserves unrelated instances and views");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectProtected(before,
                Map.of("instance", "changed-owner", "literal", "new", "view", "view-state"), Set.of("literal"), Set.of()), "outside the explicit");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectProtected(before,
                Map.of("literal", "new", "view", "view-state"), Set.of("literal"), Set.of()), "outside the explicit");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectProtected(before,
                Map.of("instance", "same", "literal", "new", "view", "wrong-view"), Set.of("literal"), Set.of()), "outside the explicit");
        InstanceConfigurationUpdatePlan.inspectProtected(before, Map.of("instance", "same", "view", "view-state"), Set.of("literal"), Set.of("literal"));
        check(true, "An explicitly removed feature must disappear");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectProtected(before, before, Set.of("literal"), Set.of("literal")), "removed feature remains");
        Map<String, Object> removal = existing();
        removal.put("desired_type", "Optics::Projected");
        removal.put("remove_features", List.of(Map.of("expected_name", "response", "expected_value", List.of(1.0, 2.0))));
        check(parse(plan(List.of(removal))).parts().get(0).removeFeatures().get(0).valueGuard(), "Value-guarded name removal avoids requiring hidden feature IDs");
        Map<String, Object> unguarded = existing();
        unguarded.put("remove_features", List.of(Map.of("expected_name", "old")));
        rejected(() -> parse(plan(List.of(unguarded))), "requires an explicit");
        Map<String, Object> doublyGuarded = existing();
        doublyGuarded.put("remove_features", List.of(Map.of("expected_name", "old", "expected_value", 1, "expected_targets", List.of())));
        rejected(() -> parse(plan(List.of(doublyGuarded))), "both value and reference");
        record Tree(int count, int height, int first, int last) { }
        List<Tree> leaves = new ArrayList<>();
        for (int i = 0; i < 13824; i++) { leaves.add(new Tree(1, 0, i, i)); }
        Tree tree = InstanceConfigurationUpdatePlan.balancedSequence(leaves, (left, right) -> {
            if (left.last() + 1 != right.first()) { throw new AssertionError("Sequence order changed"); }
            return new Tree(left.count() + right.count(), 1 + Math.max(left.height(), right.height()), left.first(), right.last());
        });
        check(tree.count() == 13824 && tree.first() == 0 && tree.last() == 13823, "All calibration coefficients retain their sequence order");
        check(tree.height() == 14, "13,824 coefficients have logarithmic expression depth rather than a 13,824-node chain");
        check(InstanceConfigurationUpdatePlan.balancedSequence(List.of(7), Integer::sum) == 7, "Singleton sequence needs no comma node");
        rejected(() -> InstanceConfigurationUpdatePlan.balancedSequence(List.<Integer>of(), Integer::sum), "nonempty sequence");
        Map<String, Object> removedPart = new LinkedHashMap<>();
        removedPart.put("element_id", "old-nominal"); removedPart.put("expected_qualified_name", "Study::Bench::OldNominal");
        removedPart.put("expected_type", "Optics::PinnedNominal"); removedPart.put("expected_owner_id", "bench-uuid");
        removedPart.put("expected_owner_qualified_name", "Study::Bench");
        removedPart.put("expected_inputs", Map.of("filename", "assets/old-reference.bin"));
        removedPart.put("expected_references", Map.of("fftSolver", List.of("fft-uuid")));
        Map<String, Object> deletion = plan(List.of()); deletion.put("remove_parts", List.of(removedPart));
        InstanceConfigurationUpdatePlan deletionPlan = parse(deletion);
        check(deletionPlan.parts().isEmpty() && deletionPlan.removeParts().size() == 1, "An explicitly guarded leaf-only removal plan is accepted");
        check(deletionPlan.removeParts().get(0).expectedReferences().get("fftSolver").equals(List.of("fft-uuid")), "Removed references retain exact expected UUIDs");
        Map<String, Object> unguardedPart = new LinkedHashMap<>(removedPart); unguardedPart.put("expected_inputs", Map.of());
        Map<String, Object> badDeletion = plan(List.of()); badDeletion.put("remove_parts", List.of(unguardedPart));
        rejected(() -> parse(badDeletion), "nonempty expected_inputs");
        Map<String, Object> duplicatedDeletion = plan(List.of()); duplicatedDeletion.put("remove_parts", List.of(removedPart, removedPart));
        rejected(() -> parse(duplicatedDeletion), "both updated and removed or removed twice");
        Map<String, Object> updatedAndRemoved = new LinkedHashMap<>(removedPart); updatedAndRemoved.put("element_id", "wfs-uuid");
        Map<String, Object> overlap = plan(List.of(existing())); overlap.put("remove_parts", List.of(updatedAndRemoved));
        rejected(() -> parse(overlap), "both updated and removed or removed twice");
        Map<String, Object> missingOwner = new LinkedHashMap<>(removedPart); missingOwner.remove("expected_owner_id");
        Map<String, Object> badOwner = plan(List.of()); badOwner.put("remove_parts", List.of(missingOwner));
        rejected(() -> parse(badOwner), "JSON string is required");
        Map<String, Object> forgedDeletion = new LinkedHashMap<>(removedPart); forgedDeletion.put("recursive", true);
        Map<String, Object> recursion = plan(List.of()); recursion.put("remove_parts", List.of(forgedDeletion));
        rejected(() -> parse(recursion), "Unknown instance-update field");
        Map<String, Object> duplicateGuards = new LinkedHashMap<>(removedPart);
        duplicateGuards.put("expected_references", Map.of("filename", List.of("id")));
        Map<String, Object> contradictory = plan(List.of()); contradictory.put("remove_parts", List.of(duplicateGuards));
        rejected(() -> parse(contradictory), "Duplicate removed input/reference");
        record SequenceNode(String name, List<SequenceNode> inputs) { }
        SequenceNode refA = new SequenceNode("a", null), refB = new SequenceNode("b", null), refC = new SequenceNode("c", null);
        SequenceNode refD = new SequenceNode("d", null), refE = new SequenceNode("e", null);
        var flatRefs = new SequenceNode("nary", List.of(refA, refB, refC, refD, refE));
        check(InstanceConfigurationUpdatePlan.orderedLeaves(flatRefs, SequenceNode::inputs).stream().map(SequenceNode::name).toList()
                .equals(List.of("a", "b", "c", "d", "e")), "Flat native N-ary operands preserve reference/value order");
        SequenceNode nestedRefs = new SequenceNode("root", List.of(new SequenceNode("ab", List.of(refA, refB)),
                new SequenceNode("cde", List.of(refC, new SequenceNode("de", List.of(refD, refE))))));
        check(InstanceConfigurationUpdatePlan.orderedLeaves(nestedRefs, SequenceNode::inputs).stream().map(SequenceNode::name).toList()
                .equals(List.of("a", "b", "c", "d", "e")), "Nested balanced native operand sequences preserve reference/value order");
        SequenceNode singleRef = new SequenceNode("singleton", List.of(refA));
        check(InstanceConfigurationUpdatePlan.orderedLeaves(singleRef, SequenceNode::inputs).equals(List.of(refA)), "One native input operand is decoded without assuming binary arity");
        rejected(() -> InstanceConfigurationUpdatePlan.orderedLeaves(new SequenceNode("bad", List.of()), SequenceNode::inputs), "requires input operands");
        List<SequenceNode> matrixLeaves = new ArrayList<>();
        for (int i = 0; i < 13824; i++) { matrixLeaves.add(new SequenceNode(Integer.toString(i), null)); }
        SequenceNode matrixTree = InstanceConfigurationUpdatePlan.balancedSequence(matrixLeaves,
                (left, right) -> new SequenceNode("comma", List.of(left, right)));
        check(InstanceConfigurationUpdatePlan.orderedLeaves(matrixTree, SequenceNode::inputs).equals(matrixLeaves),
                "All 13,824 calibrated coefficients survive ordered flattening of the balanced native-style tree");
        String chainKind = "com.dassault_systemes.modeler.kerml.model.kerml.FeatureChaining";
        String bindingKind = "com.dassault_systemes.modeler.sysml.model.sysml.BindingConnectorAsUsage";
        Map<String, Object> chain = new LinkedHashMap<>(); chain.put("element_id", "chain-id"); chain.put("expected_kind", chainKind);
        chain.put("expected_source_ids", List.of("chain-source")); chain.put("expected_target_ids", List.of("old-target"));
        chain.put("targets", List.of(Map.of("new_part_key", "projection")));
        Map<String, Object> chained = plan(List.of(created())); chained.put("relationship_targets", List.of(chain));
        check(parse(chained).relationshipTargets().get(0).targets().get(0).newPartKey().equals("projection"),
                "FeatureChaining targets can refer to parts created in the same atomic command");
        Map<String, Object> badChain = new LinkedHashMap<>(chain); badChain.put("expected_kind", "arbitrary-type");
        Map<String, Object> arbitraryChain = plan(List.of(created())); arbitraryChain.put("relationship_targets", List.of(badChain));
        rejected(() -> parse(arbitraryChain), "Only explicit FeatureChaining");
        Map<String, Object> noNewTarget = plan(List.of()); noNewTarget.put("relationship_targets", List.of(chain));
        rejected(() -> parse(noNewTarget), "Unknown new_part_key");
        Map<String, Object> targetCount = new LinkedHashMap<>(chain); targetCount.put("targets", List.of());
        Map<String, Object> missingTarget = plan(List.of(created())); missingTarget.put("relationship_targets", List.of(targetCount));
        rejected(() -> parse(missingTarget), "exactly one old/new target");
        Map<String, Object> duplicateChain = plan(List.of(created())); duplicateChain.put("relationship_targets", List.of(chain, chain));
        rejected(() -> parse(duplicateChain), "Duplicate/overlapping relationship");
        InstanceConfigurationUpdatePlan.inspectRelationshipState(chainKind, List.of("s1", "s2"), List.of("t"), chainKind, List.of("s1", "s2"), List.of("t"));
        check(true, "Exact native relationship endpoints pass their stale-state guard");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectRelationshipState(chainKind, List.of("s1", "s2"), List.of("t"),
                chainKind, List.of("s2", "s1"), List.of("t")), "kind/source/target changed");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectRelationshipState(chainKind, List.of("s"), List.of("t"),
                chainKind, List.of("s"), List.of("other")), "kind/source/target changed");
        Map<String, Object> oldBinding = new LinkedHashMap<>(); oldBinding.put("element_id", "binding-id"); oldBinding.put("expected_kind", bindingKind);
        oldBinding.put("owning_membership_id", "membership-id"); oldBinding.put("expected_owner_id", "owner-id");
        oldBinding.put("expected_owner_qualified_name", "Study::Bench"); oldBinding.put("expected_source_ids", List.of("source-id"));
        oldBinding.put("expected_target_ids", List.of("target-id"));
        Map<String, Object> bindingDeletion = plan(List.of()); bindingDeletion.put("remove_relationships", List.of(oldBinding));
        check(parse(bindingDeletion).removeRelationships().get(0).membershipId().equals("membership-id"),
                "Only explicitly captured owning membership bindings are accepted for removal");
        Map<String, Object> wrongBinding = new LinkedHashMap<>(oldBinding); wrongBinding.put("expected_kind", chainKind);
        Map<String, Object> unsupportedRemoval = plan(List.of()); unsupportedRemoval.put("remove_relationships", List.of(wrongBinding));
        rejected(() -> parse(unsupportedRemoval), "Only explicit BindingConnectorAsUsage");
        Map<String, Object> missingBindingOwner = new LinkedHashMap<>(oldBinding); missingBindingOwner.remove("expected_owner_id");
        Map<String, Object> unownedRemoval = plan(List.of()); unownedRemoval.put("remove_relationships", List.of(missingBindingOwner));
        rejected(() -> parse(unownedRemoval), "JSON string is required");
        var actualPart = parsed.parts().get(0);
        String partKind = "com.dassault_systemes.modeler.sysml.model.sysml.PartUsage";
        InstanceConfigurationUpdatePlan.inspectExistingPart(actualPart, partKind, actualPart.qualifiedName(), List.of(actualPart.expectedType()), true);
        check(true, "Primary owning membership, exact identity context and type determine part eligibility");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectExistingPart(actualPart, partKind, actualPart.qualifiedName(), List.of(actualPart.expectedType()), false), "primary-owned");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectExistingPart(actualPart, partKind, "Other::WFS", List.of(actualPart.expectedType()), true), "captured name");
        rejected(() -> InstanceConfigurationUpdatePlan.inspectExistingPart(actualPart, partKind, actualPart.qualifiedName(), List.of("Other::Type"), true), "expected type changed");
        if (args.length == 2) { nativeCapture(java.nio.file.Path.of(args[0]), java.nio.file.Path.of(args[1])); }
        System.out.println("InstanceConfigurationUpdatePlanTest: " + checks + " checks passed");
    }
}
