package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Identity-pinned package ownership edits. This plan never contains replacement model text. */
public final class PackageReorganizationPlan {
    public static final String SCHEMA = "glue-cameo-package-reorganization-plan-v1";
    public record PackageSpec(String key, String name, String qualifiedName, String parentKey, String parentElementId) { }
    public record Move(String elementId, String membershipId, String qualifiedName, String ownerId, String targetKey,
            String targetElementId, String targetQualifiedName) {
        public Move(String elementId, String membershipId, String qualifiedName, String ownerId, String targetKey) {
            this(elementId, membershipId, qualifiedName, ownerId, targetKey, null, null);
        }
    }
    public record RemoveImport(String elementId, String importedElementId, String ownerId) { }
    public record RemovePackage(String elementId, String membershipId, String qualifiedName, String ownerId,
            List<String> expectedDocumentationIds) {
        public RemovePackage { expectedDocumentationIds = List.copyOf(expectedDocumentationIds); }
    }

    private final String description;
    private final String projectId;
    private final String expectedVersion;
    private final String expectedSaveId;
    private final List<PackageSpec> packages;
    private final List<Move> moves;
    private final List<RemoveImport> imports;
    private final List<RemovePackage> emptyPackages;

    public PackageReorganizationPlan(String description, String projectId, String expectedVersion, String expectedSaveId,
            List<PackageSpec> packages, List<Move> moves, List<RemoveImport> imports, List<RemovePackage> emptyPackages) {
        this.description = text(description, "description");
        this.projectId = text(projectId, "project_id");
        this.expectedVersion = text(expectedVersion, "expected_project_version");
        this.expectedSaveId = text(expectedSaveId, "expected_save_id");
        this.packages = List.copyOf(packages);
        this.moves = List.copyOf(moves);
        this.imports = List.copyOf(imports);
        this.emptyPackages = List.copyOf(emptyPackages);
        if (moves.isEmpty() || packages.size() > 1024 || moves.size() > 10000) {
            throw new IllegalArgumentException("A bounded nonempty move list is required");
        }
        Set<String> keys = new LinkedHashSet<>();
        Set<String> names = new LinkedHashSet<>();
        for (PackageSpec row : this.packages) {
            text(row.key(), "package key"); text(row.name(), "package name"); text(row.qualifiedName(), "package qualified_name");
            if (row.name().contains("::") || !keys.add(row.key()) || !names.add(row.qualifiedName())) {
                throw new IllegalArgumentException("Package keys and qualified names must be unique; names are local names");
            }
            boolean byKey = row.parentKey() != null;
            if (byKey == (row.parentElementId() != null)) {
                throw new IllegalArgumentException("Specify exactly one parent_key or parent_element_id");
            }
            if (byKey && (!keys.contains(text(row.parentKey(), "parent_key")) || row.parentKey().equals(row.key()))) {
                throw new IllegalArgumentException("New package parents must precede their children");
            }
            if (!byKey) { text(row.parentElementId(), "parent_element_id"); }
        }
        Set<String> modified = new LinkedHashSet<>();
        Set<String> memberships = new LinkedHashSet<>();
        for (Move row : this.moves) {
            identity(row.elementId(), modified); identity(row.membershipId(), memberships);
            text(row.qualifiedName(), "expected_qualified_name"); text(row.ownerId(), "expected_owner_id");
            boolean keyed = row.targetKey() != null;
            if (keyed == (row.targetElementId() != null)) {
                throw new IllegalArgumentException("Specify exactly one target_package_key or target_package_id");
            }
            if (keyed) {
                if (!keys.contains(text(row.targetKey(), "target_package_key"))) {
                    throw new IllegalArgumentException("Unknown move target package key");
                }
                if (row.targetQualifiedName() != null) {
                    throw new IllegalArgumentException("expected_target_qualified_name requires target_package_id");
                }
            } else {
                text(row.targetElementId(), "target_package_id");
                text(row.targetQualifiedName(), "expected_target_qualified_name");
            }
        }
        for (RemoveImport row : this.imports) {
            identity(row.elementId(), modified); text(row.importedElementId(), "expected_imported_element_id");
            text(row.ownerId(), "expected_owner_id");
        }
        for (RemovePackage row : this.emptyPackages) {
            identity(row.elementId(), modified); identity(row.membershipId(), memberships);
            text(row.qualifiedName(), "expected_qualified_name"); text(row.ownerId(), "expected_owner_id");
            Set<String> docs = new LinkedHashSet<>();
            for (String value : row.expectedDocumentationIds()) { identity(value, docs); }
            if (docs.contains(row.elementId()) || docs.contains(row.membershipId())) {
                throw new IllegalArgumentException("Documentation candidates must be distinct from the retired package and membership");
            }
        }
        for (String membership : memberships) {
            if (modified.contains(membership)) { throw new IllegalArgumentException("An owning membership cannot be another edit target"); }
        }
        for (PackageSpec row : this.packages) {
            if (row.parentElementId() != null && modified.contains(row.parentElementId())) {
                throw new IllegalArgumentException("A new package must use a retained existing parent or an earlier new parent");
            }
        }
        for (Move row : this.moves) {
            if (row.targetElementId() != null && modified.contains(row.targetElementId())) {
                throw new IllegalArgumentException("An existing move destination must be retained by this plan");
            }
        }
    }

