package org.radiance.glue.cameo;

import java.io.IOException;
import java.math.BigDecimal;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.function.UnaryOperator;

/** Resolves explicit file links into a detached Core request; never writes the model. */
public final class ExternalInputResources {
    private ExternalInputResources() { }
    private static final Set<String> REQUIRED = Set.of("format", "uri_feature", "sha256_feature",
            "target_reference", "inputs_feature", "values_pointer");

    public static void validateContract(Map<String, Object> definition) {
        if (!definition.containsKey("external_inputs")) { return; }
        Map<String, Object> contract = Json.object(definition.get("external_inputs"));
        Set<String> allowed = new LinkedHashSet<>(REQUIRED); allowed.add("nonempty_inputs");
        if (!"resource".equals(definition.get("role")) || definition.get("native_type") != null
                || !"".equals(definition.get("library"))
                || !Json.object(definition.get("inputs")).isEmpty()
                || !Json.object(definition.get("references")).isEmpty()
                || definition.containsKey("children") || !contract.keySet().containsAll(REQUIRED)
                || !allowed.containsAll(contract.keySet()) || !"json".equals(contract.get("format"))) {
            throw problem("External input contracts require an explicit non-native JSON resource binding");
        }
        for (String field : List.of("uri_feature", "sha256_feature", "target_reference", "inputs_feature")) {
            text(contract.get(field), "external_inputs." + field);
        }
        pointerTokens(text(contract.get("values_pointer"), "external_inputs.values_pointer"));
        if (contract.containsKey("nonempty_inputs")) {
            if (!(contract.get("nonempty_inputs") instanceof List<?>)) { throw problem("external_inputs.nonempty_inputs must be an array"); }
            names(contract.get("nonempty_inputs"), "nonempty_inputs", true);
        }
    }

