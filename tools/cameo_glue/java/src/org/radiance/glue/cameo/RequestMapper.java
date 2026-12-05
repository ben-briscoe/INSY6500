package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.UnaryOperator;

/** Maps semantic instances to Core's request vocabulary; constructs no native objects or XML. */
public final class RequestMapper {
    private final Bindings bindings;
    private final Set<String> ids = new LinkedHashSet<>();
    private final Set<String> libraries = new LinkedHashSet<>();
    private final List<Map<String, Object>> nodes = new ArrayList<>();
    private final List<Map<String, Object>> resources = new ArrayList<>();
    private final UnaryOperator<String> resourcePath;

    public RequestMapper(Bindings bindings) { this(bindings, value -> value); }
    public RequestMapper(Bindings bindings, UnaryOperator<String> resourcePath) {
        this.bindings = bindings; this.resourcePath = resourcePath;
    }

    public Map<String, Object> request(SemanticSnapshot.Node selected, List<String> libraryPaths) {
        ids.clear(); libraries.clear(); nodes.clear(); resources.clear();
        Bindings.Effective root = binding(selected);
        if (!root.model().executionRole().equals("executor")) {
            throw new IllegalArgumentException("Select a concrete Executor instance, not a library definition or a component");
        }
        Map<String, Object> executor = mapped(selected, root);
        List<Object> systems = children(selected, "executor");
        if (systems.isEmpty()) { throw new IllegalArgumentException("The selected Executor contains no concrete systems"); }
        for (Map<String, Object> node : nodes) {
            for (Object targets : Json.object(node.get("references")).values()) {
                List<?> list = targets instanceof List<?> values ? values : List.of(targets);
                for (Object target : list) {
                    if (!ids.contains(target.toString())) { throw new IllegalArgumentException("Reference points outside selected instance: " + target); }
                }
            }
        }
        Map<String, Object> request = new LinkedHashMap<>();
        request.put("schema", "glue-composition-v1");
        request.put("version", 1);
        request.put("executor", executor);
        request.put("systems", systems);
        request.put("libraries", List.copyOf(libraries));
        request.put("library_paths", List.copyOf(libraryPaths));
        request.put("metadata", Map.of("schema", "glue-cameo-request-provenance-v1",
                "selected_instance_id", selected.id(), "resources", List.copyOf(resources)));
        return request;
    }

    private List<Object> children(SemanticSnapshot.Node parent, String parentRole) {
        List<Object> result = new ArrayList<>();
        Set<String> names = new LinkedHashSet<>();
        for (SemanticSnapshot.Node child : parent.children()) {
            Bindings.Effective binding = binding(child);
            if (binding.model().role().equals("transparent-assembly")) {
                for (Object nested : children(child, parentRole)) {
                    String name = Json.string(Json.object(nested).get("name"));
                    if (!names.add(name)) { throw new IllegalArgumentException("Duplicate native child name: " + name); }
                    result.add(nested);
                }
                continue;
            }
            if (parentRole.equals("executor") != binding.model().executionRole().equals("system")) {
                throw new IllegalArgumentException("Invalid native containment for " + child.name());
            }
            Map<String, Object> node = mapped(child, binding);
            if (!names.add(Json.string(node.get("name")))) {
                throw new IllegalArgumentException("Duplicate native child name: " + child.name());
            }
            if (!child.children().isEmpty()) {
                if (binding.children().isEmpty()) {
                    throw new IllegalArgumentException("Native model does not own children: " + child.name());
                }
                node.put("children", children(child, binding.model().executionRole()));
            }
            result.add(node);
        }
        return result;
    }

    private Bindings.Effective binding(SemanticSnapshot.Node node) {
        try { return bindings.effective(node.types()); }
        catch (IllegalArgumentException failure) {
            throw new IllegalArgumentException("Cannot export part " + node.name() + " [occurrence=" + node.id()
                    + "; element=" + node.elementId() + "]: " + failure.getMessage(), failure);
        }
    }

