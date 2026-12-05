package org.radiance.glue.cameo;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Explicit, stale-state-checked edits to existing instance configurations, not library definitions. */
public final class InstanceConfigurationUpdatePlan {
    public static final String SCHEMA = "glue-cameo-instance-configuration-update-v1";

    public record Target(String elementId, String qualifiedName, String newPartKey) { }
    public record Input(String name, Object expected, Object value) {
        public Input { expected = immutableValue(expected); value = immutableValue(value); }
    }
    public record Reference(String name, List<String> expectedTargets, List<Target> targets) {
        public Reference { expectedTargets = List.copyOf(expectedTargets); targets = List.copyOf(targets); }
    }
    public record RemoveFeature(String elementId, String expectedName, Object expectedValue,
                                List<String> expectedTargets, boolean valueGuard) {
        public RemoveFeature {
            expectedValue = immutableValue(expectedValue);
            expectedTargets = expectedTargets == null ? null : List.copyOf(expectedTargets);
        }
    }
    public record Part(String key, String elementId, String qualifiedName, String expectedType,
                       String desiredType, String parentId, String parentQualifiedName, String name,
                       List<Input> inputs, List<Reference> references, List<RemoveFeature> removeFeatures) {
        public Part { inputs = List.copyOf(inputs); references = List.copyOf(references); removeFeatures = List.copyOf(removeFeatures); }
        public boolean created() { return elementId == null; }
    }

    public record RelationshipTarget(String elementId, String expectedKind, List<String> expectedSourceIds,
                                     List<String> expectedTargetIds, List<Target> targets) {
        public RelationshipTarget {
            expectedSourceIds = List.copyOf(expectedSourceIds); expectedTargetIds = List.copyOf(expectedTargetIds);
            targets = List.copyOf(targets);
        }
    }

    public record RemoveRelationship(String elementId, String expectedKind, String membershipId, String ownerId,
                                     String ownerQualifiedName, List<String> expectedSourceIds, List<String> expectedTargetIds) {
        public RemoveRelationship { expectedSourceIds = List.copyOf(expectedSourceIds); expectedTargetIds = List.copyOf(expectedTargetIds); }
    }

    public record RemovePart(String elementId, String qualifiedName, String expectedType, String ownerId,
                             String ownerQualifiedName, Map<String, Object> expectedInputs,
                             Map<String, List<String>> expectedReferences) {
        public RemovePart {
            Map<String, Object> inputs = new java.util.LinkedHashMap<>();
            expectedInputs.forEach((name, value) -> inputs.put(name, immutableValue(value)));
            expectedInputs = java.util.Collections.unmodifiableMap(inputs);
            Map<String, List<String>> refs = new java.util.LinkedHashMap<>();
            expectedReferences.forEach((name, targets) -> refs.put(name, List.copyOf(targets)));
            expectedReferences = java.util.Collections.unmodifiableMap(refs);
        }
    }

    private final String description;
    private final String projectId;
    private final String expectedVersion;
    private final String expectedSaveId;
    private final List<Part> parts;
    private final List<RemovePart> removeParts;
    private final List<RelationshipTarget> relationshipTargets;
    private final List<RemoveRelationship> removeRelationships;

    public InstanceConfigurationUpdatePlan(String description, String projectId, String expectedVersion,
            String expectedSaveId, List<Part> parts) {
        this(description, projectId, expectedVersion, expectedSaveId, parts, List.of());
    }

    public InstanceConfigurationUpdatePlan(String description, String projectId, String expectedVersion,
            String expectedSaveId, List<Part> parts, List<RemovePart> removeParts) {
        this(description, projectId, expectedVersion, expectedSaveId, parts, removeParts, List.of());
    }

    public InstanceConfigurationUpdatePlan(String description, String projectId, String expectedVersion,
            String expectedSaveId, List<Part> parts, List<RemovePart> removeParts, List<RelationshipTarget> relationshipTargets) {
        this(description, projectId, expectedVersion, expectedSaveId, parts, removeParts, relationshipTargets, List.of());
    }