    /** Resource occurrences are small inventory records, not executable native children. */
    public static void resolve(Bindings bindings, SemanticSnapshot.Snapshot snapshot, Map<String, Object> request,
            Path outputDirectory, UnaryOperator<String> nativeResourcePath) throws IOException {
        Map<String, List<SemanticSnapshot.Node>> selected = new LinkedHashMap<>();
        selected(snapshot.selected(), selected);
        Map<String, Map<String, Object>> nativeNodes = new LinkedHashMap<>();
        request.put("executor", nativeNodes(Json.object(request.get("executor")), nativeNodes));
        List<Map<String, Object>> systems = new ArrayList<>();
        for (Object system : Json.array(request.get("systems"))) { systems.add(nativeNodes(Json.object(system), nativeNodes)); }
        request.put("systems", systems);
        Map<String, Object> inventory = Json.object(snapshot.inventory().getOrDefault("instance_configuration_inventory", Map.of("parts", List.of())));
        List<Map<String, Object>> rows = Json.array(inventory.getOrDefault("parts", List.of())).stream().map(Json::object).toList();
        Map<String, Map<String, Object>> byId = new LinkedHashMap<>();
        for (Map<String, Object> row : rows) { byId.put(text(row.get("element_id"), "resource element ID"), row); }
        Set<String> scopedResources = new LinkedHashSet<>(Json.array(snapshot.inventory()
                .getOrDefault("selected_external_input_resource_ids", List.of())).stream().map(Json::string).toList());
        Set<String> foundResources = new LinkedHashSet<>();
        Set<String> assigned = new LinkedHashSet<>();
        List<Object> provenance = new ArrayList<>();
        for (Map<String, Object> row : rows) {
            List<String> types = Json.array(row.getOrDefault("types", List.of())).stream().map(Json::string).toList();
            Map<String, Object> contract = bindings.externalInputs(types);
            if (contract == null) { continue; }
            String resourceId = Json.string(row.get("element_id"));
            foundResources.add(resourceId);
            Map<String, Map<String, Object>> features = features(row);
            String reference = Json.string(contract.get("target_reference"));
            Map<String, Object> referenceFeature = features.get(reference);
            List<String> targets = referenceFeature == null ? List.of()
                    : Json.array(referenceFeature.getOrDefault("reference_targets", List.of())).stream().map(Json::string).toList();
            boolean owned = scopedResources.contains(resourceId) || inside(row, byId, selected.keySet());
            List<String> applicable = targets.stream().filter(selected::containsKey).toList();
            if (owned && (targets.isEmpty() || applicable.size() != targets.size())) {
                throw problem("An external input resource inside the selected configuration must target its native components: " + row.get("qualified_name"));
            }
            if (applicable.isEmpty()) { continue; } // A different layout's file links are outside this export.
            if (new LinkedHashSet<>(applicable).size() != applicable.size()) { throw problem("Duplicate external input target"); }
            String uri = text(value(features, Json.string(contract.get("uri_feature"))), "resource URI");
            String hash = text(value(features, Json.string(contract.get("sha256_feature"))), "resource SHA-256");
            if (!hash.matches("[0-9a-fA-F]{64}")) { throw problem("An external input resource needs its exact SHA-256"); }
            List<String> inputNames = names(value(features, Json.string(contract.get("inputs_feature"))), "native input names", false);
            Path file = localFile(outputDirectory, uri);
            byte[] bytes = Files.readAllBytes(file);
            String actualHash = sha256(bytes);
            if (!actualHash.equalsIgnoreCase(hash)) { throw problem("External input file checksum differs: " + uri); }
            Object values = pointer(Json.parse(new String(bytes, StandardCharsets.UTF_8)), Json.string(contract.get("values_pointer")));
            Map<String, Object> object = Json.object(values);
            Set<String> nonempty = new LinkedHashSet<>(names(contract.getOrDefault("nonempty_inputs", List.of()), "nonempty inputs", true));
            for (String targetId : applicable) {
                List<SemanticSnapshot.Node> candidates = selected.get(targetId);
                if (candidates.size() != 1) { throw problem("External input target is ambiguous across repeated occurrences: " + targetId); }
                SemanticSnapshot.Node target = candidates.get(0);
                Map<String, Object> nativeNode = nativeNodes.get(target.id());
                if (nativeNode == null) { throw problem("External inputs must target an exported native model: " + target.name()); }
                Bindings.Effective binding = bindings.effective(target.types());
                Map<String, Object> inputs = Json.object(nativeNode.get("inputs"));
                for (String name : inputNames) {
                    if (!object.containsKey(name) || object.get(name) == null) { throw problem("Missing external input value: " + uri + " / " + name); }
                    Object data = object.get(name);
                    if (nonempty.contains(name) && (!(data instanceof List<?> list) || list.isEmpty())) {
                        throw problem("External input requires a nonempty array: " + name);
                    }
                    List<Map<String, Object>> mappings = binding.inputs().values().stream().map(Json::object)
                            .filter(item -> name.equals(item.get("path"))).toList();
                    if (mappings.size() != 1) { throw problem("External input has no unique native input binding: " + target.name() + "." + name); }
                    if (!assigned.add(target.id() + "\n" + name)) { throw problem("Multiple external resources assign the same native input: " + name); }
                    Map<String, Object> metadata = mappings.get(0);
                    Object mapped = data;
                    if (metadata.containsKey("resource_role")) {
                        mapped = data instanceof List<?> list ? list.stream().map(item -> nativeResourcePath.apply(Json.string(item))).toList()
                                : nativeResourcePath.apply(Json.string(data));
                    }
                    if (metadata.containsKey("units") && !(mapped instanceof Map<?, ?>)) {
                        mapped = Map.of("value", mapped, "units", Json.string(metadata.get("units")));
                    }
                    if (inputs.containsKey(name) && !same(inputs.get(name), mapped)) {
                        throw problem("An external input conflicts with an authored value: " + target.name() + "." + name);
                    }
                    inputs.put(name, mapped);
                }
                nativeNode.put("inputs", inputs);
                provenance.add(Map.of("source_element_id", row.get("element_id"), "target_element_id", targetId,
                        "target_occurrence_id", target.id(), "uri", uri, "sha256", actualHash,
                        "native_inputs", inputNames));
            }
        }
        if (!foundResources.containsAll(scopedResources)) {
            throw problem("A selected external input resource is missing from the captured resource inventory");
        }
        if (!provenance.isEmpty()) {
            Map<String, Object> metadata = Json.object(request.get("metadata"));
            metadata.put("external_inputs", provenance);
            request.put("metadata", metadata);
        }
    }

