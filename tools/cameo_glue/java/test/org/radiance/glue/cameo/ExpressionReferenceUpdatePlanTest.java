package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Exact stale-reference guards, without a substitute vendor expression model. */
public final class ExpressionReferenceUpdatePlanTest {
    private static int checks;

    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) { throw new AssertionError(message); }
    }

    private static void rejected(Runnable action, String message) {
        try { action.run(); }
        catch (IllegalArgumentException error) {
            check(error.getMessage().contains(message), "Expected " + message + ": " + error);
            return;
        }
        throw new AssertionError("Expected rejection: " + message);
    }

    private static Map<String, Object> row() {
        return new LinkedHashMap<>(Map.of("attribute_id", "attribute-id",
                "attribute_qualified_name", "Study::Source::filename", "expected_referent_id", "old-id",
                "expected_referent_qualified_name", "Library::Source::data", "desired_referent_id", "new-id",
                "desired_referent_qualified_name", "Study::Assets::Reference"));
    }

    private static Map<String, Object> plan(Map<String, Object> update) {
        return new LinkedHashMap<>(Map.of("schema", ExpressionReferenceUpdatePlan.SCHEMA, "updates", List.of(update)));
    }

    public static void main(String[] args) {
        ExpressionReferenceUpdatePlan parsed = ExpressionReferenceUpdatePlan.fromJson(
                Json.object(Json.parse(Json.write(plan(row())))));
        ExpressionReferenceUpdatePlan.Update update = parsed.updates().get(0);
        check(parsed.description().equals("Retarget existing attribute expression references"), "Default preview description");
        check(update.desiredReferentId().equals("new-id"), "Destination identity survives JSON transport");
        ExpressionReferenceUpdatePlan.inspect(update, "attribute-id", "Study::Source::filename", "old-id", "Library::Source::data", 1);
        check(true, "One exact source membership is accepted");
        rejected(() -> ExpressionReferenceUpdatePlan.inspect(update, "other", "Study::Source::filename", "old-id", "Library::Source::data", 1), "attribute identity");
        rejected(() -> ExpressionReferenceUpdatePlan.inspect(update, "attribute-id", "Other::filename", "old-id", "Library::Source::data", 1), "attribute identity");
        rejected(() -> ExpressionReferenceUpdatePlan.inspect(update, "attribute-id", "Study::Source::filename", "changed", "Library::Source::data", 1), "referenced feature");
        rejected(() -> ExpressionReferenceUpdatePlan.inspect(update, "attribute-id", "Study::Source::filename", "old-id", "Other::data", 1), "referenced feature");
        rejected(() -> ExpressionReferenceUpdatePlan.inspect(update, "attribute-id", "Study::Source::filename", "old-id", "Library::Source::data", 0), "exactly one");
        rejected(() -> ExpressionReferenceUpdatePlan.inspect(update, "attribute-id", "Study::Source::filename", "old-id", "Library::Source::data", 2), "exactly one");
        ExpressionReferenceUpdatePlan.Update anonymous = new ExpressionReferenceUpdatePlan.Update("id", "", "source", "", "target", "");
        ExpressionReferenceUpdatePlan.inspect(anonymous, "id", "", "source", "", 1);
        check(true, "Anonymous owned redefinitions retain explicit identity guards");
        rejected(() -> new ExpressionReferenceUpdatePlan("Empty", List.of()), "At least one");
        rejected(() -> new ExpressionReferenceUpdatePlan("Duplicate", List.of(update, update)), "only once");
        rejected(() -> new ExpressionReferenceUpdatePlan.Update("", "Name", "old", "Old", "new", "New"), "nonempty");
        rejected(() -> new ExpressionReferenceUpdatePlan.Update(" attr", "Name", "old", "Old", "new", "New"), "unpadded");
        rejected(() -> new ExpressionReferenceUpdatePlan.Update("id", null, "old", "Old", "new", "New"), "attribute_qualified_name");
        rejected(() -> new ExpressionReferenceUpdatePlan.Update("id", "Name", "old", "Old\nName", "new", "New"), "Control character");
        rejected(() -> new ExpressionReferenceUpdatePlan.Update("id", "Name", "id", "Old", "new", "New"), "distinct IDs");
        rejected(() -> new ExpressionReferenceUpdatePlan.Update("id", "Name", "old", "Old", "id", "New"), "distinct IDs");
        Map<String, Object> wrongSchema = plan(row()); wrongSchema.put("schema", "other");
        rejected(() -> ExpressionReferenceUpdatePlan.fromJson(wrongSchema), "Expected update schema");
        Map<String, Object> extraPlan = plan(row()); extraPlan.put("save", true);
        rejected(() -> ExpressionReferenceUpdatePlan.fromJson(extraPlan), "Unknown expression-reference field");
        Map<String, Object> extraRow = row(); extraRow.put("replace_expression", true);
        rejected(() -> ExpressionReferenceUpdatePlan.fromJson(plan(extraRow)), "Unknown expression-reference field");
        List<ExpressionReferenceUpdatePlan.Update> supplied = new ArrayList<>(List.of(update));
        ExpressionReferenceUpdatePlan immutable = new ExpressionReferenceUpdatePlan("Retain guards", supplied);
        supplied.clear();
        check(immutable.updates().size() == 1, "Caller cannot remove a captured guard");
        try { immutable.updates().clear(); throw new AssertionError("Updates must be immutable"); }
        catch (UnsupportedOperationException expected) { check(true, "Update list is immutable"); }
        rejected(() -> ExpressionReferenceUpdatePlan.requireIndexedMembership("member-id", "old-id", Map.of()),
                "absent from the saved-containment index");
        rejected(() -> ExpressionReferenceUpdatePlan.requireIndexedMembership("member-id", "old-id",
                Map.of("another-member", "old-id")), "absent from the saved-containment index");
        rejected(() -> ExpressionReferenceUpdatePlan.requireIndexedMembership("member-id", "old-id",
                Map.of("member-id", "other-target")), "indexed target differs");
        ExpressionReferenceUpdatePlan.requireIndexedMembership("member-id", "old-id",
                Map.of("member-id", "old-id", "unrelated-member", "unrelated-target"));
        check(true, "An exact persistent membership before-state passes without changing unrelated targets");
        System.out.println("ExpressionReferenceUpdatePlanTest: " + checks + " checks passed");
    }
}