    public InstanceConfigurationUpdatePlan(String description, String projectId, String expectedVersion,
            String expectedSaveId, List<Part> parts, List<RemovePart> removeParts, List<RelationshipTarget> relationshipTargets,
            List<RemoveRelationship> removeRelationships) {
        this.description = text(description, "description");
        this.projectId = text(projectId, "project_id");
        this.expectedVersion = text(expectedVersion, "expected_project_version");
        this.expectedSaveId = text(expectedSaveId, "expected_save_id");
        this.parts = List.copyOf(parts); this.removeParts = List.copyOf(removeParts);
        this.relationshipTargets = List.copyOf(relationshipTargets); this.removeRelationships = List.copyOf(removeRelationships);
        int operations = parts.size() + removeParts.size() + relationshipTargets.size() + removeRelationships.size();
        if (operations == 0 || operations > 10000) {
            throw problem("A bounded nonempty parts/removals list is required");
        }
        Set<String> keys = new LinkedHashSet<>();
        Set<String> ids = new LinkedHashSet<>();
        for (Part part : parts) {
            if (!keys.add(text(part.key(), "part key"))) { throw problem("Duplicate part key"); }
            text(part.desiredType(), "desired_type");
            if (part.created()) {
                text(part.parentId(), "parent_id"); exactName(part.parentQualifiedName(), "expected_parent_qualified_name");
                text(part.name(), "name");
                if (part.name().contains("::") || part.expectedType() != null || part.qualifiedName() != null) {
                    throw problem("New parts require a local name and no existing-part guards");
                }
                if (!part.removeFeatures().isEmpty()) { throw problem("New parts cannot remove existing features"); }
            } else {
                if (!ids.add(text(part.elementId(), "element_id"))) { throw problem("Duplicate existing part ID"); }
                exactName(part.qualifiedName(), "expected_qualified_name"); text(part.expectedType(), "expected_type");
                if (part.parentId() != null || part.parentQualifiedName() != null || part.name() != null) {
                    throw problem("Existing parts cannot be moved or renamed by this operation");
                }
            }
            Set<String> names = new LinkedHashSet<>();
            for (Input input : part.inputs()) {
                if (!names.add(text(input.name(), "input name"))) { throw problem("Duplicate input/reference name"); }
                checkedValue(input.expected(), true); checkedValue(input.value(), false);
                if (part.created() && input.expected() != null) { throw problem("New input expected value must be null"); }
            }
            for (Reference reference : part.references()) {
                if (!names.add(text(reference.name(), "reference name"))) { throw problem("Duplicate input/reference name"); }
                if (part.created() && !reference.expectedTargets().isEmpty()) { throw problem("New reference expected targets must be empty"); }
                for (String id : reference.expectedTargets()) { text(id, "expected target ID"); }
                for (Target target : reference.targets()) {
                    if ((target.elementId() == null) == (target.newPartKey() == null)) {
                        throw problem("Reference targets require exactly one element_id or new_part_key");
                    }
                    if (target.elementId() != null) {
                        text(target.elementId(), "target element_id"); exactName(target.qualifiedName(), "target expected_qualified_name");
                    } else {
                        text(target.newPartKey(), "new_part_key");
                        if (target.qualifiedName() != null) { throw problem("New-part targets do not accept existing qualified names"); }
                    }
                }
            }
            Set<String> removed = new LinkedHashSet<>();
            for (RemoveFeature remove : part.removeFeatures()) {
                String name = text(remove.expectedName(), "removed feature name");
                String removalKey = remove.elementId() == null ? "name:" + name : "id:" + text(remove.elementId(), "removed feature ID");
                if (!removed.add(removalKey)) { throw problem("Duplicate removed feature ID/name"); }
                if (remove.elementId() == null && !remove.valueGuard() && remove.expectedTargets() == null) {
                    throw problem("Name-based removal requires an explicit expected_value or expected_targets guard");
                }
                if (remove.valueGuard() && remove.expectedTargets() != null) { throw problem("A removal cannot have both value and reference guards"); }
                if (remove.valueGuard()) { checkedValue(remove.expectedValue(), true); }
                if (remove.expectedTargets() != null) { remove.expectedTargets().forEach(id -> text(id, "removed expected target ID")); }
                if (names.contains(name) && part.expectedType().equals(part.desiredType())) {
                    throw problem("Replacing an assigned feature requires an explicit part type change");
                }
            }
        }
        for (RemovePart removal : removeParts) {
            if (!ids.add(text(removal.elementId(), "removed part ID"))) { throw problem("A part cannot be both updated and removed or removed twice"); }
            exactName(removal.qualifiedName(), "removed part expected_qualified_name"); text(removal.expectedType(), "removed part expected_type");
            text(removal.ownerId(), "removed part expected_owner_id"); exactName(removal.ownerQualifiedName(), "removed part expected_owner_qualified_name");
            if (removal.expectedInputs().isEmpty()) { throw problem("A removed part requires explicit nonempty expected_inputs guards"); }
            removal.expectedInputs().forEach((name, value) -> { text(name, "removed input name"); checkedValue(value, true); });
            removal.expectedReferences().forEach((name, targets) -> {
                text(name, "removed reference name");
                if (removal.expectedInputs().containsKey(name)) { throw problem("Duplicate removed input/reference guard"); }
                targets.forEach(id -> text(id, "removed reference expected target ID"));
            });
        }
        Set<String> newKeys = parts.stream().filter(Part::created).map(Part::key)
                .collect(java.util.stream.Collectors.toSet());
        for (Part part : parts) {
            for (Reference reference : part.references()) {
                for (Target target : reference.targets()) {
                    if (target.newPartKey() != null && !newKeys.contains(target.newPartKey())) {
                        throw problem("Unknown new_part_key: " + target.newPartKey());
                    }
                }
            }
        }
        Set<String> relationshipIds = new LinkedHashSet<>();
        for (RelationshipTarget row : relationshipTargets) {
            String id = text(row.elementId(), "relationship element_id");
            if (!relationshipIds.add(id) || ids.contains(id)) { throw problem("Duplicate/overlapping relationship update identity"); }
            if (!"com.dassault_systemes.modeler.kerml.model.kerml.FeatureChaining".equals(row.expectedKind())) {
                throw problem("Only explicit FeatureChaining relationship targets are supported");
            }
            if (row.expectedSourceIds().isEmpty() || row.expectedTargetIds().size() != 1 || row.targets().size() != 1) {
                throw problem("Relationship target edits require captured sources and exactly one old/new target");
            }
            row.expectedSourceIds().forEach(value -> text(value, "relationship expected source ID"));
            row.expectedTargetIds().forEach(value -> text(value, "relationship expected target ID"));
            Target target = row.targets().get(0);
            if ((target.elementId() == null) == (target.newPartKey() == null)) { throw problem("Reference targets require exactly one element_id or new_part_key"); }
            if (target.elementId() != null) {
                text(target.elementId(), "target element_id"); exactName(target.qualifiedName(), "target expected_qualified_name");
            } else {
                text(target.newPartKey(), "new_part_key");
                if (!newKeys.contains(target.newPartKey())) { throw problem("Unknown new_part_key: " + target.newPartKey()); }
                if (target.qualifiedName() != null) { throw problem("New-part targets do not accept existing qualified names"); }
            }
        }
        for (RemoveRelationship row : removeRelationships) {
            String id = text(row.elementId(), "removed relationship element_id");
            if (!relationshipIds.add(id) || ids.contains(id)) { throw problem("Duplicate/overlapping relationship update identity"); }
            if (!"com.dassault_systemes.modeler.sysml.model.sysml.BindingConnectorAsUsage".equals(row.expectedKind())) {
                throw problem("Only explicit BindingConnectorAsUsage relationship removals are supported");
            }
            text(row.membershipId(), "removed relationship owning_membership_id"); text(row.ownerId(), "removed relationship expected_owner_id");
            exactName(row.ownerQualifiedName(), "removed relationship expected_owner_qualified_name");
            if (row.expectedSourceIds().isEmpty() || row.expectedTargetIds().isEmpty()) { throw problem("Removed bindings require captured sources and targets"); }
            row.expectedSourceIds().forEach(value -> text(value, "removed binding expected source ID"));
            row.expectedTargetIds().forEach(value -> text(value, "removed binding expected target ID"));
        }
    }

