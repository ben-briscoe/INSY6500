package org.radiance.glue.cameo;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** SDK-free fixture adapter for the same semantic mapper used by the plugin.
 * It reads explicit resolved values; it does not interpret SysML or write XML.
 */
public final class SemanticFixtureExport {
    private SemanticFixtureExport() { }

    private static SemanticSnapshot.Node node(Object value) {
        Map<String, Object> row = Json.object(value);
        if (!Set.of("id", "element_id", "name", "types", "values", "references", "children")
                .containsAll(row.keySet())) {
            throw new IllegalArgumentException("Unknown semantic node field");
        }
        String id = Json.string(row.get("id"));
        List<String> types = Json.array(row.get("types")).stream().map(Json::string).toList();
        Map<String, List<String>> references = new LinkedHashMap<>();
        for (Map.Entry<String, Object> entry : Json.object(row.getOrDefault("references", Map.of())).entrySet()) {
            references.put(entry.getKey(), Json.array(entry.getValue()).stream().map(Json::string).toList());
        }
        List<SemanticSnapshot.Node> children = Json.array(row.getOrDefault("children", List.of())).stream()
                .map(SemanticFixtureExport::node).toList();
        return new SemanticSnapshot.Node(id, Json.string(row.getOrDefault("element_id", id)),
                Json.string(row.get("name")), types, Json.object(row.getOrDefault("values", Map.of())),
                references, children);
    }

    public static void main(String[] arguments) throws Exception {
        Path snapshot = null, output = null, resourceRoot = null;
        List<Path> manifests = new ArrayList<>();
        List<String> libraryPaths = new ArrayList<>();
        for (int index = 0; index < arguments.length; index += 2) {
            if (index + 1 == arguments.length) { throw new IllegalArgumentException("Option needs a value"); }
            switch (arguments[index]) {
                case "--snapshot" -> snapshot = Path.of(arguments[index + 1]);
                case "--output" -> output = Path.of(arguments[index + 1]);
                case "--resource-root" -> resourceRoot = Path.of(arguments[index + 1]);
                case "--manifest" -> manifests.add(Path.of(arguments[index + 1]));
                case "--library-path" -> libraryPaths.add(arguments[index + 1]);
                default -> throw new IllegalArgumentException("Unknown option: " + arguments[index]);
            }
        }
        if (snapshot == null || output == null || manifests.isEmpty()) {
            throw new IllegalArgumentException("Provide --snapshot, --output and at least one --manifest");
        }
        Map<String, Object> fixture = Json.object(Json.parse(Files.readString(snapshot)));
        if (!"glue-cameo-semantic-instance-fixture-v1".equals(fixture.get("schema"))
                || !Set.of("schema", "selected", "inventory").containsAll(fixture.keySet())) {
            throw new IllegalArgumentException("Expected an explicit resolved semantic-instance fixture");
        }
        Bindings bindings = Bindings.load(manifests);
        SemanticSnapshot.Snapshot semantic = new SemanticSnapshot.Snapshot(node(fixture.get("selected")),
                Json.object(fixture.getOrDefault("inventory", Map.of())));
        Map<String, Object> request = new RequestMapper(bindings).request(semantic.selected(), libraryPaths);
        ExternalInputResources.resolve(bindings, semantic, request,
                resourceRoot == null ? output.toAbsolutePath().getParent() : resourceRoot, value -> value);
        Map<String, Object> metadata = Json.object(request.get("metadata"));
        metadata.put("snapshot_source", "sdk-independent-semantic-instance-fixture");
        metadata.put("live_cameo_verified", false);
        request.put("metadata", metadata);
        Files.createDirectories(output.toAbsolutePath().getParent());
        Files.writeString(output, Json.write(request) + "\n");
        System.out.println(Json.write(Map.of("valid", true, "request", output.toAbsolutePath().toString(),
                "libraries", request.get("libraries"), "live_cameo_verified", false)));
    }
}