    private Map<String, Object> mapped(SemanticSnapshot.Node source, Bindings.Effective binding) {
        if (!ids.add(source.id())) { throw new IllegalArgumentException("Duplicate occurrence identity: " + source.id()); }
        if (!binding.model().library().isEmpty()) { libraries.add(binding.model().library()); }
        Map<String, Object> node = new LinkedHashMap<>();
        node.put("id", source.id());
        node.put("name", nativeName(source));
        node.put("type", binding.model().nativeType());
        for (String feature : source.values().keySet()) {
            if (binding.inputs().containsKey(feature)) { continue; }
            String reason = binding.forbiddenInputs().get(feature);
            if (reason != null) {
                throw new IllegalArgumentException("Input is unavailable on this native type: "
                        + source.id() + "." + feature + " (" + reason + ")");
            }
            throw new IllegalArgumentException("Supplied value has no native input binding: "
                    + source.id() + "." + feature);
        }
        Map<String, Object> inputs = new LinkedHashMap<>();
        for (Map.Entry<String, Object> entry : binding.inputs().entrySet()) {
            if (!source.values().containsKey(entry.getKey())) { continue; } // Retain native defaults.
            Object value = source.values().get(entry.getKey());
            if (value == null) { throw new IllegalArgumentException("Unresolved/null value: " + source.id() + "." + entry.getKey()); }
            Map<String, Object> metadata = Json.object(entry.getValue());
            if (metadata.containsKey("resource_role")) {
                Object original = value;
                if (value instanceof List<?> paths) {
                    List<String> mappedPaths = new ArrayList<>();
                    for (Object path : paths) { mappedPaths.add(resourcePath.apply(Json.string(path))); }
                    value = List.copyOf(mappedPaths);
                } else {
                    value = resourcePath.apply(Json.string(value));
                }
                resources.add(Map.of("source_id", source.id(), "feature", entry.getKey(),
                        "native_input", metadata.get("path"), "role", metadata.get("resource_role"),
                        "source_value", original, "native_value", value));
            }
            if (metadata.containsKey("units") && !(value instanceof Map<?, ?>)) {
                value = Map.of("value", value, "units", Json.string(metadata.get("units")));
            }
            String path = Json.string(metadata.get("path"));
            if (inputs.putIfAbsent(path, value) != null) { throw new IllegalArgumentException("Duplicate native input binding: " + path); }
        }
        Map<String, Object> references = new LinkedHashMap<>();
        for (String feature : source.references().keySet()) {
            if (binding.references().containsKey(feature)) { continue; }
            String reason = binding.forbiddenReferences().get(feature);
            if (reason != null) {
                throw new IllegalArgumentException("Reference is unavailable on this native type: "
                        + source.id() + "." + feature + " (" + reason + ")");
            }
            throw new IllegalArgumentException("Supplied reference has no native reference binding: "
                    + source.id() + "." + feature);
        }
        for (Map.Entry<String, Object> entry : binding.references().entrySet()) {
            List<String> targets = source.references().get(entry.getKey());
            if (targets == null || targets.isEmpty()) { continue; } // Native requiredness is validated by Core.
            Map<String, Object> metadata = Json.object(entry.getValue());
            boolean many = Boolean.TRUE.equals(metadata.get("many"));
            if (!many && targets.size() != 1) { throw new IllegalArgumentException("Scalar reference has multiple targets: " + entry.getKey()); }
            references.put(Json.string(metadata.get("name")), many ? targets : targets.get(0));
        }
        node.put("inputs", inputs);
        node.put("references", references);
        nodes.add(node);
        return node;
    }

    private static String nativeName(SemanticSnapshot.Node node) {
        String name = node.name().isBlank() ? "part_" + Integer.toUnsignedString(node.id().hashCode(), 16) : node.name();
        // Display names remain in the semantic snapshot; native paths use legal identifiers.
        name = name.replaceAll("[^A-Za-z0-9_]", "_");
        if (Character.isDigit(name.charAt(0))) { name = "part_" + name; }
        return name;
    }
}