    public String description() { return description; }
    public String projectId() { return projectId; }
    public String expectedVersion() { return expectedVersion; }
    public String expectedSaveId() { return expectedSaveId; }
    public List<Part> parts() { return parts; }
    public List<RemovePart> removeParts() { return removeParts; }
    public List<RelationshipTarget> relationshipTargets() { return relationshipTargets; }
    public List<RemoveRelationship> removeRelationships() { return removeRelationships; }

    public void inspectProject(String project, String version, String save) {
        if (!projectId.equals(project) || !expectedVersion.equals(version) || !expectedSaveId.equals(save)) {
            throw problem("The open project's ID, saved version or save ID differs from this plan");
        }
    }

    /** A package-owned top-level part can derive isReference=true; persisted ownership is the edit guard. */
    public static void inspectExistingPart(Part part, String actualKind, String actualName,
            List<String> actualTypes, boolean primaryOwnedMember) {
        if (!"com.dassault_systemes.modeler.sysml.model.sysml.PartUsage".equals(actualKind)
                || !primaryOwnedMember || !part.qualifiedName().equals(actualName)) {
            throw problem("Expected one editable primary-owned part usage with the captured name: " + part.elementId());
        }
        if (!actualTypes.contains(part.expectedType())) { throw problem("The part's expected type changed: " + part.qualifiedName()); }
    }