    private static void selected(SemanticSnapshot.Node node, Map<String, List<SemanticSnapshot.Node>> rows) {
        if (node == null) { return; }
        rows.computeIfAbsent(node.elementId(), ignored -> new ArrayList<>()).add(node);
        for (SemanticSnapshot.Node child : node.children()) { selected(child, rows); }
    }
    private static Map<String, Object> nativeNodes(Map<String, Object> node, Map<String, Map<String, Object>> rows) {
        rows.put(Json.string(node.get("id")), node);
        if (node.containsKey("children")) {
            List<Map<String, Object>> children = new ArrayList<>();
            for (Object child : Json.array(node.get("children"))) { children.add(nativeNodes(Json.object(child), rows)); }
            node.put("children", children);
        }
        return node;
    }
    private static Map<String, Map<String, Object>> features(Map<String, Object> row) {
        Map<String, Map<String, Object>> result = new LinkedHashMap<>();
        for (Object item : Json.array(row.getOrDefault("owned_features", List.of()))) {
            Map<String, Object> feature = Json.object(item);
            String name = String.valueOf(feature.getOrDefault("effective_name", ""));
            if (result.putIfAbsent(name, feature) != null) { throw problem("Ambiguous resource feature: " + name); }
        }
        return result;
    }
    private static Object value(Map<String, Map<String, Object>> features, String name) {
        Map<String, Object> feature = features.get(name);
        if (feature == null || !feature.containsKey("value")) { throw problem("External resource feature has no literal value: " + name); }
        return feature.get("value");
    }
    private static boolean inside(Map<String, Object> row, Map<String, Map<String, Object>> rows, Set<String> selected) {
        Set<String> seen = new LinkedHashSet<>();
        String owner = String.valueOf(row.getOrDefault("owner_id", ""));
        while (!owner.isEmpty() && seen.add(owner)) {
            if (selected.contains(owner)) { return true; }
            Map<String, Object> parent = rows.get(owner);
            if (parent == null) { break; }
            owner = String.valueOf(parent.getOrDefault("owner_id", ""));
        }
        return false;
    }
    private static Path localFile(Path directory, String uri) throws IOException {
        Path file;
        if (uri.regionMatches(true, 0, "file:", 0, 5)) {
            URI parsed = URI.create(uri);
            if (parsed.getAuthority() != null && !parsed.getAuthority().isEmpty()) { throw problem("Use a local file URI for external inputs"); }
            file = Path.of(parsed);
        } else {
            if (uri.matches("^[A-Za-z][A-Za-z0-9+.-]*:.*") && !uri.matches("^[A-Za-z]:[/\\\\].*")) {
                throw problem("External inputs support local files, not remote URI schemes");
            }
            file = Path.of(uri);
            if (!file.isAbsolute()) {
                for (Path part : file) { if (part.toString().equals("..")) { throw problem("Relative external input paths cannot traverse parents"); } }
                file = directory.toAbsolutePath().resolve(file);
            }
        }
        file = file.toAbsolutePath().normalize();
        if (Files.isSymbolicLink(file) || !Files.isRegularFile(file)) { throw problem("Missing or redirected external input file: " + file); }
        return file;
    }
    private static String sha256(byte[] bytes) {
        try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes)); }
        catch (NoSuchAlgorithmException impossible) { throw new IllegalStateException(impossible); }
    }
    private static List<String> names(Object value, String what, boolean emptyAllowed) {
        List<?> raw = value instanceof String singleton ? List.of(singleton) : Json.array(value);
        List<String> names = raw.stream().map(item -> text(item, what)).toList();
        if ((!emptyAllowed && names.isEmpty()) || new LinkedHashSet<>(names).size() != names.size()) { throw problem("Expected distinct " + what); }
        return names;
    }
    private static String text(Object value, String what) {
        if (!(value instanceof String text) || text.isBlank() || text.chars().anyMatch(Character::isISOControl)) { throw problem("A nonempty literal " + what + " is required"); }
        return text;
    }
    private static List<String> pointerTokens(String pointer) {
        if (pointer.isEmpty()) { return List.of(); }
        if (!pointer.startsWith("/") || pointer.matches(".*~(?![01]).*")) { throw problem("Use an explicit RFC 6901 JSON pointer"); }
        return List.of(pointer.substring(1).split("/", -1)).stream().map(token -> token.replace("~1", "/").replace("~0", "~")).toList();
    }
    private static Object pointer(Object document, String pointer) {
        Object value = document;
        for (String token : pointerTokens(pointer)) {
            if (value instanceof Map<?, ?> map && map.containsKey(token)) { value = map.get(token); }
            else if (value instanceof List<?> list && token.matches("0|[1-9][0-9]*")) {
                try { value = list.get(Integer.parseInt(token)); }
                catch (NumberFormatException | IndexOutOfBoundsException absent) { throw problem("Missing external JSON pointer: " + pointer); }
            } else { throw problem("Missing external JSON pointer: " + pointer); }
        }
        return value;
    }
    private static boolean same(Object first, Object second) {
        if (first instanceof Number a && second instanceof Number b) { return new BigDecimal(a.toString()).compareTo(new BigDecimal(b.toString())) == 0; }
        if (first instanceof List<?> a && second instanceof List<?> b) {
            if (a.size() != b.size()) { return false; }
            for (int i = 0; i < a.size(); i++) { if (!same(a.get(i), b.get(i))) { return false; } }
            return true;
        }
        if (first instanceof Map<?, ?> a && second instanceof Map<?, ?> b) {
            if (!a.keySet().equals(b.keySet())) { return false; }
            return a.keySet().stream().allMatch(key -> same(a.get(key), b.get(key)));
        }
        return Objects.equals(first, second);
    }
    private static IllegalArgumentException problem(String message) { return new IllegalArgumentException(message); }
}
