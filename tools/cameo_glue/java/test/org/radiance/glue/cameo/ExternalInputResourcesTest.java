package org.radiance.glue.cameo;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Actual file-bound request construction without a Cameo mock or product classes. */
public final class ExternalInputResourcesTest {
    private static int checks;
    private static void check(boolean good, String message) {
        checks++; if (!good) { throw new AssertionError(message); }
    }
    private interface Checked { void run() throws Exception; }
    private static void rejects(Checked action, String text) throws Exception {
        try { action.run(); throw new AssertionError("Expected rejection: " + text); }
        catch (IllegalArgumentException failure) { check(failure.getMessage().contains(text), failure.getMessage()); }
    }
    private static Map<String, Object> contract() {
        return Map.of("format", "json", "uri_feature", "fileUri", "sha256_feature", "contentHash",
                "target_reference", "consumer", "inputs_feature", "nativeFields", "values_pointer", "/values",
                "nonempty_inputs", List.of("curve"));
    }
    private static Map<String, Object> definition(String name, String nativeType, String role,
            String execution, Map<String, Object> inputs) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("sysml_type", name); row.put("native_type", nativeType); row.put("role", role);
        row.put("execution_role", execution); row.put("inputs", inputs); row.put("references", Map.of()); row.put("library", "");
        if (execution.equals("executor")) { row.put("children", "systems"); }
        if (execution.equals("system")) { row.put("children", "objects"); }
        return row;
    }
    private static Bindings bindings() {
        List<Object> definitions = new ArrayList<>();
        definitions.add(definition("F::Executor", "glue::Executor", "model", "executor", Map.of()));
        definitions.add(definition("F::System", "glue::System", "model", "system", Map.of()));
        definitions.add(definition("P::Unit", "Consumer::Unit", "model", "object", Map.of(
                "table", Map.of("path", "curve"), "voltage", Map.of("path", "voltage", "units", "V"))));
        Map<String, Object> resource = definition("R::JsonInputs", null, "resource", "object", Map.of());
        resource.put("external_inputs", contract()); definitions.add(resource);
        Map<String, Object> subtype = definition("R::UnitCalibration", null, "resource", "object", Map.of());
        subtype.put("semantic_bases", List.of("R::JsonInputs")); definitions.add(subtype);
        Bindings result = new Bindings();
        result.add(Map.of("schema", "glue-cameo-library-v1", "library_id", "generic-test", "version", "1",
                "core_contract_version", "2026.11.1", "definitions", definitions));
        return result;
    }
    private static SemanticSnapshot.Node unit(String occurrence, String element, Map<String, Object> values) {
        return new SemanticSnapshot.Node(occurrence, element, "Unit", List.of("P::Unit"), values, Map.of(), List.of());
    }
    private static SemanticSnapshot.Node executor(List<SemanticSnapshot.Node> units) {
        SemanticSnapshot.Node system = new SemanticSnapshot.Node("exec/sys", "system-element", "Bench", List.of("F::System"), Map.of(), Map.of(), units);
        return new SemanticSnapshot.Node("exec", "executor-element", "Study", List.of("F::Executor"), Map.of(), Map.of(), List.of(system));
    }
    private static String hash(String content) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(content.getBytes(StandardCharsets.UTF_8)));
    }
    private static Map<String, Object> feature(String name, Object value) {
        Map<String, Object> feature = new LinkedHashMap<>(); feature.put("effective_name", name); feature.put("value", value); return feature;
    }
    private static Map<String, Object> resource(String id, String uri, String hash, Object names, List<String> targets) {
        return Map.of("element_id", id, "qualified_name", "Study::" + id, "owner_id", "executor-element",
                "types", List.of("R::UnitCalibration"), "owned_features", List.of(feature("fileUri", uri),
                        feature("contentHash", hash), feature("nativeFields", names),
                        Map.of("effective_name", "consumer", "reference_targets", targets)));
    }
    private static SemanticSnapshot.Snapshot snapshot(SemanticSnapshot.Node selected, List<Map<String, Object>> resources) {
        return new SemanticSnapshot.Snapshot(selected, Map.of("instance_configuration_inventory", Map.of("parts", resources)));
    }
    private static Map<String, Object> mappedInputs(Map<String, Object> request) {
        Map<String, Object> system = Json.object(Json.array(request.get("systems")).get(0));
        Map<String, Object> unit = Json.object(Json.array(system.get("children")).get(0));
        return Json.object(unit.get("inputs"));
    }
    private static Map<String, Object> resolve(Bindings bindings, SemanticSnapshot.Snapshot snapshot, Path directory) throws Exception {
        Map<String, Object> request = new RequestMapper(bindings).request(snapshot.selected(), List.of());
        ExternalInputResources.resolve(bindings, snapshot, request, directory, value -> value);
        return request;
    }
    public static void main(String[] args) throws Exception {
        Path directory = Files.createTempDirectory("glue-file-input-contract-");
        try {
            Bindings bindings = bindings();
            List<Double> matrix = new ArrayList<>(); for (int i = 0; i < 13824; i++) { matrix.add((i - 100) * 0.0000001); }
            String content = Json.write(Map.of("values", Map.of("curve", matrix, "voltage", 12.5)));
            Path file = directory.resolve("unit-calibration.json"); Files.writeString(file, content);
            SemanticSnapshot.Node selected = executor(List.of(unit("exec/sys/unit", "unit-element", Map.of())));
            Map<String, Object> link = resource("calibration", file.getFileName().toString(), hash(content), List.of("curve", "voltage"), List.of("unit-element"));
            SemanticSnapshot.Snapshot snapshot = snapshot(selected, List.of(link));
            String before = Json.write(snapshot.inventory());
            Map<String, Object> request = resolve(bindings, snapshot, directory);
            List<Object> values = Json.array(mappedInputs(request).get("curve"));
            check(values.size() == 13824, "The real calibration matrix is resolved outside the model");
            boolean ordered = true;
            for (int i = 0; i < matrix.size(); i++) {
                ordered &= new java.math.BigDecimal(values.get(i).toString()).compareTo(new java.math.BigDecimal(matrix.get(i).toString())) == 0;
            }
            check(ordered, "All coefficients and their ordering survive file resolution");
            check(mappedInputs(request).get("voltage").equals(Map.of("value", new java.math.BigDecimal("12.5"), "units", "V")), "Bound IO units are retained for file-supplied values");
            check(Json.array(Json.object(request.get("metadata")).get("external_inputs")).size() == 1, "Resource provenance records the hash and consumer without copying table values");
            check(before.equals(Json.write(snapshot.inventory())) && selected.children().get(0).children().get(0).values().isEmpty(), "File values never alter the semantic snapshot/model");
            check(bindings.externalInputs(List.of("R::UnitCalibration")).equals(contract()), "A consumer subtype inherits its external-input contract");

            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("bad-hash", "unit-calibration.json", "0".repeat(64), "curve", List.of("unit-element")))), directory), "checksum differs");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("missing", "missing.json", hash(content), "curve", List.of("unit-element")))), directory), "Missing or redirected");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("remote", "https://example.org/calibration.json", hash(content), "curve", List.of("unit-element")))), directory), "not remote");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("traversal", "../unit-calibration.json", hash(content), "curve", List.of("unit-element")))), directory), "traverse parents");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("unknown", "unit-calibration.json", hash(content), "typo", List.of("unit-element")))), directory), "Missing external input value");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("unmapped", "unit-calibration.json", hash(content), "curve", List.of("outside")))), directory), "must target");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("unset", "unit-calibration.json", hash(content), "curve", List.of()))), directory), "must target");
            Map<String, Object> detached = new LinkedHashMap<>(resource("scoped", "unit-calibration.json", hash(content), "curve", List.of("outside")));
            detached.put("owner_id", "membership-id");
            SemanticSnapshot.Snapshot explicitScope = new SemanticSnapshot.Snapshot(selected, Map.of(
                    "instance_configuration_inventory", Map.of("parts", List.of(detached)),
                    "selected_external_input_resource_ids", List.of("scoped")));
            rejects(() -> resolve(bindings, explicitScope, directory), "must target");
            SemanticSnapshot.Snapshot missingScope = new SemanticSnapshot.Snapshot(selected, Map.of(
                    "instance_configuration_inventory", Map.of("parts", List.of()),
                    "selected_external_input_resource_ids", List.of("lost-resource")));
            rejects(() -> resolve(bindings, missingScope, directory), "missing from the captured resource inventory");
            rejects(() -> resolve(bindings, snapshot(selected, List.of(link, resource("duplicate", "unit-calibration.json", hash(content), "curve", List.of("unit-element")))), directory), "Multiple external");
            SemanticSnapshot.Node conflict = executor(List.of(unit("exec/sys/unit", "unit-element", Map.of("table", List.of(999)))));
            rejects(() -> resolve(bindings, snapshot(conflict, List.of(link)), directory), "conflicts");
            SemanticSnapshot.Node repeated = executor(List.of(unit("exec/sys/a", "unit-element", Map.of()), unit("exec/sys/b", "unit-element", Map.of())));
            // Distinct display names are required by the native mapper before checking occurrence ambiguity.
            SemanticSnapshot.Node b = repeated.children().get(0).children().get(1);
            repeated = executor(List.of(repeated.children().get(0).children().get(0), new SemanticSnapshot.Node(b.id(), b.elementId(), "UnitB", b.types(), b.values(), b.references(), b.children())));
            SemanticSnapshot.Node repeatedFinal = repeated;
            rejects(() -> resolve(bindings, snapshot(repeatedFinal, List.of(link)), directory), "ambiguous");
            String empty = Json.write(Map.of("values", Map.of("curve", List.of()))); Files.writeString(directory.resolve("empty.json"), empty);
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("empty", "empty.json", hash(empty), "curve", List.of("unit-element")))), directory), "nonempty array");
            String unknown = Json.write(Map.of("values", Map.of("other", List.of(1)))); Files.writeString(directory.resolve("other.json"), unknown);
            rejects(() -> resolve(bindings, snapshot(selected, List.of(resource("other", "other.json", hash(unknown), "other", List.of("unit-element")))), directory), "no unique native input binding");
            Map<String, Object> external = new LinkedHashMap<>(link); external.put("owner_id", "other-layout");
            List<Object> externalFeatures = new ArrayList<>(Json.array(link.get("owned_features"))); externalFeatures.set(3, Map.of("effective_name", "consumer", "reference_targets", List.of("other-model"))); external.put("owned_features", externalFeatures);
            check(!Json.object(resolve(bindings, snapshot(selected, List.of(external)), directory).get("metadata")).containsKey("external_inputs"), "Another layout's unrelated resource is not read or applied");
            check(mappedInputs(resolve(bindings, snapshot(selected, List.of(resource("absolute", file.toUri().toString(), hash(content), "curve", List.of("unit-element")))), directory)).containsKey("curve"), "An explicit local file URI is supported");
            Map<String, Object> bad = definition("R::Bad", "Consumer::Unit", "model", "object", Map.of()); bad.put("external_inputs", contract());
            rejects(() -> ExternalInputResources.validateContract(bad), "non-native JSON resource");
            Map<String, Object> badContract = new LinkedHashMap<>(contract()); badContract.put("values_pointer", "/invalid~2escape");
            Map<String, Object> badPointer = definition("R::Bad", null, "resource", "object", Map.of()); badPointer.put("external_inputs", badContract);
            rejects(() -> ExternalInputResources.validateContract(badPointer), "RFC 6901");
            badContract = new LinkedHashMap<>(contract()); badContract.put("nonempty_inputs", "curve");
            Map<String, Object> badList = definition("R::Bad", null, "resource", "object", Map.of()); badList.put("external_inputs", badContract);
            rejects(() -> ExternalInputResources.validateContract(badList), "must be an array");
        } finally {
            try (var files = Files.walk(directory)) { for (Path file : files.sorted(java.util.Comparator.reverseOrder()).toList()) { Files.delete(file); } }
        }
        System.out.println(checks + " external input resource checks passed");
    }
}
