package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Tests the guarded update boundary; no simulated vendor model or SDK stubs. */
public final class DefinitionUpdatePlanTest {
    private static int checks;
    private static final String TYPE = "Study::'Optics Components'::FieldSource";
    private static final String A = "GlueCore::Object";
    private static final String B = "GlueCore::OrderObject";
    private static final String C = "Study::'API Contracts'::FieldSourceApi";

    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) { throw new AssertionError(message); }
    }

    private static void rejected(Runnable action, String expected) {
        try { action.run(); }
        catch (IllegalArgumentException error) {
            check(error.getMessage().contains(expected), "Expected rejection containing " + expected + ": " + error);
            return;
        }
        throw new AssertionError("Expected rejection: " + expected);
    }

    private static DefinitionUpdatePlan.Update row(List<String> old, List<String> desired) {
        return new DefinitionUpdatePlan.Update("source-id", TYPE, old, desired);
    }

    private static Map<String, Object> json() {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("element_id", "source-id");
        row.put("qualified_name", TYPE);
        row.put("expected_bases", List.of("Parts::Part"));
        row.put("desired_bases", List.of(C, B));
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", DefinitionUpdatePlan.SCHEMA);
        result.put("updates", new ArrayList<>(List.of(row)));
        return result;
    }

    private static void count(DefinitionUpdatePlan.Change result, int retained, int retargeted,
                              int created, int removed) {
        check(result.retained() == retained && result.retargeted() == retargeted
                && result.created() == created && result.removed() == removed,
                "Unexpected positional edit counts: " + result.report());
    }

    public static void main(String[] args) {
        DefinitionUpdatePlan parsed = DefinitionUpdatePlan.fromJson(Json.object(Json.parse(Json.write(json()))));
        check(parsed.updates().size() == 1 && parsed.updates().get(0).qualifiedName().equals(TYPE),
                "Persistent identity and escaped qualified name survive the JSON boundary");
        check(parsed.description().equals("Update existing Glue definition bases"), "Default command description");
        check(parsed.updates().get(0).desiredBases().equals(List.of(C, B)), "Declared base order is preserved");
        check(parsed.updates().get(0).expectedAbstract() == null
                && parsed.updates().get(0).desiredAbstract() == null, "Old plans do not request abstract-flag edits");
        try {
            parsed.updates().add(row(List.of(), List.of(A)));
            throw new AssertionError("Updates must be immutable");
        } catch (UnsupportedOperationException expected) {
            check(true, "Updates cannot be edited after parsing");
        }

        List<String> mutable = new ArrayList<>(List.of(A));
        DefinitionUpdatePlan.Update copied = row(mutable, List.of(B));
        mutable.clear();
        check(copied.expectedBases().equals(List.of(A)), "Caller cannot change an update precondition afterward");

        DefinitionUpdatePlan.Change implied = DefinitionUpdatePlan.inspect(parsed.updates().get(0),
                List.of("Parts::Part"), List.of());
        count(implied, 0, 0, 2, 0);
        check(implied.allCurrentBases().equals(List.of("Parts::Part")) && implied.declaredBases().isEmpty(),
                "Implied bases are captured as preconditions but excluded from edit counts");
        check(implied.changed(), "New declared parents require an edit");

        DefinitionUpdatePlan.Change unchanged = DefinitionUpdatePlan.inspect(row(List.of("Parts::Part", A), List.of(A)),
                List.of("Parts::Part", A), List.of(A));
        count(unchanged, 1, 0, 0, 0);
        check(!unchanged.changed(), "An unchanged declared hierarchy needs no command");
        count(DefinitionUpdatePlan.inspect(row(List.of(A), List.of(A, B)), List.of(A), List.of(A)), 1, 0, 1, 0);
        count(DefinitionUpdatePlan.inspect(row(List.of(A), List.of(B)), List.of(A), List.of(A)), 0, 1, 0, 0);
        DefinitionUpdatePlan.Change reversed = DefinitionUpdatePlan.inspect(row(List.of(A, B), List.of(B, A)),
                List.of(A, B), List.of(A, B));
        count(reversed, 0, 2, 0, 0);
        check(reversed.changed(), "A base-order change retargets two existing relationships");
        count(DefinitionUpdatePlan.inspect(row(List.of(A, B), List.of(A)), List.of(A, B), List.of(A, B)), 1, 0, 0, 1);
        count(DefinitionUpdatePlan.inspect(row(List.of(A, B), List.of(B, C, A)), List.of(A, B), List.of(A, B)), 0, 2, 1, 0);
        count(DefinitionUpdatePlan.inspect(row(List.of(A, B), List.of()), List.of(A, B), List.of(A, B)), 0, 0, 0, 2);

        DefinitionUpdatePlan.Update abstractOnly = new DefinitionUpdatePlan.Update("source-id", TYPE,
                List.of("Parts::Part", A), List.of(A), false, true);
        DefinitionUpdatePlan.Change abstractChange = DefinitionUpdatePlan.inspect(abstractOnly,
                List.of("Parts::Part", A), List.of(A), false);
        count(abstractChange, 1, 0, 0, 0);
        check(abstractChange.changed() && abstractChange.abstractChanged(), "An abstract-only row counts as a changed definition");
        check(Boolean.FALSE.equals(abstractChange.report().get("expected_abstract"))
                && Boolean.TRUE.equals(abstractChange.report().get("desired_abstract")), "Report retains the exact flag transition");
        DefinitionUpdatePlan.Update flagNoOp = new DefinitionUpdatePlan.Update("source-id", TYPE,
                List.of(A), List.of(A), false, false);
        check(!DefinitionUpdatePlan.inspect(flagNoOp, List.of(A), List.of(A), false).changed(),
                "Unchanged bases and unchanged flag require no command");
        DefinitionUpdatePlan.Update combined = new DefinitionUpdatePlan.Update("source-id", TYPE,
                List.of(A), List.of(B), true, false);
        DefinitionUpdatePlan.Change combinedChange = DefinitionUpdatePlan.inspect(combined, List.of(A), List.of(A), true);
        count(combinedChange, 0, 1, 0, 0);
        check(combinedChange.changed() && combinedChange.abstractChanged(), "One row can change bases and remove the abstract flag");
        rejected(() -> DefinitionUpdatePlan.inspect(abstractOnly, List.of("Parts::Part", A), List.of(A), true),
                "Abstract flag changed since preview");
        rejected(() -> DefinitionUpdatePlan.inspect(abstractOnly, List.of("Parts::Part", A), List.of(A)),
                "Abstract flag changed since preview");
        rejected(() -> new DefinitionUpdatePlan.Update("source-id", TYPE, List.of(A), List.of(A), false, null), "provided together");
        rejected(() -> new DefinitionUpdatePlan.Update("source-id", TYPE, List.of(A), List.of(A), null, true), "provided together");

        Map<String, Object> flagJson = json();
        Map<String, Object> flagRow = Json.object(Json.array(flagJson.get("updates")).get(0));
        flagRow.put("expected_abstract", false); flagRow.put("desired_abstract", true);
        flagJson.put("updates", List.of(flagRow));
        DefinitionUpdatePlan parsedFlag = DefinitionUpdatePlan.fromJson(Json.object(Json.parse(Json.write(flagJson))));
        check(Boolean.FALSE.equals(parsedFlag.updates().get(0).expectedAbstract())
                && Boolean.TRUE.equals(parsedFlag.updates().get(0).desiredAbstract()), "JSON boolean flags survive parsing");
        flagRow.put("desired_abstract", "true");
        rejected(() -> DefinitionUpdatePlan.fromJson(flagJson), "JSON boolean");
        flagRow.put("desired_abstract", null);
        rejected(() -> DefinitionUpdatePlan.fromJson(flagJson), "JSON boolean");
        flagRow.remove("desired_abstract");
        rejected(() -> DefinitionUpdatePlan.fromJson(flagJson), "provided together");

        rejected(() -> DefinitionUpdatePlan.inspect(row(List.of(A, B), List.of(C)), List.of(B, A), List.of(B, A)),
                "Bases changed since preview");
        rejected(() -> row(List.of(A, A), List.of(B)), "Duplicate");
        rejected(() -> row(List.of(A), List.of(B, B)), "Duplicate");
        rejected(() -> row(List.of(A), List.of(TYPE)), "own direct base");
        rejected(() -> row(List.of(A), List.of("Object")), "Fully qualified");
        rejected(() -> new DefinitionUpdatePlan.Update(" source-id", TYPE, List.of(), List.of()), "unpadded");
        rejected(() -> new DefinitionUpdatePlan.Update("source\nid", TYPE, List.of(), List.of()), "Control character");
        rejected(() -> new DefinitionUpdatePlan("No rows", List.of()), "At least one");
        rejected(() -> new DefinitionUpdatePlan("Duplicate target", List.of(row(List.of(A), List.of(B)),
                row(List.of(A), List.of(C)))), "more than once");

        Map<String, Object> unknown = json(); unknown.put("execute", true);
        rejected(() -> DefinitionUpdatePlan.fromJson(unknown), "Unknown update field");
        Map<String, Object> wrongSchema = json(); wrongSchema.put("schema", "unknown");
        rejected(() -> DefinitionUpdatePlan.fromJson(wrongSchema), "Expected update schema");
        Map<String, Object> unknownRow = json();
        Map<String, Object> extraRow = Json.object(Json.array(unknownRow.get("updates")).get(0));
        extraRow.put("native_type", "glue::Object");
        unknownRow.put("updates", List.of(extraRow));
        rejected(() -> DefinitionUpdatePlan.fromJson(unknownRow), "Unknown update field");
        System.out.println("DefinitionUpdatePlanTest: " + checks + " checks passed");
    }
}