    public String description() { return description; }
    public String projectId() { return projectId; }
    public String expectedVersion() { return expectedVersion; }
    public String expectedSaveId() { return expectedSaveId; }
    public List<PackageSpec> packages() { return packages; }
    public List<Move> moves() { return moves; }
    public List<RemoveImport> imports() { return imports; }
    public List<RemovePackage> emptyPackages() { return emptyPackages; }

    public void inspectProject(String project, String version, String saveId) {
        if (!projectId.equals(project) || !expectedVersion.equals(version) || !expectedSaveId.equals(saveId)) {
            throw new IllegalArgumentException("The open project's ID, saved version or save ID differs from this plan");
        }
    }

    public static PackageReorganizationPlan fromJson(Map<String, Object> input) {
        fields(input, Set.of("schema", "description", "project_id", "expected_project_version", "expected_save_id",
                "packages", "moves", "remove_imports", "remove_empty_packages"), "plan");
        if (!SCHEMA.equals(input.get("schema"))) { throw new IllegalArgumentException("Expected update schema " + SCHEMA); }
        List<PackageSpec> packages = new ArrayList<>();
        for (Object value : Json.array(input.get("packages"))) {
            Map<String, Object> row = Json.object(value);
            fields(row, Set.of("key", "name", "qualified_name", "parent_key", "parent_element_id"), "package");
            packages.add(new PackageSpec(string(row, "key"), string(row, "name"), string(row, "qualified_name"),
                    optional(row, "parent_key"), optional(row, "parent_element_id")));
        }
        List<Move> moves = new ArrayList<>();
        for (Object value : Json.array(input.get("moves"))) {
            Map<String, Object> row = Json.object(value);
            fields(row, Set.of("element_id", "owning_membership_id", "expected_qualified_name", "expected_owner_id",
                    "target_package_key", "target_package_id", "expected_target_qualified_name"), "move");
            moves.add(new Move(string(row, "element_id"), string(row, "owning_membership_id"),
                    string(row, "expected_qualified_name"), string(row, "expected_owner_id"), optional(row, "target_package_key"),
                    optional(row, "target_package_id"), optional(row, "expected_target_qualified_name")));
        }
        List<RemoveImport> imports = new ArrayList<>();
        for (Object value : Json.array(input.get("remove_imports"))) {
            Map<String, Object> row = Json.object(value);
            fields(row, Set.of("element_id", "expected_imported_element_id", "expected_owner_id"), "remove_import");
            imports.add(new RemoveImport(string(row, "element_id"), string(row, "expected_imported_element_id"), string(row, "expected_owner_id")));
        }
        List<RemovePackage> empty = new ArrayList<>();
        for (Object value : Json.array(input.get("remove_empty_packages"))) {
            Map<String, Object> row = Json.object(value);
            fields(row, Set.of("element_id", "owning_membership_id", "expected_qualified_name", "expected_owner_id", "expected_documentation_ids"), "remove_empty_package");
            List<String> docs = new ArrayList<>();
            if (row.containsKey("expected_documentation_ids")) {
                for (Object valueId : Json.array(row.get("expected_documentation_ids"))) { docs.add(text(Json.string(valueId), "expected_documentation_ids")); }
            }
            empty.add(new RemovePackage(string(row, "element_id"), string(row, "owning_membership_id"),
                    string(row, "expected_qualified_name"), string(row, "expected_owner_id"), docs));
        }
        return new PackageReorganizationPlan(string(input, "description"), string(input, "project_id"),
                string(input, "expected_project_version"), string(input, "expected_save_id"), packages, moves, imports, empty);
    }

    private static void fields(Map<String, Object> row, Set<String> allowed, String scope) {
        for (String key : row.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown " + scope + " field: " + key); }
        }
    }
    private static String string(Map<String, Object> row, String key) { return text(Json.string(row.get(key)), key); }
    private static String optional(Map<String, Object> row, String key) { return row.containsKey(key) ? string(row, key) : null; }
    private static void identity(String value, Set<String> ids) {
        if (!ids.add(text(value, "element identity"))) { throw new IllegalArgumentException("Duplicate edit identity: " + value); }
    }
    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        for (int i = 0; i < value.length(); i++) {
            if (Character.isISOControl(value.charAt(i))) { throw new IllegalArgumentException("Control character in " + field); }
        }
        return value;
    }
}
