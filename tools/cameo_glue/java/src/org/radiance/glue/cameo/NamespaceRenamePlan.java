package org.radiance.glue.cameo;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;

/** Exact identity guard for renaming one existing library package. */
public final class NamespaceRenamePlan {
    public static final String SCHEMA = "glue-cameo-namespace-rename-v1";
    private final String description;
    private final String projectId;
    private final String expectedNamespace;
    private final String desiredName;
    private final String namespaceElementId;
    private final Map<String, String> definitions;

    public NamespaceRenamePlan(String description, String projectId, String expectedNamespace, String desiredName,
                               String namespaceElementId, Map<String, String> expectedDirectDefinitionIds) {
        this.description = text(description, "description");
        this.projectId = text(projectId, "project_id");
        this.expectedNamespace = text(expectedNamespace, "expected_namespace");
        this.desiredName = text(desiredName, "desired_name");
        if (!desiredName.matches("[A-Za-z_][A-Za-z0-9_]*")) {
            throw new IllegalArgumentException("desired_name must be a simple SysML identifier");
        }
        this.namespaceElementId = namespaceElementId == null ? null : text(namespaceElementId, "namespace_element_id");
        Map<String, String> copied = new LinkedHashMap<>();
        Set<String> ids = new LinkedHashSet<>();
        for (Map.Entry<String, String> entry : expectedDirectDefinitionIds.entrySet()) {
            String name = text(entry.getKey(), "definition name");
            String prefix = expectedNamespace + "::";
            if (!name.startsWith(prefix) || !name.substring(prefix.length()).matches("[A-Za-z_][A-Za-z0-9_]*")) {
                throw new IllegalArgumentException("Each expected definition must be a direct named member of the old namespace");
            }
            String id = text(entry.getValue(), "definition ID");
            if (!ids.add(id) || id.equals(this.namespaceElementId)) {
                throw new IllegalArgumentException("Expected definition IDs must be distinct");
            }
            copied.put(name, id);
        }
        if (copied.isEmpty() && this.namespaceElementId == null) {
            throw new IllegalArgumentException("Expected direct definitions are required unless the namespace element ID is pinned");
        }
        this.definitions = Collections.unmodifiableMap(copied);
    }

    public String description() { return description; }
    public String projectId() { return projectId; }
    public String expectedNamespace() { return expectedNamespace; }
    public String desiredName() { return desiredName; }
    public String namespaceElementId() { return namespaceElementId; }
    public Map<String, String> expectedDirectDefinitionIds() { return definitions; }
    public String desiredNamespace() {
        int separator = expectedNamespace.lastIndexOf("::");
        return (separator < 0 ? "" : expectedNamespace.substring(0, separator + 2)) + desiredName;
    }

    public String renamedDefinition(String oldName) {
        if (!definitions.containsKey(oldName)) { throw new IllegalArgumentException("Definition is outside the guarded rename"); }
        return desiredNamespace() + oldName.substring(expectedNamespace.length());
    }

    public void inspect(String actualProjectId, String actualNamespace, String actualNamespaceId,
                        Map<String, String> actualDirectDefinitionIds) {
        if (!projectId.equals(actualProjectId)) { throw new IllegalArgumentException("The open project ID differs from the rename plan"); }
        if (!expectedNamespace.equals(actualNamespace)) { throw new IllegalArgumentException("The namespace name changed since preview"); }
        if (namespaceElementId != null && !namespaceElementId.equals(actualNamespaceId)) {
            throw new IllegalArgumentException("The namespace element ID differs from the rename plan");
        }
        if (!definitions.equals(actualDirectDefinitionIds)) {
            throw new IllegalArgumentException("The complete direct definition name/ID inventory differs from the rename plan");
        }
    }

    public static NamespaceRenamePlan fromJson(Map<String, Object> input) {
        Set<String> allowed = Set.of("schema", "description", "project_id", "expected_namespace", "desired_name",
                "namespace_element_id", "expected_direct_definition_ids");
        for (String key : input.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown namespace-rename field: " + key); }
        }
        if (!SCHEMA.equals(input.get("schema"))) { throw new IllegalArgumentException("Expected update schema " + SCHEMA); }
        Map<String, String> definitions = new LinkedHashMap<>();
        for (Map.Entry<String, Object> entry : Json.object(input.get("expected_direct_definition_ids")).entrySet()) {
            definitions.put(entry.getKey(), Json.string(entry.getValue()));
        }
        return new NamespaceRenamePlan(input.containsKey("description") ? Json.string(input.get("description"))
                : "Rename Glue library namespace", Json.string(input.get("project_id")),
                Json.string(input.get("expected_namespace")), Json.string(input.get("desired_name")),
                input.containsKey("namespace_element_id") ? Json.string(input.get("namespace_element_id")) : null, definitions);
    }

    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        for (int index = 0; index < value.length(); index++) {
            if (Character.isISOControl(value.charAt(index))) { throw new IllegalArgumentException("Control character in " + field); }
        }
        return value;
    }
}
