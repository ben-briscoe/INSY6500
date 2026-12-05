package org.radiance.glue.cameo;

import java.util.LinkedHashMap;
import java.util.Map;

/** Exercises the exact project/namespace/member-identity boundary without a vendor-model substitute. */
public final class NamespaceRenamePlanTest {
    private static int checks;
    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) { throw new AssertionError(message); }
    }
    private static void rejected(Runnable action, String message) {
        try { action.run(); }
        catch (IllegalArgumentException error) {
            check(error.getMessage().contains(message), "Expected rejection containing " + message + ": " + error);
            return;
        }
        throw new AssertionError("Expected rejection: " + message);
    }
    private static Map<String, String> definitions() {
        Map<String, String> result = new LinkedHashMap<>();
        for (String name : new String[]{"Object", "IClock", "ObjectContainer", "TemporalObject", "OrderObject", "Clock", "System", "Subsystem", "Executor"}) {
            result.put("GlueFoundation::" + name, "persistent-" + name);
        }
        return result;
    }
    private static Map<String, Object> json() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", NamespaceRenamePlan.SCHEMA);
        result.put("project_id", "core-project-id");
        result.put("expected_namespace", "GlueFoundation");
        result.put("desired_name", "GlueCore");
        result.put("expected_direct_definition_ids", definitions());
        return result;
    }
    public static void main(String[] args) {
        NamespaceRenamePlan plan = NamespaceRenamePlan.fromJson(Json.object(Json.parse(Json.write(json()))));
        check(plan.desiredNamespace().equals("GlueCore"), "A top-level library receives the desired package name");
        check(plan.expectedDirectDefinitionIds().size() == 9, "All nine direct definitions are guarded");
        check(plan.renamedDefinition("GlueFoundation::Executor").equals("GlueCore::Executor"), "Direct definition names retain their suffix");
        check(plan.namespaceElementId() == null, "An uncaptured package ID is optional");
        check(plan.description().equals("Rename Glue library namespace"), "Default description");
        plan.inspect("core-project-id", "GlueFoundation", "discovered-package-id", definitions());
        check(true, "Matching project, namespace and all nine identities pass preflight");
        Map<String, String> changed = definitions(); changed.put("GlueFoundation::Object", "replacement-object-id");
        rejected(() -> plan.inspect("core-project-id", "GlueFoundation", "discovered-package-id", changed), "complete direct definition");
        Map<String, String> missing = definitions(); missing.remove("GlueFoundation::Executor");
        rejected(() -> plan.inspect("core-project-id", "GlueFoundation", "discovered-package-id", missing), "complete direct definition");
        Map<String, String> extra = definitions(); extra.put("GlueFoundation::Extra", "extra-id");
        rejected(() -> plan.inspect("core-project-id", "GlueFoundation", "discovered-package-id", extra), "complete direct definition");
        rejected(() -> plan.inspect("ao-project-id", "GlueFoundation", "discovered-package-id", definitions()), "project ID");
        rejected(() -> plan.inspect("core-project-id", "GlueCore", "discovered-package-id", definitions()), "namespace name");

        NamespaceRenamePlan pinned = new NamespaceRenamePlan("Pinned package", "core-project-id", "GlueFoundation",
                "GlueCore", "package-id", definitions());
        pinned.inspect("core-project-id", "GlueFoundation", "package-id", definitions());
        check(true, "A captured package identity passes an exact match");
        rejected(() -> pinned.inspect("core-project-id", "GlueFoundation", "other-package-id", definitions()), "namespace element ID");
        NamespaceRenamePlan pinnedEmpty = new NamespaceRenamePlan("Nested package library", "project", "GlueModels",
                "models", "models-package-id", Map.of());
        pinnedEmpty.inspect("project", "GlueModels", "models-package-id", Map.of());
        check(pinnedEmpty.expectedDirectDefinitionIds().isEmpty() && pinnedEmpty.desiredNamespace().equals("models"),
                "A package containing only nested packages can be renamed with its exact identity pinned");
        rejected(() -> pinnedEmpty.inspect("project", "GlueModels", "different-package-id", Map.of()), "namespace element ID");
        rejected(() -> pinnedEmpty.inspect("project", "GlueModels", "models-package-id", Map.of("GlueModels::Unexpected", "new-id")),
                "complete direct definition");
        Map<String, Object> emptyJson = json();
        emptyJson.put("namespace_element_id", "models-package-id");
        emptyJson.put("expected_direct_definition_ids", Map.of());
        check(NamespaceRenamePlan.fromJson(emptyJson).expectedDirectDefinitionIds().isEmpty(),
                "An empty inventory requires an explicitly supplied namespace identity in JSON too");
        emptyJson.remove("namespace_element_id");
        rejected(() -> NamespaceRenamePlan.fromJson(emptyJson), "direct definitions are required");
        rejected(() -> plan.renamedDefinition("Other::Object"), "outside the guarded rename");
        Map<String, String> supplied = definitions();
        NamespaceRenamePlan copied = new NamespaceRenamePlan("Copied", "core-project-id", "GlueFoundation", "GlueCore", null, supplied);
        supplied.clear();
        check(copied.expectedDirectDefinitionIds().size() == 9, "Callers cannot change the identity guard after construction");
        try {
            copied.expectedDirectDefinitionIds().clear();
            throw new AssertionError("Identity map must be immutable");
        } catch (UnsupportedOperationException expected) { check(true, "The identity map is immutable"); }

        NamespaceRenamePlan nested = new NamespaceRenamePlan("Nested", "project", "Libraries::GlueFoundation", "GlueCore", null,
                Map.of("Libraries::GlueFoundation::Object", "object-id"));
        check(nested.desiredNamespace().equals("Libraries::GlueCore")
                && nested.renamedDefinition("Libraries::GlueFoundation::Object").equals("Libraries::GlueCore::Object"),
                "Renaming a package retains its parent namespace");
        rejected(() -> new NamespaceRenamePlan("Invalid", "project", "GlueFoundation", "Root::GlueCore", null, definitions()), "simple SysML identifier");
        rejected(() -> new NamespaceRenamePlan("Empty", "project", "GlueFoundation", "GlueCore", null, Map.of()), "direct definitions are required");
        rejected(() -> new NamespaceRenamePlan("Nested member", "project", "GlueFoundation", "GlueCore", null,
                Map.of("GlueFoundation::Nested::Object", "object-id")), "direct named member");
        rejected(() -> new NamespaceRenamePlan("Other owner", "project", "GlueFoundation", "GlueCore", null,
                Map.of("Other::Object", "object-id")), "direct named member");
        rejected(() -> new NamespaceRenamePlan("Duplicate ID", "project", "GlueFoundation", "GlueCore", null,
                Map.of("GlueFoundation::Object", "same-id", "GlueFoundation::Clock", "same-id")), "IDs must be distinct");
        rejected(() -> new NamespaceRenamePlan("Owner ID", "project", "GlueFoundation", "GlueCore", "same-id",
                Map.of("GlueFoundation::Object", "same-id")), "IDs must be distinct");
        Map<String, Object> wrong = json(); wrong.put("schema", "unknown");
        rejected(() -> NamespaceRenamePlan.fromJson(wrong), "Expected update schema");
        Map<String, Object> unknown = json(); unknown.put("save_project", true);
        rejected(() -> NamespaceRenamePlan.fromJson(unknown), "Unknown namespace-rename field");
        System.out.println("NamespaceRenamePlanTest: " + checks + " checks passed");
    }
}
