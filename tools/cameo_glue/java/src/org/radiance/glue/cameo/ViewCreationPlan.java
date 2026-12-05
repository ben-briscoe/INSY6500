package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Adds new diagram views; never names an existing diagram as a mutation target. */
public record ViewCreationPlan(String description, String projectId, String expectedVersion, String expectedSaveId,
                               String sdkBuild, List<View> views) {
    public static final String SCHEMA = "glue-cameo-view-create-plan-v1";
    public static final String SDK_BUILD = "2026.1.0-42-b71a9669";

    public record Node(String key, String elementId, int x, int y, int width, int height) {
        public Node {
            key = text(key, "node key"); elementId = text(elementId, "element_id");
            if (x < 0 || y < 0 || width < 40 || height < 24) {
                throw new IllegalArgumentException("Node coordinates must be nonnegative and dimensions at least 40 by 24");
            }
        }
    }
    /** A missing elementId creates a new dependency owned by the new view only. */
    public record Edge(String source, String target, String elementId, String name) {
        public Edge {
            source = text(source, "source"); target = text(target, "target");
            if (elementId != null) { elementId = text(elementId, "edge element_id"); }
            name = name == null ? "" : name;
            if (!name.isEmpty()) { name = text(name, "edge name"); }
            if (source.equals(target)) { throw new IllegalArgumentException("Self edges are not supported"); }
        }
    }
    public record View(String ownerId, String ownerQualifiedName, String name, String typeSourceViewId,
                       List<Node> nodes, List<Edge> edges) {
        public View {
            ownerId = text(ownerId, "owner_id"); ownerQualifiedName = text(ownerQualifiedName, "owner_qualified_name");
            name = text(name, "name"); typeSourceViewId = text(typeSourceViewId, "type_source_view_id");
            nodes = List.copyOf(nodes); edges = List.copyOf(edges);
            if (nodes.isEmpty() || nodes.size() > 256 || edges.size() > 512) {
                throw new IllegalArgumentException("A view requires 1 to 256 nodes and at most 512 edges");
            }
            Set<String> keys = new HashSet<>();
            for (Node node : nodes) {
                if (!keys.add(node.key())) { throw new IllegalArgumentException("Node keys must be unique in each view"); }
            }
            for (Edge edge : edges) {
                if (!keys.contains(edge.source()) || !keys.contains(edge.target())) {
                    throw new IllegalArgumentException("Each edge endpoint must name a node in the same view");
                }
            }
        }
    }
    public ViewCreationPlan {
        description = text(description, "description"); projectId = text(projectId, "project_id");
        expectedVersion = text(expectedVersion, "expected_project_version");
        expectedSaveId = text(expectedSaveId, "expected_save_id"); sdkBuild = text(sdkBuild, "sdk_build");
        if (!SDK_BUILD.equals(sdkBuild)) { throw new IllegalArgumentException("View creation requires SDK build " + SDK_BUILD); }
        views = List.copyOf(views);
        if (views.isEmpty() || views.size() > 32) { throw new IllegalArgumentException("Provide 1 to 32 new views"); }
        Set<String> names = new HashSet<>();
        for (View view : views) {
            if (!names.add(view.ownerId() + "\0" + view.name())) {
                throw new IllegalArgumentException("New view names must be unique under each owner");
            }
        }
    }
    public void inspectProject(String id, String version, String saveId) {
        if (!projectId.equals(id) || !expectedVersion.equals(version) || !expectedSaveId.equals(saveId)) {
            throw new IllegalArgumentException("The open project's ID, saved version or save ID differs from this view plan");
        }
    }
    public static ViewCreationPlan fromJson(Map<String, Object> input) {
        keys(input, Set.of("schema", "description", "project_id", "expected_project_version", "expected_save_id", "sdk_build", "views"));
        if (!SCHEMA.equals(input.get("schema"))) { throw new IllegalArgumentException("Expected update schema " + SCHEMA); }
        List<View> views = new ArrayList<>();
        for (Object value : Json.array(input.get("views"))) {
            Map<String, Object> row = Json.object(value);
            keys(row, Set.of("owner_id", "owner_qualified_name", "name", "type_source_view_id", "nodes", "edges"));
            List<Node> nodes = new ArrayList<>(); List<Edge> edges = new ArrayList<>();
            for (Object item : Json.array(row.get("nodes"))) {
                Map<String, Object> node = Json.object(item);
                keys(node, Set.of("key", "element_id", "x", "y", "width", "height"));
                nodes.add(new Node(Json.string(node.get("key")), Json.string(node.get("element_id")), optionalNumber(node, "x", 40 + (nodes.size() % 3) * 280),
                        optionalNumber(node, "y", 40 + (nodes.size() / 3) * 140), optionalNumber(node, "width", 220), optionalNumber(node, "height", 80)));
            }
            for (Object item : row.containsKey("edges") ? Json.array(row.get("edges")) : List.of()) {
                Map<String, Object> edge = Json.object(item);
                keys(edge, Set.of("source", "target", "element_id", "name"));
                edges.add(new Edge(Json.string(edge.get("source")), Json.string(edge.get("target")),
                        edge.containsKey("element_id") ? Json.string(edge.get("element_id")) : null,
                        edge.containsKey("name") ? Json.string(edge.get("name")) : ""));
            }
            views.add(new View(Json.string(row.get("owner_id")), Json.string(row.get("owner_qualified_name")),
                    Json.string(row.get("name")), Json.string(row.get("type_source_view_id")), nodes, edges));
        }
        return new ViewCreationPlan(input.containsKey("description") ? Json.string(input.get("description")) : "Create focused views",
                Json.string(input.get("project_id")), Json.string(input.get("expected_project_version")),
                Json.string(input.get("expected_save_id")), Json.string(input.get("sdk_build")), views);
    }
    private static int optionalNumber(Map<String, Object> row, String name, int fallback) {
        if (!row.containsKey(name)) { return fallback; }
        return number(row, name);
    }
    private static int number(Map<String, Object> row, String name) {
        Object value = row.get(name);
        if (!(value instanceof Number number) || !Double.isFinite(number.doubleValue())
                || number.doubleValue() != number.intValue()) { throw new IllegalArgumentException("An integer " + name + " is required"); }
        return number.intValue();
    }
    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())
                || value.chars().anyMatch(Character::isISOControl)) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        return value;
    }
    private static void keys(Map<String, Object> value, Set<String> allowed) {
        for (String key : value.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown view-creation field: " + key); }
        }
    }
}