    public static void inspectRelationshipState(String expectedKind, List<String> expectedSources, List<String> expectedTargets,
            String actualKind, List<String> actualSources, List<String> actualTargets) {
        if (!expectedKind.equals(actualKind) || !expectedSources.equals(actualSources) || !expectedTargets.equals(actualTargets)) {
            throw problem("The captured relationship kind/source/target changed");
        }
    }

    /** The same opaque saved-containment guard is used by the live adapter and the contract checks. */
    public static <T> void inspectProtected(Map<String, T> before, Map<String, T> after,
            Set<String> mutable, Set<String> removed) {
        for (Map.Entry<String, T> row : before.entrySet()) {
            if (removed.contains(row.getKey())) {
                if (after.containsKey(row.getKey())) { throw problem("A removed feature remains in saved containment: " + row.getKey()); }
            } else if (!mutable.contains(row.getKey()) && !java.util.Objects.equals(row.getValue(), after.get(row.getKey()))) {
                throw problem("An element outside the explicit instance update changed: " + row.getKey());
            }
        }
    }

    /** Numeric representation differences such as JSON 1 and native 1.0 are not state changes. */
    public static boolean sameValue(Object first, Object second) {
        if (first instanceof List<?> a && a.isEmpty()) { first = null; }
        if (second instanceof List<?> b && b.isEmpty()) { second = null; }
        if (first instanceof List<?> a && a.size() == 1) { first = a.get(0); }
        if (second instanceof List<?> b && b.size() == 1) { second = b.get(0); }
        if (first instanceof Number a && second instanceof Number b) {
            return new BigDecimal(a.toString()).compareTo(new BigDecimal(b.toString())) == 0;
        }
        if (first instanceof List<?> a && second instanceof List<?> b) {
            if (a.size() != b.size()) { return false; }
            for (int i = 0; i < a.size(); i++) { if (!sameValue(a.get(i), b.get(i))) { return false; } }
            return true;
        }
        return java.util.Objects.equals(first, second);
    }

    /** Convert JSON number classes to the documented literal-helper input types. */
    public static Object nativeValue(Object value) {
        if (value instanceof List<?> list) { return list.stream().map(InstanceConfigurationUpdatePlan::nativeValue).toList(); }
        if (!(value instanceof Number number)) { return value; }
        BigDecimal decimal = new BigDecimal(number.toString());
        if (decimal.scale() <= 0) {
            try { return decimal.intValueExact(); }
            catch (ArithmeticException outsideInteger) { throw problem("Integer literal exceeds the SysML v2 32-bit range; do not silently round it"); }
        }
        double real = decimal.doubleValue();
        if (!Double.isFinite(real)) { throw problem("A finite real value is required"); }
        return real;
    }

    /** Ordered divide-and-conquer grouping keeps native comma AST depth logarithmic for large matrices. */
    public static <T> T balancedSequence(List<T> values, java.util.function.BinaryOperator<T> combine) {
        if (values.isEmpty()) { throw problem("A nonempty sequence is required"); }
        List<T> level = new ArrayList<>(values);
        while (level.size() > 1) {
            List<T> next = new ArrayList<>((level.size() + 1) / 2);
            for (int i = 0; i < level.size(); i += 2) {
                next.add(i + 1 < level.size() ? combine.apply(level.get(i), level.get(i + 1)) : level.get(i));
            }
            level = next;
        }
        return level.get(0);
    }

