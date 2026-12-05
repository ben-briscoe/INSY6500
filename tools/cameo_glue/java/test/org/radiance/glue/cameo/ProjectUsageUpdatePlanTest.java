package org.radiance.glue.cameo;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.Map;

/** SDK-independent tests of exact one-attachment update preconditions. */
public final class ProjectUsageUpdatePlanTest {
    private static int checks;
    private static final String URI = "twcloud:/resource-id/branch-id";

    private static void check(boolean condition, String message) {
        checks++;
        if (!condition) { throw new AssertionError(message); }
    }

    private static void rejected(Runnable action, String expected) {
        try { action.run(); }
        catch (IllegalArgumentException error) {
            check(error.getMessage().contains(expected), "Expected " + expected + ": " + error);
            return;
        }
        throw new AssertionError("Expected rejection containing " + expected);
    }

    private static Map<String, Object> json() {
        Map<String, Object> value = new LinkedHashMap<>();
        value.put("schema", ProjectUsageUpdatePlan.SCHEMA);
        value.put("project_id", "study-id");
        value.put("attachment_project_id", "core-id");
        value.put("expected_uri", URI);
        value.put("expected_version", "4");
        value.put("expected_save_id", "save-id");
        value.put("desired_version", 5);
        return value;
    }

    private static ProjectUsageUpdatePlan.State state(String project, String attachment, String uri,
                                                      String version, String save,
                                                      boolean direct, boolean esi, boolean standard) {
        return new ProjectUsageUpdatePlan.State(project, attachment, uri, version, save, direct, esi, standard);
    }

    public static void main(String[] args) {
        ProjectUsageUpdatePlan plan = ProjectUsageUpdatePlan.fromJson(Json.object(Json.parse(Json.write(json()))));
        check(plan.description().equals("Update one attached Glue library"), "Default description");
        check(plan.projectId().equals("study-id") && plan.attachmentProjectId().equals("core-id")
                && plan.expectedUri().equals(URI) && plan.expectedVersion().equals("4")
                && plan.expectedSaveId().equals("save-id") && plan.desiredVersion() == 5,
                "Exact identity/version survives the JSON boundary");
        ProjectUsageUpdatePlan.State current = state("study-id", "core-id", URI, "4", "save-id", true, true, false);
        check(plan.inspect(current), "One matching nonstandard ESI attachment can advance");
        check(Json.write(current.report()).contains("\"save_id\":\"save-id\""), "Captured state is JSON serializable");
        Map<String, Object> change = plan.changes("GlueCore").get(0);
        check(change.get("qualified_name").equals("GlueCore")
                && change.get("expected_type").equals("revision 4")
                && change.get("desired_type").equals("revision 5")
                && Boolean.TRUE.equals(change.get("changed")), "Preview reports one human-readable version transition");
        check(plan.changes("").get(0).get("qualified_name").equals("core-id"), "Blank display name uses exact attachment ID");

        Map<String, Object> noOp = json(); noOp.put("desired_version", 4);
        ProjectUsageUpdatePlan unchanged = ProjectUsageUpdatePlan.fromJson(noOp);
        check(!unchanged.inspect(current) && Boolean.FALSE.equals(unchanged.changes("GlueCore").get(0).get("changed")),
                "An unchanged exact revision requires no update request");
        rejected(() -> plan.inspect(state("other", "core-id", URI, "4", "save-id", true, true, false)), "primary project ID");
        rejected(() -> plan.inspect(state("study-id", "other", URI, "4", "save-id", true, true, false)), "attachment project ID");
        rejected(() -> plan.inspect(state("study-id", "core-id", "twcloud:/resource-id/other", "4", "save-id", true, true, false)), "attachment URI");
        rejected(() -> plan.inspect(state("study-id", "core-id", URI, "5", "save-id", true, true, false)), "attachment version");
        rejected(() -> plan.inspect(state("study-id", "core-id", URI, "4", "new-save", true, true, false)), "attachment save ID");
        rejected(() -> plan.inspect(state("study-id", "core-id", URI, "4", "save-id", false, true, false)), "direct attachment");
        rejected(() -> plan.inspect(state("study-id", "core-id", URI, "4", "save-id", true, false, false)), "ESI repository");
        rejected(() -> plan.inspect(state("study-id", "core-id", URI, "4", "save-id", true, true, true)), "Standard system profiles");

        Map<String, Object> unknown = json(); unknown.put("update_all", true);
        rejected(() -> ProjectUsageUpdatePlan.fromJson(unknown), "Unknown update field");
        Map<String, Object> wrongSchema = json(); wrongSchema.put("schema", "different");
        rejected(() -> ProjectUsageUpdatePlan.fromJson(wrongSchema), "Expected update schema");
        for (Object invalid : new Object[]{"5", new BigDecimal("5.5"), new BigDecimal("9223372036854775808"), true}) {
            Map<String, Object> value = json(); value.put("desired_version", invalid);
            rejected(() -> ProjectUsageUpdatePlan.fromJson(value), "exact JSON integer");
        }
        Map<String, Object> downgrade = json(); downgrade.put("desired_version", 3);
        rejected(() -> ProjectUsageUpdatePlan.fromJson(downgrade), "must not precede");
        Map<String, Object> sameProject = json(); sameProject.put("attachment_project_id", "study-id");
        rejected(() -> ProjectUsageUpdatePlan.fromJson(sameProject), "must be distinct");
        Map<String, Object> relative = json(); relative.put("expected_uri", "relative/path");
        rejected(() -> ProjectUsageUpdatePlan.fromJson(relative), "absolute expected_uri");
        Map<String, Object> padded = json(); padded.put("expected_save_id", " save-id");
        rejected(() -> ProjectUsageUpdatePlan.fromJson(padded), "unpadded");
        Map<String, Object> control = json(); control.put("project_id", "study\nid");
        rejected(() -> ProjectUsageUpdatePlan.fromJson(control), "Control character");
        for (String invalid : new String[]{"0", "-1", "04", "4.0", "9223372036854775808"}) {
            Map<String, Object> value = json(); value.put("expected_version", invalid);
            rejected(() -> ProjectUsageUpdatePlan.fromJson(value), "expected_version");
        }
        System.out.println("ProjectUsageUpdatePlanTest: " + checks + " checks passed");
    }
}
