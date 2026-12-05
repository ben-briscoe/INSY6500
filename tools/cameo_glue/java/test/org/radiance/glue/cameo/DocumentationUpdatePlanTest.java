package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Checks the exact content/identity guard without a simulated vendor object model. */
public final class DocumentationUpdatePlanTest {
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
        return new LinkedHashMap<>(Map.of("element_id", "component-id", "qualified_name", "Library::Component",
                "documentation_id", "documentation-id", "expected_body", "Original.\n  Keep exact spacing.  ",
                "desired_body", "Updated strengths and limitations.\nFurther validation is required."));
    }

    private static Map<String, Object> plan(Map<String, Object> update) {
        return new LinkedHashMap<>(Map.of("schema", DocumentationUpdatePlan.SCHEMA, "updates", List.of(update)));
    }

    public static void main(String[] args) {
        Map<String, Object> input = plan(row());
        DocumentationUpdatePlan parsed = DocumentationUpdatePlan.fromJson(Json.object(Json.parse(Json.write(input))));
        DocumentationUpdatePlan.Update update = parsed.updates().get(0);
        check(parsed.description().equals("Update existing component documentation"), "Default preview description");
        check(update.expectedBody().equals(row().get("expected_body")), "Exact whitespace survives JSON transport");
        check(DocumentationUpdatePlan.inspect(update, update.expectedBody()), "A captured body enables the edit");
        rejected(() -> DocumentationUpdatePlan.inspect(update, update.expectedBody().trim()), "changed since capture");
        rejected(() -> DocumentationUpdatePlan.inspect(update, "Another agent's edit"), "changed since capture");
        DocumentationUpdatePlan.Update unchanged = new DocumentationUpdatePlan.Update("id", "Lib::Part", "doc", "Same", "Same");
        check(!DocumentationUpdatePlan.inspect(unchanged, "Same"), "Already identical documentation is a no-op");
        DocumentationUpdatePlan.Update empty = new DocumentationUpdatePlan.Update("id", "Lib", "doc", "", "Text");
        check(DocumentationUpdatePlan.inspect(empty, ""), "An existing empty document can receive text");
        new DocumentationUpdatePlan.Update("id", "Lib::Part", "doc", "Old", "\tUnicode degree: \u00b0\nNewline");
        check(true, "Documentation text retains Unicode and permitted line layout");

        rejected(() -> new DocumentationUpdatePlan("Empty", List.of()), "between 1 and 256");
        rejected(() -> new DocumentationUpdatePlan("Duplicate", List.of(update, update)), "occur once");
        DocumentationUpdatePlan.Update otherOwner = new DocumentationUpdatePlan.Update("other", "Lib::Other", "documentation-id", "Old", "New");
        rejected(() -> new DocumentationUpdatePlan("Shared", List.of(update, otherOwner)), "occur once");
        rejected(() -> new DocumentationUpdatePlan.Update("id", "Lib::Part", "id", "Old", "New"), "distinct IDs");
        rejected(() -> new DocumentationUpdatePlan.Update(" id", "Lib::Part", "doc", "Old", "New"), "unpadded");
        rejected(() -> new DocumentationUpdatePlan.Update("id", "Lib::Part", "doc", null, "New"), "expected_body");
        rejected(() -> new DocumentationUpdatePlan.Update("id", "Lib::Part", "doc", "Old", "Bad\0text"), "desired_body");
        rejected(() -> new DocumentationUpdatePlan.Update("id", "Lib::Part", "doc", "Old", "x".repeat(262145)), "desired_body");
        Map<String, Object> wrongSchema = plan(row()); wrongSchema.put("schema", "other");
        rejected(() -> DocumentationUpdatePlan.fromJson(wrongSchema), "Expected update schema");
        Map<String, Object> extraPlan = plan(row()); extraPlan.put("save", true);
        rejected(() -> DocumentationUpdatePlan.fromJson(extraPlan), "Unknown documentation-update field");
        Map<String, Object> extraRow = row(); extraRow.put("replace_element", true);
        rejected(() -> DocumentationUpdatePlan.fromJson(plan(extraRow)), "Unknown documentation-update field");

        List<DocumentationUpdatePlan.Update> supplied = new ArrayList<>(List.of(update));
        DocumentationUpdatePlan immutable = new DocumentationUpdatePlan("Retain capture", supplied);
        supplied.clear();
        check(immutable.updates().size() == 1, "Caller cannot remove the captured guard");
        try { immutable.updates().clear(); throw new AssertionError("Updates must be immutable"); }
        catch (UnsupportedOperationException expected) { check(true, "Update list is immutable"); }
        System.out.println("DocumentationUpdatePlanTest: " + checks + " checks passed");
    }
}
