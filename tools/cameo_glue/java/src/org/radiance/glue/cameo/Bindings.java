package org.radiance.glue.cameo;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Explicit versioned semantic bindings; no comments or model text are scraped. */
public final class Bindings {
    public record Definition(String sysmlType, String nativeType, String role, String executionRole,
            String library, Map<String, Object> inputs, Map<String, Object> references,
            String children, Map<String, Object> raw) { }
    public record Effective(Definition model, Map<String, Object> inputs,
            Map<String, Object> references, String children, Map<String, String> forbiddenInputs,
            Map<String, String> forbiddenReferences) {
        /** Inherited defaults/derived observations are not instance assignments. */
        public String forbiddenAssignmentReason(String feature, String occurrenceId,
                String owningTypeId, boolean hasOwnedExpression) {
            if (!hasOwnedExpression || !occurrenceId.equals(owningTypeId)) { return null; }
            return forbiddenInputs.get(feature);
        }

        public String forbiddenReferenceAssignmentReason(String feature, String occurrenceId,
                String owningTypeId, boolean hasOwnedAssignment) {
            if (!hasOwnedAssignment || !occurrenceId.equals(owningTypeId)) { return null; }
            return forbiddenReferences.get(feature);
        }
    }
    private final List<Map<String, Object>> manifests = new ArrayList<>();
    private final Map<String, Definition> definitions = new LinkedHashMap<>();

    public static Bindings load(List<Path> paths) throws IOException {
        Bindings bindings = new Bindings();
        for (Path path : paths) { bindings.add(Json.object(Json.parse(Files.readString(path)))); }
        if (bindings.definitions.isEmpty()) { throw new IllegalArgumentException("No Glue binding definitions were supplied"); }
        return bindings;
    }

    public void add(Map<String, Object> manifest) {
        if (!"glue-cameo-library-v1".equals(manifest.get("schema"))) {
            throw new IllegalArgumentException("Unsupported Glue library binding schema");
        }
        for (String key : List.of("library_id", "version", "core_contract_version")) {
            if (Json.string(manifest.get(key)).isBlank()) { throw new IllegalArgumentException("Missing " + key); }
        }
        for (Object value : Json.array(manifest.get("definitions"))) {
            Map<String, Object> raw = Json.object(value);
            if ("display-interface".equals(raw.get("role"))) { validateDisplayInterface(raw); }
            ExternalInputResources.validateContract(raw);
            Definition definition = new Definition(Json.string(raw.get("sysml_type")),
                    String.valueOf(raw.getOrDefault("native_type", "")), Json.string(raw.get("role")),
                    String.valueOf(raw.getOrDefault("execution_role", "object")),
                    String.valueOf(raw.getOrDefault("library", "")),
                    Json.object(raw.getOrDefault("inputs", Map.of())),
                    Json.object(raw.getOrDefault("references", Map.of())),
                    String.valueOf(raw.getOrDefault("children", "")), raw);
            if (definitions.putIfAbsent(definition.sysmlType(), definition) != null) {
                throw new IllegalArgumentException("Duplicate semantic binding: " + definition.sysmlType());
            }
        }
        manifests.add(manifest);
    }

    public Definition definition(String type) { return definitions.get(type); }
    public List<Map<String, Object>> manifests() { return List.copyOf(manifests); }

    /** A file-resource contract is supplied by its library, not by product-specific plugin code. */
    public Map<String, Object> externalInputs(List<String> types) {
        Map<String, Object> selected = null;
        for (String type : types) {
            Map<String, Object> found = externalInputs(type, new LinkedHashSet<>());
            if (found == null) { continue; }
            if (selected != null && !selected.equals(found)) {
                throw new IllegalArgumentException("Conflicting inherited external input contracts: " + types);
            }
            selected = found;
        }
        return selected;
    }

    private Map<String, Object> externalInputs(String type, Set<String> visiting) {
        Definition definition = definitions.get(type);
        if (definition == null) { return null; }
        if (!visiting.add(type)) { throw new IllegalArgumentException("Cyclic external input binding inheritance: " + type); }
        try {
            if (definition.raw().containsKey("external_inputs")) { return Json.object(definition.raw().get("external_inputs")); }
            Map<String, Object> selected = null;
            for (Object base : Json.array(definition.raw().getOrDefault("semantic_bases", List.of()))) {
                Map<String, Object> found = externalInputs(Json.string(base), visiting);
                if (found == null) { continue; }
                if (selected != null && !selected.equals(found)) {
                    throw new IllegalArgumentException("Conflicting external input binding bases: " + type);
                }
                selected = found;
            }
            return selected;
        } finally { visiting.remove(type); }
    }