    /** Flatten an ownership tree in declared order; null child lists identify leaves. */
    public static <T> List<T> orderedLeaves(T root, java.util.function.Function<T, List<T>> children) {
        java.util.ArrayDeque<T> pending = new java.util.ArrayDeque<>(); pending.add(root);
        Set<T> seen = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
        List<T> result = new ArrayList<>();
        while (!pending.isEmpty()) {
            T value = pending.removeLast();
            if (!seen.add(value)) { throw problem("An expression sequence contains an ownership cycle"); }
            List<T> nested = children.apply(value);
            if (nested == null) { result.add(value); }
            else {
                if (nested.isEmpty()) { throw problem("A comma expression requires input operands"); }
                for (int i = nested.size() - 1; i >= 0; i--) { pending.add(nested.get(i)); }
            }
        }
        return List.copyOf(result);
    }

    public static InstanceConfigurationUpdatePlan fromJson(Map<String, Object> input) {
        fields(input, Set.of("schema", "description", "project_id", "expected_project_version", "expected_save_id", "parts", "remove_parts", "relationship_targets", "remove_relationships"));
        if (!SCHEMA.equals(input.get("schema"))) { throw problem("Expected update schema " + SCHEMA); }
        List<Part> parts = new ArrayList<>();
        for (Object raw : Json.array(input.get("parts"))) {
            Map<String, Object> row = Json.object(raw);
            fields(row, Set.of("key", "element_id", "expected_qualified_name", "expected_type", "desired_type", "parent_id",
                    "expected_parent_qualified_name", "name", "inputs", "references", "remove_features"));
            List<Input> inputs = new ArrayList<>();
            for (Object item : array(row, "inputs")) {
                Map<String, Object> v = Json.object(item); fields(v, Set.of("name", "expected", "value"));
                if (!v.containsKey("expected") || !v.containsKey("value")) { throw problem("Inputs require explicit expected and value fields"); }
                inputs.add(new Input(string(v, "name"), immutableValue(v.get("expected")), immutableValue(v.get("value"))));
            }
            List<Reference> references = new ArrayList<>();
            for (Object item : array(row, "references")) {
                Map<String, Object> v = Json.object(item); fields(v, Set.of("name", "expected_targets", "targets"));
                List<String> expected = Json.array(v.get("expected_targets")).stream().map(Json::string).toList();
                List<Target> targets = new ArrayList<>();
                for (Object target : Json.array(v.get("targets"))) {
                    Map<String, Object> t = Json.object(target); fields(t, Set.of("element_id", "expected_qualified_name", "new_part_key"));
                    targets.add(new Target(optional(t, "element_id"), optionalName(t, "expected_qualified_name"), optional(t, "new_part_key")));
                }
                references.add(new Reference(string(v, "name"), expected, targets));
            }
            List<RemoveFeature> remove = new ArrayList<>();
            for (Object item : array(row, "remove_features")) {
                Map<String, Object> v = Json.object(item); fields(v, Set.of("element_id", "expected_name", "expected_value", "expected_targets"));
                List<String> expectedTargets = v.containsKey("expected_targets")
                        ? Json.array(v.get("expected_targets")).stream().map(Json::string).toList() : null;
                remove.add(new RemoveFeature(optional(v, "element_id"), string(v, "expected_name"),
                        immutableValue(v.get("expected_value")), expectedTargets, v.containsKey("expected_value")));
            }
            parts.add(new Part(string(row, "key"), optional(row, "element_id"), optionalName(row, "expected_qualified_name"),
                    optional(row, "expected_type"), string(row, "desired_type"), optional(row, "parent_id"),
                    optionalName(row, "expected_parent_qualified_name"), optional(row, "name"), inputs, references, remove));
        }
        List<RemovePart> removeParts = new ArrayList<>();
        for (Object item : array(input, "remove_parts")) {
            Map<String, Object> row = Json.object(item);
            fields(row, Set.of("element_id", "expected_qualified_name", "expected_type", "expected_owner_id",
                    "expected_owner_qualified_name", "expected_inputs", "expected_references"));
            Map<String, Object> inputs = Json.object(row.get("expected_inputs"));
            Map<String, List<String>> refs = new java.util.LinkedHashMap<>();
            Json.object(row.get("expected_references")).forEach((name, value) -> refs.put(name, Json.array(value).stream().map(Json::string).toList()));
            removeParts.add(new RemovePart(string(row, "element_id"), exactName(Json.string(row.get("expected_qualified_name")), "expected_qualified_name"),
                    string(row, "expected_type"), string(row, "expected_owner_id"), exactName(Json.string(row.get("expected_owner_qualified_name")), "expected_owner_qualified_name"), inputs, refs));
        }
        List<RelationshipTarget> relationships = new ArrayList<>();
        for (Object raw : array(input, "relationship_targets")) {
            Map<String, Object> row = Json.object(raw);
            fields(row, Set.of("element_id", "expected_kind", "expected_source_ids", "expected_target_ids", "targets"));
            List<Target> targets = new ArrayList<>();
            for (Object target : Json.array(row.get("targets"))) {
                Map<String, Object> t = Json.object(target); fields(t, Set.of("element_id", "expected_qualified_name", "new_part_key"));
                targets.add(new Target(optional(t, "element_id"), optionalName(t, "expected_qualified_name"), optional(t, "new_part_key")));
            }
            relationships.add(new RelationshipTarget(string(row, "element_id"), string(row, "expected_kind"),
                    Json.array(row.get("expected_source_ids")).stream().map(Json::string).toList(),
                    Json.array(row.get("expected_target_ids")).stream().map(Json::string).toList(), targets));
        }
        List<RemoveRelationship> removeRelationships = new ArrayList<>();
        for (Object raw : array(input, "remove_relationships")) {
            Map<String, Object> row = Json.object(raw);
            fields(row, Set.of("element_id", "expected_kind", "owning_membership_id", "expected_owner_id",
                    "expected_owner_qualified_name", "expected_source_ids", "expected_target_ids"));
            removeRelationships.add(new RemoveRelationship(string(row, "element_id"), string(row, "expected_kind"),
                    string(row, "owning_membership_id"), string(row, "expected_owner_id"),
                    exactName(Json.string(row.get("expected_owner_qualified_name")), "expected_owner_qualified_name"),
                    Json.array(row.get("expected_source_ids")).stream().map(Json::string).toList(),
                    Json.array(row.get("expected_target_ids")).stream().map(Json::string).toList()));
        }
        return new InstanceConfigurationUpdatePlan(string(input, "description"), string(input, "project_id"),
                string(input, "expected_project_version"), string(input, "expected_save_id"), parts, removeParts, relationships, removeRelationships);
    }

