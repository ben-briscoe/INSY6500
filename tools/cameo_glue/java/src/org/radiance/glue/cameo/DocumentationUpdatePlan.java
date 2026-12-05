package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Exact-body edits to existing owned documentation; never replaces model elements. */
public final class DocumentationUpdatePlan {
    public static final String SCHEMA = "glue-cameo-documentation-update-v1";

    public record Update(String elementId, String qualifiedName, String documentationId,
                         String expectedBody, String desiredBody) {
        public Update {
            elementId = identifier(elementId, "element_id");
            qualifiedName = identifier(qualifiedName, "qualified_name");
            documentationId = identifier(documentationId, "documentation_id");
            expectedBody = body(expectedBody, "expected_body");
            desiredBody = body(desiredBody, "desired_body");
            if (elementId.equals(documentationId)) {
                throw new IllegalArgumentException("Documentation and its owner must have distinct IDs");
            }
        }
    }

    private final String description;
    private final List<Update> updates;

    public DocumentationUpdatePlan(String description, List<Update> updates) {
        this.description = identifier(description, "description");
        this.updates = List.copyOf(updates);
        if (this.updates.isEmpty() || this.updates.size() > 256) {
            throw new IllegalArgumentException("Provide between 1 and 256 documentation updates");
        }
        Set<String> owners = new LinkedHashSet<>();
        Set<String> documents = new LinkedHashSet<>();
        for (Update update : this.updates) {
            if (!owners.add(update.elementId()) || !documents.add(update.documentationId())) {
                throw new IllegalArgumentException("Each owner and documentation ID must occur once");
            }
        }
    }

    public String description() { return description; }
    public List<Update> updates() { return updates; }

    public static DocumentationUpdatePlan fromJson(Map<String, Object> input) {
        keys(input, Set.of("schema", "description", "updates"));
        if (!SCHEMA.equals(input.get("schema"))) {
            throw new IllegalArgumentException("Expected update schema " + SCHEMA);
        }
        List<Update> updates = new ArrayList<>();
        for (Object raw : Json.array(input.get("updates"))) {
            Map<String, Object> row = Json.object(raw);
            keys(row, Set.of("element_id", "qualified_name", "documentation_id", "expected_body", "desired_body"));
            updates.add(new Update(Json.string(row.get("element_id")), Json.string(row.get("qualified_name")),
                    Json.string(row.get("documentation_id")), Json.string(row.get("expected_body")),
                    Json.string(row.get("desired_body"))));
        }
        return new DocumentationUpdatePlan(input.containsKey("description") ? Json.string(input.get("description"))
                : "Update existing component documentation", updates);
    }

    /** A stale document is rejected before mutation, including whitespace-only changes. */
    public static boolean inspect(Update update, String currentBody) {
        if (!update.expectedBody().equals(currentBody)) {
            throw new IllegalArgumentException("Documentation changed since capture for " + update.qualifiedName());
        }
        return !update.desiredBody().equals(currentBody);
    }

    private static String identifier(String value, String field) {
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

    private static String body(String value, String field) {
        if (value == null || value.length() > 262144 || value.indexOf('\0') >= 0) {
            throw new IllegalArgumentException("A text " + field + " of at most 262144 characters is required");
        }
        return value;
    }

    private static void keys(Map<String, Object> input, Set<String> allowed) {
        for (String key : input.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown documentation-update field: " + key); }
        }
    }
}
