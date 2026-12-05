package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Tests stale identity/type rejection without substituting a vendor model implementation. */
public final class FeatureTypingUpdatePlanTest {
    private static int checks;
    private static final String OWNER = "Study::'Optics Components'::FresnelPropagation";
    private static final String FEATURE = OWNER + "::inputField";
    private static final String OLD = "Study::'Optics Components'::FieldSource";
    private static final String NEW = "Study::'API Contracts'::FieldSourceApi";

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

    private static FeatureTypingUpdatePlan.Update row(String desired) {
        return new FeatureTypingUpdatePlan.Update("feature-id", FEATURE, "owner-id", OWNER,
                "typing-id", OLD, desired);
    }

    private static FeatureTypingUpdatePlan.State state() {
        return new FeatureTypingUpdatePlan.State("feature-id", FEATURE, "owner-id", OWNER, "typing-id", OLD);
    }

    private static Map<String, Object> json() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", FeatureTypingUpdatePlan.SCHEMA);
        Map<String, Object> values = new LinkedHashMap<>(row(NEW).report());
        values.remove("changed");
        result.put("updates", List.of(values));
        return result;
    }

    public static void main(String[] args) {
        FeatureTypingUpdatePlan parsed = FeatureTypingUpdatePlan.fromJson(Json.object(Json.parse(Json.write(json()))));
        FeatureTypingUpdatePlan.Update update = parsed.updates().get(0);
        check(update.equals(row(NEW)), "Quoted names and all persistent identities survive JSON parsing");
        check(parsed.description().equals("Update existing Glue reference types"), "Default command description");
        check(FeatureTypingUpdatePlan.inspect(update, state()), "A different declared type requires one retarget");
        check(!FeatureTypingUpdatePlan.inspect(row(OLD), state()), "An unchanged declared type requires no command");
        check(Boolean.TRUE.equals(update.report().get("changed")), "Report describes the proposed retarget");
        check(update.report().get("typing_element_id").equals("typing-id"), "Report retains the exact typing identity");
        try {
            parsed.updates().clear();
            throw new AssertionError("Updates must be immutable");
        } catch (UnsupportedOperationException expected) {
            check(true, "Updates cannot be edited after parsing");
        }
        List<FeatureTypingUpdatePlan.Update> supplied = new ArrayList<>(List.of(update));
        FeatureTypingUpdatePlan copied = new FeatureTypingUpdatePlan("Reference patch", supplied);
        supplied.clear();
        check(copied.updates().size() == 1, "Caller cannot remove an update after preflight");

        rejected(() -> FeatureTypingUpdatePlan.inspect(update,
                new FeatureTypingUpdatePlan.State("replacement-id", FEATURE, "owner-id", OWNER, "typing-id", OLD)), "feature ID");
        rejected(() -> FeatureTypingUpdatePlan.inspect(update,
                new FeatureTypingUpdatePlan.State("feature-id", FEATURE + "Renamed", "owner-id", OWNER, "typing-id", OLD)), "feature name");
        rejected(() -> FeatureTypingUpdatePlan.inspect(update,
                new FeatureTypingUpdatePlan.State("feature-id", FEATURE, "other-owner-id", OWNER, "typing-id", OLD)), "owner ID");
        rejected(() -> FeatureTypingUpdatePlan.inspect(update,
                new FeatureTypingUpdatePlan.State("feature-id", FEATURE, "owner-id", OWNER + "Renamed", "typing-id", OLD)), "owner name");
        rejected(() -> FeatureTypingUpdatePlan.inspect(update,
                new FeatureTypingUpdatePlan.State("feature-id", FEATURE, "owner-id", OWNER, "new-typing-id", OLD)), "typing ID");
        rejected(() -> FeatureTypingUpdatePlan.inspect(update,
                new FeatureTypingUpdatePlan.State("feature-id", FEATURE, "owner-id", OWNER, "typing-id", NEW)), "declared type");

        rejected(() -> new FeatureTypingUpdatePlan("No rows", List.of()), "At least one");
        rejected(() -> new FeatureTypingUpdatePlan("Duplicate feature", List.of(update, update)), "more than once");
        FeatureTypingUpdatePlan.Update reusedLink = new FeatureTypingUpdatePlan.Update("other-feature-id",
                OWNER + "::referenceField", "owner-id", OWNER, "typing-id", OLD, NEW);
        rejected(() -> new FeatureTypingUpdatePlan("Reused typing", List.of(update, reusedLink)), "more than once");
        FeatureTypingUpdatePlan.Update second = new FeatureTypingUpdatePlan.Update("second-feature-id",
                OWNER + "::referenceField", "owner-id", OWNER, "second-typing-id", OLD, NEW);
        check(new FeatureTypingUpdatePlan("Two references on one definition", List.of(update, second)).updates().size() == 2,
                "One owner may have several independently identified references");

        rejected(() -> new FeatureTypingUpdatePlan.Update("feature-id", FEATURE, "feature-id", OWNER,
                "typing-id", OLD, NEW), "must be distinct");
        rejected(() -> new FeatureTypingUpdatePlan.Update(" feature-id", FEATURE, "owner-id", OWNER,
                "typing-id", OLD, NEW), "unpadded");
        rejected(() -> new FeatureTypingUpdatePlan.Update("feature\nid", FEATURE, "owner-id", OWNER,
                "typing-id", OLD, NEW), "Control character");
        rejected(() -> row("FieldSource"), "Fully qualified");

        Map<String, Object> wrongSchema = json(); wrongSchema.put("schema", "unknown");
        rejected(() -> FeatureTypingUpdatePlan.fromJson(wrongSchema), "Expected update schema");
        Map<String, Object> unknown = json(); unknown.put("create_missing", true);
        rejected(() -> FeatureTypingUpdatePlan.fromJson(unknown), "Unknown update field");
        Map<String, Object> extra = json();
        Map<String, Object> extraRow = Json.object(Json.array(extra.get("updates")).get(0));
        extraRow.put("allow_implied", true); extra.put("updates", List.of(extraRow));
        rejected(() -> FeatureTypingUpdatePlan.fromJson(extra), "Unknown update field");
        Map<String, Object> incomplete = json();
        Map<String, Object> incompleteRow = Json.object(Json.array(incomplete.get("updates")).get(0));
        incompleteRow.remove("typing_element_id"); incomplete.put("updates", List.of(incompleteRow));
        rejected(() -> FeatureTypingUpdatePlan.fromJson(incomplete), "JSON string");
        System.out.println("FeatureTypingUpdatePlanTest: " + checks + " checks passed");
    }
}
