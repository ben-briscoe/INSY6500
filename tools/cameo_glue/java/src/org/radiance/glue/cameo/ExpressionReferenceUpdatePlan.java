package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Retarget one existing explicit reference in an attribute's owned value expression. */
public final class ExpressionReferenceUpdatePlan {
    public static final String SCHEMA = "glue-cameo-expression-reference-update-v1";

    public record Update(String attributeId, String attributeQualifiedName,
                         String expectedReferentId, String expectedReferentQualifiedName,
                         String desiredReferentId, String desiredReferentQualifiedName) {
        public Update {
            attributeId = id(attributeId, "attribute_id");
            attributeQualifiedName = name(attributeQualifiedName, "attribute_qualified_name");
            expectedReferentId = id(expectedReferentId, "expected_referent_id");
            expectedReferentQualifiedName = name(expectedReferentQualifiedName, "expected_referent_qualified_name");
            desiredReferentId = id(desiredReferentId, "desired_referent_id");
            desiredReferentQualifiedName = name(desiredReferentQualifiedName, "desired_referent_qualified_name");
            if (attributeId.equals(expectedReferentId) || attributeId.equals(desiredReferentId)) {
                throw new IllegalArgumentException("The attribute and referenced features must have distinct IDs");
            }
        }
    }

    private final String description;
    private final List<Update> updates;

    public ExpressionReferenceUpdatePlan(String description, List<Update> updates) {
        this.description = id(description, "description");
        this.updates = List.copyOf(updates);
        if (this.updates.isEmpty()) { throw new IllegalArgumentException("At least one expression update is required"); }
        Set<String> attributes = new LinkedHashSet<>();
        for (Update update : this.updates) {
            if (!attributes.add(update.attributeId())) {
                throw new IllegalArgumentException("Each attribute can occur only once in an expression update plan");
            }
        }
    }

    public String description() { return description; }
    public List<Update> updates() { return updates; }

    public static ExpressionReferenceUpdatePlan fromJson(Map<String, Object> input) {
        keys(input, Set.of("schema", "description", "updates"));
        if (!SCHEMA.equals(input.get("schema"))) {
            throw new IllegalArgumentException("Expected update schema " + SCHEMA);
        }
        List<Update> updates = new ArrayList<>();
        for (Object raw : Json.array(input.get("updates"))) {
            Map<String, Object> row = Json.object(raw);
            keys(row, Set.of("attribute_id", "attribute_qualified_name", "expected_referent_id",
                    "expected_referent_qualified_name", "desired_referent_id", "desired_referent_qualified_name"));
            updates.add(new Update(Json.string(row.get("attribute_id")), Json.string(row.get("attribute_qualified_name")),
                    Json.string(row.get("expected_referent_id")), Json.string(row.get("expected_referent_qualified_name")),
                    Json.string(row.get("desired_referent_id")), Json.string(row.get("desired_referent_qualified_name"))));
        }
        return new ExpressionReferenceUpdatePlan(input.containsKey("description") ? Json.string(input.get("description"))
                : "Retarget existing attribute expression references", updates);
    }

    /** Anonymous redefinitions may have an empty qualified name; identity is always explicit. */
    public static void inspect(Update update, String attributeId, String attributeName,
                               String referentId, String referentName, int candidateCount) {
        if (!update.attributeId().equals(attributeId) || !update.attributeQualifiedName().equals(attributeName)) {
            throw new IllegalArgumentException("The attribute identity or name changed since capture");
        }
        if (!update.expectedReferentId().equals(referentId)
                || !update.expectedReferentQualifiedName().equals(referentName)) {
            throw new IllegalArgumentException("The expected referenced feature changed since capture");
        }
        if (candidateCount != 1) {
            throw new IllegalArgumentException("Expected exactly one explicit editable expression-reference membership; found "
                    + candidateCount);
        }
    }

    /** A selected membership must be part of the before-state, never synthesized only for postconditions. */
    public static void requireIndexedMembership(String membershipId, String expectedReferentId,
                                                Map<String, String> indexedTargets) {
        if (!expectedReferentId.equals(indexedTargets.get(membershipId))) {
            throw new IllegalArgumentException("The selected expression membership is absent from the saved-containment index "
                    + "or its indexed target differs: " + membershipId);
        }
    }

    private static String id(String value, String field) {
        String checked = name(value, field);
        if (checked.isEmpty()) { throw new IllegalArgumentException("A nonempty " + field + " is required"); }
        return checked;
    }

    private static String name(String value, String field) {
        if (value == null || !value.equals(value.trim())) {
            throw new IllegalArgumentException("An exact unpadded " + field + " is required");
        }
        for (int index = 0; index < value.length(); index++) {
            if (Character.isISOControl(value.charAt(index))) {
                throw new IllegalArgumentException("Control character in " + field);
            }
        }
        return value;
    }

    private static void keys(Map<String, Object> input, Set<String> allowed) {
        for (String key : input.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown expression-reference field: " + key); }
        }
    }
}
