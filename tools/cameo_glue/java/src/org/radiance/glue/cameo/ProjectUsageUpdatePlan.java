package org.radiance.glue.cameo;

import java.math.BigDecimal;
import java.net.URI;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** An exact-state request to advance one existing attached ESI project. */
public final class ProjectUsageUpdatePlan {
    public static final String SCHEMA = "glue-cameo-project-usage-update-v1";

    /** Native metadata captured immediately before an operation; no inferred semantics. */
    public record State(String projectId, String attachmentProjectId, String uri,
                        String version, String saveId, boolean direct,
                        boolean esi, boolean standardSystemProfile) {
        public Map<String, Object> report() {
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("project_id", projectId);
            result.put("attachment_project_id", attachmentProjectId);
            result.put("uri", uri);
            result.put("version", version);
            result.put("save_id", saveId);
            result.put("direct", direct);
            result.put("esi", esi);
            result.put("standard_system_profile", standardSystemProfile);
            return result;
        }
    }

    private final String description;
    private final String projectId;
    private final String attachmentProjectId;
    private final String expectedUri;
    private final String expectedVersion;
    private final String expectedSaveId;
    private final long desiredVersion;

    public ProjectUsageUpdatePlan(String description, String projectId, String attachmentProjectId,
                                  String expectedUri, String expectedVersion,
                                  String expectedSaveId, long desiredVersion) {
        this.description = text(description, "description");
        this.projectId = text(projectId, "project_id");
        this.attachmentProjectId = text(attachmentProjectId, "attachment_project_id");
        if (this.projectId.equals(this.attachmentProjectId)) {
            throw new IllegalArgumentException("Primary and attachment project IDs must be distinct");
        }
        this.expectedUri = text(expectedUri, "expected_uri");
        if (!URI.create(this.expectedUri).isAbsolute()) {
            throw new IllegalArgumentException("An absolute expected_uri is required");
        }
        this.expectedVersion = text(expectedVersion, "expected_version");
        long previous = revision(this.expectedVersion, "expected_version");
        this.expectedSaveId = text(expectedSaveId, "expected_save_id");
        if (desiredVersion < previous) {
            throw new IllegalArgumentException("desired_version must not precede expected_version");
        }
        this.desiredVersion = desiredVersion;
    }

    public String description() { return description; }
    public String projectId() { return projectId; }
    public String attachmentProjectId() { return attachmentProjectId; }
    public String expectedUri() { return expectedUri; }
    public String expectedVersion() { return expectedVersion; }
    public String expectedSaveId() { return expectedSaveId; }
    public long desiredVersion() { return desiredVersion; }

    public static ProjectUsageUpdatePlan fromJson(Map<String, Object> input) {
        Set<String> allowed = Set.of("schema", "description", "project_id", "attachment_project_id",
                "expected_uri", "expected_version", "expected_save_id", "desired_version");
        for (String key : input.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown update field: " + key); }
        }
        if (!SCHEMA.equals(input.get("schema"))) {
            throw new IllegalArgumentException("Expected update schema " + SCHEMA);
        }
        Object value = input.get("desired_version");
        if (!(value instanceof Number)) {
            throw new IllegalArgumentException("desired_version must be an exact JSON integer");
        }
        long desired;
        try { desired = new BigDecimal(value.toString()).longValueExact(); }
        catch (NumberFormatException | ArithmeticException error) {
            throw new IllegalArgumentException("desired_version must be an exact JSON integer", error);
        }
        return new ProjectUsageUpdatePlan(input.containsKey("description")
                ? Json.string(input.get("description")) : "Update one attached Glue library",
                Json.string(input.get("project_id")), Json.string(input.get("attachment_project_id")),
                Json.string(input.get("expected_uri")), Json.string(input.get("expected_version")),
                Json.string(input.get("expected_save_id")), desired);
    }

    /** Validate exact native identity/version before requesting a single module update. */
    public boolean inspect(State state) {
        same("primary project ID", projectId, state.projectId());
        same("attachment project ID", attachmentProjectId, state.attachmentProjectId());
        same("attachment URI", expectedUri, state.uri());
        same("attachment version", expectedVersion, state.version());
        same("attachment save ID", expectedSaveId, state.saveId());
        if (!state.direct()) { throw new IllegalArgumentException("Only a direct attachment may be updated"); }
        if (!state.esi()) { throw new IllegalArgumentException("The selected attachment must use an ESI repository"); }
        if (state.standardSystemProfile()) {
            throw new IllegalArgumentException("Standard system profiles cannot be updated by this operation");
        }
        return desiredVersion != Long.parseLong(expectedVersion);
    }

    public List<Map<String, Object>> changes(String attachmentName) {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("qualified_name", attachmentName == null || attachmentName.isBlank()
                ? attachmentProjectId : attachmentName);
        row.put("expected_type", "revision " + expectedVersion);
        row.put("desired_type", "revision " + desiredVersion);
        row.put("changed", desiredVersion != Long.parseLong(expectedVersion));
        return List.of(row);
    }

    private static void same(String field, String expected, String actual) {
        if (!expected.equals(actual)) {
            throw new IllegalArgumentException("The " + field + " changed since preview; expected "
                    + expected + ", found " + actual);
        }
    }

    private static long revision(String value, String field) {
        if (!value.matches("[1-9][0-9]*")) {
            throw new IllegalArgumentException(field + " must be a positive decimal revision");
        }
        try { return Long.parseLong(value); }
        catch (NumberFormatException error) {
            throw new IllegalArgumentException(field + " exceeds supported revision range", error);
        }
    }

    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        for (int index = 0; index < value.length(); index++) {
            if (Character.isISOControl(value.charAt(index))) {
                throw new IllegalArgumentException("Control character in " + field);
            }
        }
        return value;
    }
}