    private static void validateDisplayInterface(Map<String, Object> raw) {
        Map<String, Object> endpoints = Json.object(raw.getOrDefault("non_native_features", Map.of()));
        boolean valid = raw.containsKey("native_type") && raw.get("native_type") == null
                && Boolean.FALSE.equals(raw.get("constructible")) && "".equals(raw.get("library"))
                && Json.object(raw.get("inputs")).isEmpty() && Json.object(raw.get("references")).isEmpty()
                && !raw.containsKey("children") && !raw.containsKey("source_contract")
                && "object".equals(raw.getOrDefault("execution_role", "object"))
                && List.of("Interfaces::BinaryInterface").equals(raw.get("semantic_bases"))
                && endpoints.keySet().equals(Set.of("sending", "receiving"));
        for (Object value : endpoints.values()) {
            Map<String, Object> endpoint = Json.object(value);
            valid &= endpoint.keySet().equals(Set.of("role", "reason"))
                    && "display-port".equals(endpoint.get("role"))
                    && endpoint.get("reason") instanceof String reason && !reason.isBlank();
        }
        if (!valid) {
            throw new IllegalArgumentException("Display interface " + raw.get("sysml_type")
                    + " must declare only its non-native diagram endpoints");
        }
    }

    /** Types arrive in documented semantic specialization order, most specific first. */
    public Effective effective(List<String> types) {
        Definition selected = null;
        Map<String, Object> inputs = new LinkedHashMap<>();
        Map<String, Object> references = new LinkedHashMap<>();
        Map<String, String> forbiddenInputs = new LinkedHashMap<>();
        Map<String, String> forbiddenReferences = new LinkedHashMap<>();
        String children = "";
        for (int index = types.size() - 1; index >= 0; index--) {
            Definition definition = definitions.get(types.get(index));
            if (definition == null) { continue; }
            if (definition.role().equals("display-interface")) {
                throw new IllegalArgumentException("Display interfaces are not executable Glue parts: "
                        + definition.sysmlType());
            }
            inputs.putAll(definition.inputs());
            for (String feature : definition.inputs().keySet()) { forbiddenInputs.remove(feature); }
            references.putAll(definition.references());
            for (String feature : definition.references().keySet()) { forbiddenReferences.remove(feature); }
            if (!definition.children().isEmpty()) { children = definition.children(); }
            for (String excluded : Json.object(definition.raw().getOrDefault("excluded_inputs", Map.of())).keySet()) {
                removeMembers(inputs, forbiddenInputs, "path", excluded,
                        Json.string(Json.object(definition.raw().get("excluded_inputs")).get(excluded)));
            }
            for (Object absent : Json.array(definition.raw().getOrDefault("absent_inputs", List.of()))) {
                removeMembers(inputs, forbiddenInputs, "path", Json.string(absent),
                        "The native subclass does not register input " + absent);
            }
            for (String excluded : Json.object(definition.raw().getOrDefault("excluded_references", Map.of())).keySet()) {
                removeMembers(references, forbiddenReferences, "name", excluded,
                        Json.string(Json.object(definition.raw().get("excluded_references")).get(excluded)));
            }
            if (definition.role().equals("model")) {
                selected = definition;
            } else if (definition.role().equals("transparent-assembly")) { selected = definition; }
        }
        if (selected == null) { throw new IllegalArgumentException("No constructible or structural Glue binding for " + types); }
        return new Effective(selected, inputs, references, children, Map.copyOf(forbiddenInputs),
                Map.copyOf(forbiddenReferences));
    }

    private static void removeMembers(Map<String, Object> members, Map<String, String> forbidden,
            String memberKey, String nativePath, String reason) {
        members.entrySet().removeIf(entry -> {
            if (!nativePath.equals(Json.object(entry.getValue()).get(memberKey))) { return false; }
            forbidden.put(entry.getKey(), reason);
            return true;
        });
    }

}
