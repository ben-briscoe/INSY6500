package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Exact identities for rebinding a study to separately attached component libraries. */
public final class LibraryReferenceUpdatePlan {
    public static final String SCHEMA = "glue-cameo-library-reference-update-v1";

    public record Mapping(String oldElementId, String newElementId, String qualifiedName, String kind) {
        public Mapping {
            oldElementId = text(oldElementId, "old_element_id", false);
            newElementId = text(newElementId, "new_element_id", false);
            qualifiedName = text(qualifiedName, "qualified_name", true);
            kind = text(kind, "kind", false);
            if (oldElementId.equals(newElementId)) {
                throw new IllegalArgumentException("Source and replacement element IDs must be distinct");
            }
        }
    }

    private final String description;
    private final String projectId;
    private final String expectedVersion;
    private final String expectedSaveId;
    private final List<String> sourcePackageIds;
    private final List<Mapping> mappings;
    private final boolean retireSourcePackages;

    public LibraryReferenceUpdatePlan(String description, String projectId, String expectedVersion,
            String expectedSaveId, List<String> sourcePackageIds, List<Mapping> mappings,
            boolean retireSourcePackages) {
        this.description = text(description, "description", false);
        this.projectId = text(projectId, "project_id", false);
        this.expectedVersion = text(expectedVersion, "expected_project_version", false);
        this.expectedSaveId = text(expectedSaveId, "expected_save_id", false);
        this.sourcePackageIds = List.copyOf(sourcePackageIds);
        this.mappings = List.copyOf(mappings);
        this.retireSourcePackages = retireSourcePackages;
        if (this.sourcePackageIds.isEmpty() || this.mappings.isEmpty()) {
            throw new IllegalArgumentException("Nonempty source_package_ids and mappings are required");
        }
        Set<String> packages = new LinkedHashSet<>();
        for (String id : this.sourcePackageIds) {
            if (!packages.add(text(id, "source_package_ids", false))) {
                throw new IllegalArgumentException("Duplicate source package ID: " + id);
            }
        }
        Set<String> sources = new LinkedHashSet<>();
        Set<String> replacements = new LinkedHashSet<>();
        for (Mapping row : this.mappings) {
            if (!sources.add(row.oldElementId()) || !replacements.add(row.newElementId())) {
                throw new IllegalArgumentException("Each source and replacement ID must occur only once");
            }
        }
        if (sources.stream().anyMatch(replacements::contains)) {
            throw new IllegalArgumentException("Source and replacement ID sets must be disjoint");
        }
    }

    public String description() { return description; }
    public String projectId() { return projectId; }
    public String expectedVersion() { return expectedVersion; }
    public String expectedSaveId() { return expectedSaveId; }
    public List<String> sourcePackageIds() { return sourcePackageIds; }
    public List<Mapping> mappings() { return mappings; }
    public boolean retireSourcePackages() { return retireSourcePackages; }

    public void inspectProject(String id, String version, String saveId) {
        if (!projectId.equals(id) || !expectedVersion.equals(version) || !expectedSaveId.equals(saveId)) {
            throw new IllegalArgumentException("The open project's ID, saved version or save ID differs from this plan");
        }
    }

    public static void inspectMapping(Mapping mapping, String oldName, String oldKind, boolean oldPrimary,
            String newName, String newKind, boolean newAttached) {
        if (!oldPrimary || !newAttached) {
            throw new IllegalArgumentException("Mappings must replace primary-project elements with attached-library elements");
        }
        if (!mapping.qualifiedName().equals(oldName) || !mapping.qualifiedName().equals(newName)
                || !mapping.kind().equals(oldKind) || !mapping.kind().equals(newKind)) {
            throw new IllegalArgumentException("The mapped qualified name or element kind differs from capture: "
                    + mapping.oldElementId());
        }
    }

    /** An interface's relationship ends are derived from its two declared port types. */
    public static void inspectDerivedInterfaceEndpoints(List<String> sources, List<String> targets,
            List<String> ownedEndTypes) {
        if (ownedEndTypes.size() != 2 || sources.size() != 1 || targets.size() != 1
                || !sources.get(0).equals(ownedEndTypes.get(0))
                || !targets.get(0).equals(ownedEndTypes.get(1))) {
            throw new IllegalArgumentException("Interface endpoints do not match two explicit owned port typings");
        }
    }

    public static LibraryReferenceUpdatePlan fromJson(Map<String, Object> input) {
        fields(input, Set.of("schema", "description", "project_id", "expected_project_version", "expected_save_id",
                "source_package_ids", "mappings", "retire_source_packages"));
        if (!SCHEMA.equals(input.get("schema"))) {
            throw new IllegalArgumentException("Expected update schema " + SCHEMA);
        }
        List<String> packages = new ArrayList<>();
        for (Object value : Json.array(input.get("source_package_ids"))) { packages.add(Json.string(value)); }
        List<Mapping> mappings = new ArrayList<>();
        for (Object value : Json.array(input.get("mappings"))) {
            Map<String, Object> row = Json.object(value);
            fields(row, Set.of("old_element_id", "new_element_id", "qualified_name", "kind"));
            mappings.add(new Mapping(Json.string(row.get("old_element_id")), Json.string(row.get("new_element_id")),
                    Json.string(row.get("qualified_name")), Json.string(row.get("kind"))));
        }
        Object retire = input.getOrDefault("retire_source_packages", false);
        if (!(retire instanceof Boolean flag)) {
            throw new IllegalArgumentException("retire_source_packages must be a JSON boolean");
        }
        return new LibraryReferenceUpdatePlan(input.containsKey("description") ? Json.string(input.get("description"))
                : "Attach reusable component libraries without replacing study instances", Json.string(input.get("project_id")),
                Json.string(input.get("expected_project_version")), Json.string(input.get("expected_save_id")),
                packages, mappings, flag);
    }

    private static void fields(Map<String, Object> input, Set<String> allowed) {
        for (String key : input.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown library-reference field: " + key); }
        }
    }

    private static String text(String value, String field, boolean emptyAllowed) {
        if (value == null || (!emptyAllowed && value.isBlank()) || !value.equals(value.trim())) {
            throw new IllegalArgumentException("An exact " + (emptyAllowed ? "" : "nonempty ") + field + " is required");
        }
        for (int index = 0; index < value.length(); index++) {
            if (Character.isISOControl(value.charAt(index))) {
                throw new IllegalArgumentException("Control character in " + field);
            }
        }
        return value;
    }
}