    private static Object immutableValue(Object value) {
        if (value instanceof List<?> list) { return list.stream().map(InstanceConfigurationUpdatePlan::immutableValue).toList(); }
        return value;
    }
    private static void checkedValue(Object value, boolean nullable) {
        if (value == null) { if (nullable) { return; } throw problem("Desired input values must be explicit scalars or nonempty flat lists"); }
        if (value instanceof List<?> list) {
            // The documented native literal helper represents an empty sequence by no value expression.
            if (list.isEmpty()) { return; }
            for (Object member : list) {
                if (member instanceof List<?>) { throw problem("Native input lists must be flat"); }
                checkedValue(member, false);
            }
        } else if (!(value instanceof String) && !(value instanceof Boolean) && !(value instanceof Number)) {
            throw problem("Input values must be JSON scalars or flat lists");
        }
        nativeValue(value);
    }
    private static List<Object> array(Map<String, Object> row, String key) { return row.containsKey(key) ? Json.array(row.get(key)) : List.of(); }
    private static String string(Map<String, Object> row, String key) { return text(Json.string(row.get(key)), key); }
    private static String optional(Map<String, Object> row, String key) { return row.containsKey(key) ? string(row, key) : null; }
    private static String optionalName(Map<String, Object> row, String key) {
        return row.containsKey(key) ? exactName(Json.string(row.get(key)), key) : null;
    }
    private static String exactName(String value, String field) {
        if (value == null || !value.equals(value.trim())) { throw problem("An exact unpadded " + field + " is required"); }
        for (int i = 0; i < value.length(); i++) { if (Character.isISOControl(value.charAt(i))) { throw problem("Control character in " + field); } }
        return value;
    }
    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) { throw problem("A nonempty unpadded " + field + " is required"); }
        for (int i = 0; i < value.length(); i++) { if (Character.isISOControl(value.charAt(i))) { throw problem("Control character in " + field); } }
        return value;
    }
    private static void fields(Map<String, Object> row, Set<String> allowed) {
        for (String key : row.keySet()) { if (!allowed.contains(key)) { throw problem("Unknown instance-update field: " + key); } }
    }
    private static IllegalArgumentException problem(String message) { return new IllegalArgumentException(message); }
}
