package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.nio.file.Files;
import java.nio.file.Path;

/** SDK-free contracts for semantic snapshot -> Core request; no fake Cameo types. */
public final class SemanticRequestTest {
    private static int checks;
    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) { throw new AssertionError(message); }
    }
    private static void rejects(Runnable action, String expected) {
        try { action.run(); throw new AssertionError("Expected rejection: " + expected); }
        catch (IllegalArgumentException error) { check(error.getMessage().contains(expected), error.getMessage()); }
    }
    private static Map<String, Object> definition(String name, String nativeType, String role,
            String executionRole, Map<String, Object> inputs, Map<String, Object> references) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("sysml_type", name); result.put("native_type", nativeType); result.put("role", role);
        result.put("execution_role", executionRole); result.put("library", nativeType.startsWith("Power::") ? "Power" : "");
        result.put("inputs", inputs); result.put("references", references);
        if (executionRole.equals("executor")) { result.put("children", "systems"); }
        if (executionRole.equals("system") || executionRole.equals("subsystem")) { result.put("children", "objects"); }
        return result;
    }
    private static Map<String, Object> displayInterface(String name) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("sysml_type", name); result.put("native_type", null); result.put("role", "display-interface");
        result.put("library", ""); result.put("constructible", false);
        result.put("inputs", Map.of()); result.put("references", Map.of());
        result.put("semantic_bases", List.of("Interfaces::BinaryInterface"));
        result.put("non_native_features", Map.of(
                "sending", Map.of("role", "display-port", "reason", "Diagram sender; native references supply wiring."),
                "receiving", Map.of("role", "display-port", "reason", "Diagram receiver; no native model is created.")));
        return result;
    }
    private static Bindings bindings() {
        List<Object> definitions = new ArrayList<>();
        definitions.add(definition("F::Object", "glue::Object", "model", "object",
                Map.of("initOrder", Map.of("path", "initOrder")), Map.of()));
        definitions.add(definition("F::Temporal", "glue::TemporalObject", "model", "object",
                Map.of("rate", Map.of("path", "rate", "units", "Hz"),
                        "tstop", Map.of("path", "tstop", "units", "s")), Map.of()));
        definitions.add(definition("F::Order", "glue::OrderObject", "model", "object",
                Map.of("order", Map.of("path", "order")), Map.of()));
        definitions.add(definition("F::System", "glue::System", "model", "system",
                Map.of(), Map.of("clock", Map.of("name", "clock", "many", false))));
        definitions.add(definition("F::Subsystem", "glue::Subsystem", "model", "subsystem", Map.of(), Map.of()));
        definitions.add(definition("F::Executor", "glue::Executor", "model", "executor",
                Map.of("seed", Map.of("path", "seed")), Map.of()));
        definitions.add(definition("P::Battery", "Power::Battery", "model", "object",
                Map.of("voltage", Map.of("path", "voltage", "units", "V")),
                Map.of("loads", Map.of("name", "loads", "many", true))));
        definitions.add(definition("P::Load", "Power::Load", "model", "object",
                Map.of("current", Map.of("path", "current", "units", "A"),
                        "calibration", Map.of("path", "filename", "resource_role", "calibration"),
                        "label", Map.of("path", "label")),
                Map.of("battery", Map.of("name", "battery", "many", false))));
        definitions.add(definition("F::Group", "", "transparent-assembly", "object", Map.of(), Map.of()));
        definitions.add(definition("F::IClock", "glue::IClock", "api", "object", Map.of(), Map.of()));
        definitions.add(displayInterface("F::DiagramLink"));
        Bindings result = new Bindings();
        result.add(Map.of("schema", "glue-cameo-library-v1", "library_id", "fixture", "version", "1",
                "core_contract_version", "2026.11.1", "definitions", definitions));
        return result;
    }
    private static SemanticSnapshot.Node node(String id, String name, List<String> types,
            Map<String, Object> values, Map<String, List<String>> references, List<SemanticSnapshot.Node> children) {
        return new SemanticSnapshot.Node(id, id.substring(id.lastIndexOf('/') + 1), name, types, values, references, children);
    }
    private static List<String> orderTypes(String type) { return List.of(type, "F::Order", "F::Temporal", "F::Object"); }
    private static SemanticSnapshot.Node experiment(List<SemanticSnapshot.Node> parts) {
        SemanticSnapshot.Node assembly = node("exec/sys/assembly", "Receiver", orderTypes("F::Subsystem"),
                Map.of("order", 1), Map.of(), parts);
        SemanticSnapshot.Node system = node("exec/sys", "Bench", List.of("F::System", "F::Temporal", "F::Object"),
                Map.of("rate", 10), Map.of(), List.of(assembly));
        return node("exec", "Experiment", List.of("F::Executor", "F::Object"), Map.of("seed", 314159), Map.of(), List.of(system));
    }
    private static SemanticSnapshot.Node battery(String id, String name, List<String> loads) {
        return node(id, name, orderTypes("P::Battery"), Map.of("voltage", 150, "order", 2), Map.of("loads", loads), List.of());
    }
    private static SemanticSnapshot.Node load(String id, String name, String supply) {
        return node(id, name, orderTypes("P::Load"), Map.of("current", 10, "order", 1), Map.of("battery", List.of(supply)), List.of());
    }
    private static Map<String, Object> firstAssembly(Map<String, Object> request) {
        Map<String, Object> system = Json.object(Json.array(request.get("systems")).get(0));
        return Json.object(Json.array(system.get("children")).get(0));
    }

    private static void writeCoreRequest(Path destination, Path bindingsDirectory) throws Exception {
        Bindings real = Bindings.load(List.of(bindingsDirectory.resolve("glue-core.json")));
        String systemId = "fixture/core/system", assemblyId = systemId + "/objects";
        SemanticSnapshot.Node object = node(assemblyId + "/timer", "timer",
                List.of("GlueCore::OrderObject", "GlueCore::TemporalObject", "GlueCore::Object"),
                Map.of("order", 1), Map.of(), List.of());
        SemanticSnapshot.Node assembly = node(assemblyId, "objects", List.of("GlueCore::Subsystem",
                "GlueCore::OrderObject", "GlueCore::TemporalObject", "GlueCore::Object",
                "GlueCore::ObjectContainer"), Map.of("order", 1), Map.of(), List.of(object));
        SemanticSnapshot.Node system = node(systemId, "system", List.of("GlueCore::System",
                "GlueCore::TemporalObject", "GlueCore::Object", "GlueCore::ObjectContainer"),
                Map.of("rate", 10, "tstart", 0, "tstop", 0.2), Map.of(), List.of(assembly));
        SemanticSnapshot.Node executor = node("fixture/core", "CoreStudy",
                List.of("GlueCore::Executor", "GlueCore::Object"),
                Map.of("seed", 314159), Map.of(), List.of(system));
        Map<String, Object> request = new RequestMapper(real).request(executor, List.of());
        check(Json.array(request.get("libraries")).isEmpty(), "Core-only export needs no extension libraries");
        check(Json.array(request.get("library_paths")).isEmpty(), "Core-only export needs no product paths");
        Map<String, Object> metadata = Json.object(request.get("metadata"));
        metadata.put("snapshot_source", "sdk-independent-core-snapshot-fixture");
        metadata.put("model", "CoreStudy::verification");
        metadata.put("live_cameo_verified", false);
        request.put("metadata", metadata);
        Files.writeString(destination, Json.write(request) + "\n");
        System.out.println("Wrote SDK-independent Core fixture request: " + destination);

        // A consumer contributes its own binding file; no plugin source or
        // built-in catalog entry is needed for the additional native library.
        Path extension = Files.createTempFile("glue-consumer-bindings-", ".json");
        try {
            Map<String, Object> unit = definition("Consumer::Unit", "Consumer::NativeUnit", "model", "object",
                    Map.of("setpoint", Map.of("path", "setpoint")), Map.of());
            unit.put("library", "ConsumerComponents");
            Files.writeString(extension, Json.write(Map.of("schema", "glue-cameo-library-v1",
                    "library_id", "consumer", "version", "1", "core_contract_version", "2026.11.1",
                    "definitions", List.of(unit))));
            Bindings expanded = Bindings.load(List.of(bindingsDirectory.resolve("glue-core.json"), extension));
            SemanticSnapshot.Node added = node(systemId + "/unit", "unit", List.of("Consumer::Unit",
                    "GlueCore::OrderObject", "GlueCore::TemporalObject", "GlueCore::Object"),
                    Map.of("setpoint", 12, "order", 2), Map.of(), List.of());
            SemanticSnapshot.Node expandedSystem = node(systemId, "system", system.types(), system.values(),
                    system.references(), List.of(assembly, added));
            SemanticSnapshot.Node expandedExecutor = node("fixture/core", "ConsumerStudy", executor.types(),
                    executor.values(), executor.references(), List.of(expandedSystem));
            Map<String, Object> extendedRequest = new RequestMapper(expanded).request(expandedExecutor,
                    List.of("/consumer/native-libraries"));
            check(extendedRequest.get("libraries").equals(List.of("ConsumerComponents")),
                    "An external binding adds its native library without changing the Core plugin");
            Map<String, Object> mappedSystem = Json.object(Json.array(extendedRequest.get("systems")).get(0));
            Map<String, Object> mappedUnit = Json.object(Json.array(mappedSystem.get("children")).get(1));
            check(mappedUnit.get("type").equals("Consumer::NativeUnit")
                    && Json.object(mappedUnit.get("inputs")).get("order").equals(2)
                    && Json.object(mappedUnit.get("inputs")).get("setpoint").equals(12),
                    "External components retain both Core inheritance and their project inputs");
        } finally { Files.deleteIfExists(extension); }
    }

    private static void writePowerRequest(Path destination, Path bindingsDirectory) throws Exception {
        Bindings real = Bindings.load(List.of(bindingsDirectory.resolve("glue-core.json"),
                bindingsDirectory.resolve("glue-models-power-example.json")));
        String systemId = "fixture/verification/systems", assemblyId = systemId + "/objects";
        String supply = assemblyId + "/supply", demand = assemblyId + "/demand";
        SemanticSnapshot.Node battery = node(supply, "supply", List.of("GluePowerVerification::Battery",
                "GlueCore::OrderObject", "GlueCore::TemporalObject", "GlueCore::Object",
                "GluePowerVerification::BatteryApi"),
                Map.of("order", 2, "capacity", 1500, "soc", 1, "voltage", 150, "minSoC", 0.05),
                Map.of("loads", List.of(demand)), List.of());
        SemanticSnapshot.Node load = node(demand, "demand", List.of("GluePowerVerification::ConstantCurrentLoad",
                "GluePowerVerification::Load", "GluePowerVerification::LoadApi", "GlueCore::OrderObject",
                "GlueCore::TemporalObject", "GlueCore::Object"),
                Map.of("order", 1, "current", 10), Map.of("battery", List.of(supply)), List.of());
        SemanticSnapshot.Node assembly = node(assemblyId, "objects", List.of("GlueCore::Subsystem",
                "GlueCore::OrderObject", "GlueCore::TemporalObject", "GlueCore::Object",
                "GlueCore::ObjectContainer"), Map.of(), Map.of(), List.of(battery, load));
        SemanticSnapshot.Node system = node(systemId, "systems", List.of("GlueCore::System",
                "GlueCore::TemporalObject", "GlueCore::Object", "GlueCore::ObjectContainer"),
                Map.of("rate", 10, "tstart", 0, "tstop", 1), Map.of(), List.of(assembly));
        SemanticSnapshot.Node executor = node("fixture/verification", "verification",
                List.of("GlueCore::Executor", "GlueCore::Object"),
                Map.of("seed", 314159), Map.of(), List.of(system));
        Map<String, Object> request = new RequestMapper(real).request(executor, List.of());
        Map<String, Object> metadata = Json.object(request.get("metadata"));
        metadata.put("snapshot_source", "sdk-independent-resolved-snapshot-fixture");
        metadata.put("model", "GluePowerVerification::verification");
        metadata.put("live_cameo_verified", false);
        request.put("metadata", metadata);
        Files.writeString(destination, Json.write(request) + "\n");
        System.out.println("Wrote SDK-independent Power fixture request: " + destination);
    }

    public static void main(String[] arguments) throws Exception {
        Bindings bindings = bindings();
        String supply = "exec/sys/assembly/supply", demand = "exec/sys/assembly/demand";
        SemanticSnapshot.Node example = experiment(List.of(battery(supply, "Supply", List.of(demand)), load(demand, "Demand", supply)));
        Map<String, Object> request = new RequestMapper(bindings).request(example, List.of("/native libraries"));
        check(request.get("schema").equals("glue-composition-v1"), "Request schema");
        check(request.get("version").equals(1), "Request version");
        check(request.get("libraries").equals(List.of("Power")), "Library requirements derive from bindings");
        check(request.get("library_paths").equals(List.of("/native libraries")), "Runtime paths remain separate");
        Map<String, Object> system = Json.object(Json.array(request.get("systems")).get(0));
        Map<String, Object> rate = Json.object(Json.object(system.get("inputs")).get("rate"));
        check(rate.equals(Map.of("value", 10, "units", "Hz")), "Inherited quantity mapping");
        check(!Json.object(system.get("inputs")).containsKey("tstop"), "Absent optional input retains native default");
        check(Json.object(system.get("references")).isEmpty(), "No invented clock target");
        List<Object> parts = Json.array(firstAssembly(request).get("children"));
        Map<String, Object> mappedSupply = Json.object(parts.get(0)), mappedDemand = Json.object(parts.get(1));
        check(mappedSupply.get("type").equals("Power::Battery"), "Most specific native model");
        check(Json.object(mappedSupply.get("references")).get("loads").equals(List.of(demand)), "Ordered collection targets");
        check(Json.object(mappedDemand.get("references")).get("battery").equals(supply), "Shared reference identity");
        check(Json.object(mappedSupply.get("inputs")).get("order").equals(2), "Effective override copied from snapshot");
        check(Json.parse(Json.write(request)) instanceof Map<?, ?>, "Request is plain JSON");

        SemanticSnapshot.Node resource = node(demand, "Demand", orderTypes("P::Load"),
                Map.of("calibration", "C:\\Data\\unit.json", "label", "C:\\literal\\name"),
                Map.of("battery", List.of(supply)), List.of());
        request = new RequestMapper(bindings, value -> "/mapped/unit.json").request(
                experiment(List.of(battery(supply, "Supply", List.of(demand)), resource)), List.of());
        mappedDemand = Json.object(Json.array(firstAssembly(request).get("children")).get(1));
        check(Json.object(mappedDemand.get("inputs")).get("filename").equals("/mapped/unit.json"), "Explicit resource path adapter");
        check(Json.object(mappedDemand.get("inputs")).get("label").equals("C:\\literal\\name"), "No filename heuristic");
        Map<String, Object> resourceRecord = Json.object(Json.array(Json.object(request.get("metadata")).get("resources")).get(0));
        check(resourceRecord.get("role").equals("calibration"), "Resource role retained");
        check(resourceRecord.get("source_id").equals(demand), "Resource unit identity retained");
        List<String> sourcePaths = List.of("C:\\Data\\first.json", "C:\\Data\\second.json");
        SemanticSnapshot.Node resources = node(demand, "Demand", orderTypes("P::Load"),
                Map.of("calibration", sourcePaths), Map.of("battery", List.of(supply)), List.of());
        Map<String, Object> collectionRequest = new RequestMapper(bindings(),
                path -> "/mapped/" + path.substring(path.lastIndexOf('\\') + 1)).request(
                experiment(List.of(battery(supply, "Supply", List.of(demand)), resources)), List.of());
        Map<String, Object> collectionDemand = Json.object(Json.array(firstAssembly(collectionRequest).get("children")).get(1));
        check(Json.object(collectionDemand.get("inputs")).get("filename")
                .equals(List.of("/mapped/first.json", "/mapped/second.json")), "Ordered resource collections map each path");
        Map<String, Object> collectionRecord = Json.object(Json.array(Json.object(collectionRequest.get("metadata")).get("resources")).get(0));
        check(collectionRecord.get("source_value").equals(sourcePaths), "Resource collection provenance retains original order");

        SemanticSnapshot.Node group = node("exec/sys/assembly/group", "Grouping", List.of("F::Group"), Map.of(), Map.of(),
                List.of(battery(supply, "Supply", List.of(demand)), load(demand, "Demand", supply)));
        request = new RequestMapper(bindings).request(experiment(List.of(group)), List.of());
        check(Json.array(firstAssembly(request).get("children")).size() == 2, "Transparent grouping does not add an executing subsystem");
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(load(demand, "Demand", "outside"))), List.of()), "outside selected");
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(load(demand, "A B", supply), battery(supply, "A-B", List.of(demand)))), List.of()), "Duplicate native child name");
        check(bindings.effective(orderTypes("P::Battery")).model().nativeType().equals("Power::Battery"),
                "The resolved Cameo specialization order selects the native facade without a C++ API graph");
        rejects(() -> bindings.effective(List.of("F::IClock")), "No constructible");
        check(bindings.definition("F::DiagramLink").role().equals("display-interface"),
                "Explicit diagram contract remains available for semantic inventory");
        rejects(() -> bindings.effective(List.of("F::DiagramLink")), "Display interfaces are not executable");
        rejects(() -> bindings.effective(List.of("F::DiagramLink", "F::Object")), "Display interfaces are not executable");
        rejects(() -> bindings.effective(List.of("User::UnknownInterface")), "No constructible");
        SemanticSnapshot.Node unknownRoot = node("unmapped-root", "Unknown bench", List.of("Parts::Part"),
                Map.of(), Map.of(), List.of());
        rejects(() -> new RequestMapper(bindings).request(unknownRoot, List.of()),
                "Unknown bench [occurrence=unmapped-root; element=unmapped-root]");
        SemanticSnapshot.Node unknownPart = node("exec/sys/assembly/unmapped", "Unknown hardware",
                List.of("Parts::Part"), Map.of(), Map.of(), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(unknownPart)), List.of()),
                "Unknown hardware [occurrence=exec/sys/assembly/unmapped; element=unmapped]");
        SemanticSnapshot.Node displayPart = node("exec/sys/assembly/display", "DiagramLink",
                List.of("F::DiagramLink"), Map.of(), Map.of(), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(displayPart)), List.of()),
                "Display interfaces are not executable");
        List<Map<String, Object>> invalidDisplayChanges = List.of(
                Map.of("native_type", "Power::Load"), Map.of("constructible", true), Map.of("library", "Optics"),
                Map.of("inputs", Map.of("current", Map.of("path", "current"))),
                Map.of("references", Map.of("field", Map.of("name", "field", "many", false))),
                Map.of("children", "*"), Map.of("execution_role", "executor"), Map.of("semantic_bases", List.of()));
        for (Map<String, Object> change : invalidDisplayChanges) {
            Map<String, Object> badDisplay = displayInterface("F::InvalidDiagramLink"); badDisplay.putAll(change);
            rejects(() -> new Bindings().add(Map.of("schema", "glue-cameo-library-v1", "library_id", "bad-display",
                    "version", "1", "core_contract_version", "2026.11.1", "definitions", List.of(badDisplay))),
                    "must declare only its non-native diagram endpoints");
        }
        Map<String, Object> derived = definition("P::Derived", "Power::Derived", "model", "object", Map.of(), Map.of());
        derived.put("absent_inputs", List.of("current"));
        bindings.add(Map.of("schema", "glue-cameo-library-v1", "library_id", "derived", "version", "1",
                "core_contract_version", "2026.11.1", "definitions", List.of(derived)));
        check(!bindings.effective(List.of("P::Derived", "P::Load", "F::Order", "F::Temporal", "F::Object"))
                .inputs().containsKey("current"), "Unregistered inherited native input is removed");
        check(bindings.effective(List.of("P::Derived", "P::Load", "F::Order", "F::Temporal", "F::Object"))
                .forbiddenInputs().containsKey("current"), "Removed inherited feature remains explicitly forbidden");
        List<String> derivedTypes = List.of("P::Derived", "P::Load", "F::Order", "F::Temporal", "F::Object");
        Bindings.Effective derivedBinding = bindings.effective(derivedTypes);
        check(derivedBinding.forbiddenAssignmentReason("current", demand, "P::Load", true) == null,
                "Inherited native default is not an explicit instance assignment");
        check(derivedBinding.forbiddenAssignmentReason("current", demand, "P::Derived", true) == null,
                "Definition-owned derived observation is not an explicit instance assignment");
        check(derivedBinding.forbiddenAssignmentReason("current", demand, demand, false) == null,
                "An instance redefinition without an owned value is not an assignment");
        check(derivedBinding.forbiddenAssignmentReason("current", demand, new String(demand), true) != null,
                "An explicit instance override rejects by persistent identity, including derived overrides");
        SemanticSnapshot.Node removed = node(demand, "Derived", derivedTypes,
                Map.of("current", 10), Map.of(), List.of());
        // A derived/read-only library observation is absent from the input-value
        // snapshot. An explicit instance assignment must never be discarded.
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(removed)), List.of()),
                "Input is unavailable");
        SemanticSnapshot.Node observedOnly = node(demand, "Derived", derivedTypes,
                Map.of(), Map.of(), List.of());
        new RequestMapper(bindings).request(experiment(List.of(observedOnly)), List.of());
        SemanticSnapshot.Node unknown = node(demand, "Typo", orderTypes("P::Load"),
                Map.of("curent", 10), Map.of(), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(unknown)), List.of()),
                "no native input binding");
        Map<String, Object> excluded = definition("P::Excluded", "Power::Excluded", "model", "object", Map.of(), Map.of());
        excluded.put("excluded_inputs", Map.of("filename", "The new owner supplies its calibration."));
        bindings.add(Map.of("schema", "glue-cameo-library-v1", "library_id", "excluded", "version", "1",
                "core_contract_version", "2026.11.1", "definitions", List.of(excluded)));
        check(bindings.effective(List.of("P::Excluded", "P::Load", "F::Order", "F::Temporal", "F::Object"))
                .forbiddenInputs().containsKey("calibration"),
                "Native-path exclusions retain the original SysML feature alias");
        Map<String, Object> rebound = definition("P::Rebound", "Power::Rebound", "model", "object", Map.of("current", Map.of("path", "newCurrent")), Map.of());
        bindings.add(Map.of("schema", "glue-cameo-library-v1", "library_id", "rebound", "version", "1",
                "core_contract_version", "2026.11.1", "definitions", List.of(rebound)));
        Bindings.Effective remapped = bindings.effective(List.of("P::Rebound", "P::Derived", "P::Load",
                "F::Order", "F::Temporal", "F::Object"));
        check(remapped.inputs().containsKey("current") && !remapped.forbiddenInputs().containsKey("current"),
                "A reviewed subclass may explicitly provide a replacement native binding");
        Map<String, Object> alias = definition("P::Alias", "Power::Alias", "model", "object", Map.of(), Map.of("resourceAlias", Map.of("name", "nativeResource", "many", false)));
        Map<String, Object> noResource = definition("P::NoResource", "Power::NoResource", "model", "object", Map.of(), Map.of());
        noResource.put("excluded_references", Map.of("nativeResource", "The shared physical owner supplies this resource."));
        bindings.add(Map.of("schema", "glue-cameo-library-v1", "library_id", "reference-removal", "version", "1",
                "core_contract_version", "2026.11.1", "definitions", List.of(alias, noResource)));
        List<String> noResourceTypes = List.of("P::NoResource", "P::Alias", "P::Load", "F::Order", "F::Temporal", "F::Object");
        Bindings.Effective noResourceBinding = bindings.effective(noResourceTypes);
        check(!noResourceBinding.references().containsKey("resourceAlias")
                && noResourceBinding.forbiddenReferences().containsKey("resourceAlias"),
                "Excluded reference native path retains its SysML alias for rejection");
        check(noResourceBinding.references().containsKey("battery"), "Other required reference remains mapped");
        check(noResourceBinding.forbiddenReferenceAssignmentReason("resourceAlias", demand, "P::Alias", true) == null,
                "Inherited reference defaults do not become explicit instance overrides");
        check(noResourceBinding.forbiddenReferenceAssignmentReason("resourceAlias", demand, new String(demand), true) != null,
                "Explicit reference value/subsetting rejects by persistent owner identity");
        SemanticSnapshot.Node forbiddenRef = node(demand, "No resource override", noResourceTypes, Map.of(),
                Map.of("resourceAlias", List.of(supply)), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(forbiddenRef)), List.of()),
                "Reference is unavailable");
        SemanticSnapshot.Node unknownRef = node(demand, "Unknown reference", orderTypes("P::Load"), Map.of(),
                Map.of("batery", List.of(supply)), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(unknownRef)), List.of()),
                "no native reference binding");
        Map<String, Object> unresolved = new LinkedHashMap<>(); unresolved.put("current", null);
        SemanticSnapshot.Node invalid = node(demand, "Unresolved", orderTypes("P::Load"), unresolved, Map.of(), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(invalid)), List.of()), "Unresolved/null");
        SemanticSnapshot.Node multiple = node(demand, "Multiple", orderTypes("P::Load"), Map.of(),
                Map.of("battery", List.of(supply, demand)), List.of());
        rejects(() -> new RequestMapper(bindings).request(experiment(List.of(multiple)), List.of()), "multiple targets");
        rejects(() -> Json.parse("{\"key\":1,\"key\":2}"), "Duplicate key");
        rejects(() -> Json.parse("[NaN]"), "Invalid JSON number");
        rejects(() -> Json.write(Double.NaN), "finite");
        String special = "quoted \" \\ / \n \t λ";
        check(Json.parse(Json.write(special)).equals(special), "JSON escaping preserves literal values");
        System.out.println("SemanticRequestTest: " + checks + " checks passed");
        if (arguments.length != 0) {
            if (arguments.length != 4
                    || !(arguments[0].equals("--write-power-request") || arguments[0].equals("--write-core-request"))
                    || !arguments[2].equals("--bindings-directory")) {
                throw new IllegalArgumentException("Use --write-core-request or --write-power-request FILE --bindings-directory DIRECTORY");
            }
            if (arguments[0].equals("--write-core-request")) {
                writeCoreRequest(Path.of(arguments[1]), Path.of(arguments[3]));
            } else { writePowerRequest(Path.of(arguments[1]), Path.of(arguments[3])); }
        }
    }
}
