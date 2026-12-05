package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Contract checks only; native symbol acceptance is a separate explicit proof. */
public final class ViewCreationPlanTest {
    private static int checks;
    private static void check(boolean value, String reason) { checks++; if (!value) { throw new AssertionError(reason); } }
    private static void rejected(Runnable action, String reason) {
        try { action.run(); } catch (IllegalArgumentException expected) { checks++; return; }
        throw new AssertionError(reason);
    }
    private static Map<String, Object> view() {
        return new LinkedHashMap<>(Map.of("owner_id", "owner", "owner_qualified_name", "Study", "name", "Proof",
                "type_source_view_id", "source-view", "nodes", List.of(Map.of("key", "a", "element_id", "model"),
                Map.of("key", "b", "element_id", "asset")), "edges", List.of(Map.of("source", "a", "target", "b", "name", "uses calibration"))));
    }
    private static Map<String, Object> plan(Map<String, Object> view) {
        return new LinkedHashMap<>(Map.of("schema", ViewCreationPlan.SCHEMA, "project_id", "project", "expected_project_version", "7",
                "expected_save_id", "save", "sdk_build", ViewCreationPlan.SDK_BUILD, "views", List.of(view)));
    }
    public static void main(String[] args) {
        ViewCreationPlan p = ViewCreationPlan.fromJson(Json.object(Json.parse(Json.write(plan(view())))));
        check(p.views().size() == 1 && p.views().get(0).nodes().size() == 2, "Two existing model elements in a new view");
        check(p.views().get(0).edges().get(0).elementId() == null, "New dependency owned only by the new view");
        check(p.views().get(0).nodes().get(1).x() == 320, "Simple grid defaults without placement instructions");
        p.inspectProject("project", "7", "save"); checks++;
        rejected(() -> p.inspectProject("project", "8", "save"), "Reject stale save");
        Map<String, Object> row = view(); row.put("nodes", List.of(Map.of("key", "a", "element_id", "model")));
        rejected(() -> ViewCreationPlan.fromJson(plan(row)), "Reject missing endpoint");
        Map<String, Object> duplicates = view(); duplicates.put("nodes", List.of(Map.of("key", "a", "element_id", "model"), Map.of("key", "a", "element_id", "other")));
        rejected(() -> ViewCreationPlan.fromJson(plan(duplicates)), "Reject duplicate symbol keys");
        Map<String, Object> wrong = plan(view()); wrong.put("sdk_build", "future");
        rejected(() -> ViewCreationPlan.fromJson(wrong), "Reject untested presentation build");
        Map<String, Object> unknown = view(); unknown.put("delete_existing_diagram", true);
        rejected(() -> ViewCreationPlan.fromJson(plan(unknown)), "Reject existing-diagram mutation field");
        Map<String, Object> extra = plan(view()); extra.put("overwrite", true);
        rejected(() -> ViewCreationPlan.fromJson(extra), "Reject overwrite flag");
        Map<String, Object> twice = plan(view()); twice.put("views", List.of(view(), view()));
        rejected(() -> ViewCreationPlan.fromJson(twice), "Reject duplicate new view names");
        Map<String, Object> positioned = view(); positioned.put("nodes", List.of(Map.of("key", "a", "element_id", "model", "x", 20.5), Map.of("key", "b", "element_id", "asset")));
        rejected(() -> ViewCreationPlan.fromJson(plan(positioned)), "Reject fractional coordinates");
        rejected(() -> new ViewCreationPlan.Node("a", "model", -1, 0, 220, 80), "Reject negative coordinate");
        rejected(() -> new ViewCreationPlan.Edge("a", "a", null, ""), "Reject self edge");
        try { p.views().clear(); throw new AssertionError("Mutable views"); } catch (UnsupportedOperationException expected) { checks++; }
        Map<String, Object> existingEdge = view(); existingEdge.put("edges", List.of(Map.of("source", "a", "target", "b", "element_id", "actual-relationship")));
        check(ViewCreationPlan.fromJson(plan(existingEdge)).views().get(0).edges().get(0).elementId().equals("actual-relationship"), "Reference an actual existing connection");
        System.out.println("ViewCreationPlanTest: " + checks + " checks passed");
    }
}
