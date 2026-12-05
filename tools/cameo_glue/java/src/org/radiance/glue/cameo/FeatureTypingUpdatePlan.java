package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** A bounded change to the type of an existing owned reference part. */
public final class FeatureTypingUpdatePlan {
    public static final String SCHEMA = "glue-cameo-feature-typing-update-v1";

    public record Update(String elementId, String qualifiedName, String ownerElementId,
                         String ownerQualifiedName, String typingElementId,
                         String expectedType, String desiredType) {
        public Update {
            elementId = text(elementId, "element_id");
            qualifiedName = qualified(qualifiedName, "qualified_name");
            ownerElementId = text(ownerElementId, "owner_element_id");
            ownerQualifiedName = qualified(ownerQualifiedName, "owner_qualified_name");
            typingElementId = text(typingElementId, "typing_element_id");
            expectedType = qualified(expectedType, "expected_type");
            desiredType = qualified(desiredType, "desired_type");
            if (elementId.equals(ownerElementId) || elementId.equals(typingElementId)
                    || ownerElementId.equals(typingElementId)) {
                throw new IllegalArgumentException("Feature, owner and typing IDs must be distinct");
            }
        }

        public Map<String, Object> report() {
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("element_id", elementId);
            result.put("qualified_name", qualifiedName);
            result.put("owner_element_id", ownerElementId);
            result.put("owner_qualified_name", ownerQualifiedName);
            result.put("typing_element_id", typingElementId);
            result.put("expected_type", expectedType);
            result.put("desired_type", desiredType);
            result.put("changed", !expectedType.equals(desiredType));
            return result;
        }
    }

    /** Identity and declared type captured from the public SDK at preflight. */
    public record State(String elementId, String qualifiedName, String ownerElementId,
                        String ownerQualifiedName, String typingElementId, String declaredType) { }

    private final String description;
    private final List<Update> updates;

    public FeatureTypingUpdatePlan(String description, List<Update> updates) {
        this.description = text(description, "description");
        this.updates = List.copyOf(updates);
        if (this.updates.isEmpty()) { throw new IllegalArgumentException("At least one update is required"); }
        Set<String> ids = new LinkedHashSet<>();
        Set<String> names = new LinkedHashSet<>();
        Set<String> typings = new LinkedHashSet<>();
        for (Update update : this.updates) {
            if (!ids.add(update.elementId()) || !names.add(update.qualifiedName())
                    || !typings.add(update.typingElementId())) {
                throw new IllegalArgumentException("A feature or typing occurs more than once in the update plan");
            }
        }
    }

    public String description() { return description; }
    public List<Update> updates() { return updates; }

    public static FeatureTypingUpdatePlan fromJson(Map<String, Object> input) {
        keys(input, Set.of("schema", "description", "updates"));
        if (!SCHEMA.equals(input.get("schema"))) {
            throw new IllegalArgumentException("Expected update schema " + SCHEMA);
        }
        List<Update> rows = new ArrayList<>();
        for (Object raw : Json.array(input.get("updates"))) {
            Map<String, Object> row = Json.object(raw);
            keys(row, Set.of("element_id", "qualified_name", "owner_element_id", "owner_qualified_name",
                    "typing_element_id", "expected_type", "desired_type"));
            rows.add(new Update(Json.string(row.get("element_id")), Json.string(row.get("qualified_name")),
                    Json.string(row.get("owner_element_id")), Json.string(row.get("owner_qualified_name")),
                    Json.string(row.get("typing_element_id")), Json.string(row.get("expected_type")),
                    Json.string(row.get("desired_type"))));
        }
        return new FeatureTypingUpdatePlan(input.containsKey("description")
                ? Json.string(input.get("description")) : "Update existing Glue reference types", rows);
    }

    /** Return whether a write is needed, after exact identity and stale-state checks. */
    public static boolean inspect(Update update, State current) {
        same("feature ID", update.elementId(), current.elementId());
        same("feature name", update.qualifiedName(), current.qualifiedName());
        same("owner ID", update.ownerElementId(), current.ownerElementId());
        same("owner name", update.ownerQualifiedName(), current.ownerQualifiedName());
        same("typing ID", update.typingElementId(), current.typingElementId());
        same("declared type", update.expectedType(), current.declaredType());
        return !update.expectedType().equals(update.desiredType());
    }

    private static void same(String field, String expected, String current) {
        if (!expected.equals(current)) {
            throw new IllegalArgumentException("The " + field + " changed since preview; expected "
                    + expected + ", found " + current);
        }
    }

    private static void keys(Map<String, Object> row, Set<String> allowed) {
        for (String key : row.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown update field: " + key); }
        }
    }

    private static String qualified(String value, String field) {
        String result = text(value, field);
        if (!result.contains("::")) { throw new IllegalArgumentException("Fully qualified " + field + " required"); }
        return result;
    }

    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        for (int index = 0; index < value.length(); index++) {
            if (Character.isISOControl(value.charAt(index))) {
                throw new IllegalArgumentException("Control character in " + field);
            }
        }
        return value;
    }
}
