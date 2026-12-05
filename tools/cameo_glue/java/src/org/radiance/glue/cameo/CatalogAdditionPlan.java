package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Manifest for native textual import of new definitions or features, followed by bounded relocation. */
public final class CatalogAdditionPlan {
    public static final String SCHEMA = "glue-cameo-catalog-addition-v1";

    public record Declaration(String name, String kind) {
        public Declaration {
            name = identifier(name, "declaration name");
            if (!Set.of("item", "part", "package", "attribute", "reference", "action").contains(kind)) {
                throw new IllegalArgumentException("Only item/part/package definitions and attribute/reference/action usages are supported by catalog addition");
            }
        }

        public boolean feature() { return Set.of("attribute", "reference", "action").contains(kind); }
    }

    public record Group(String sourceNamespace, String targetElementId, String targetQualifiedName,
                        List<Declaration> declarations) {
        public Group {
            sourceNamespace = qualified(sourceNamespace, "source_namespace");
            targetElementId = text(targetElementId, "target_element_id");
            targetQualifiedName = targetName(targetQualifiedName);
            declarations = List.copyOf(declarations);
            if (declarations.isEmpty()) { throw new IllegalArgumentException("Every group must contain declarations"); }
            Set<String> names = new LinkedHashSet<>();
            for (Declaration declaration : declarations) {
                if (!names.add(declaration.name())) { throw new IllegalArgumentException("Duplicate new declaration name"); }
                if (declaration.feature() != declarations.get(0).feature()) {
                    throw new IllegalArgumentException("A group cannot mix definitions and feature usages");
                }
            }
        }

        /** Features are staged in a part definition; definitions/packages are staged in a package. */
        public boolean features() { return declarations.get(0).feature(); }
    }

    private final String description;
    private final String stagingPackage;
    private final String sysmlText;
    private final List<Group> groups;

    public CatalogAdditionPlan(String description, String stagingPackage, String sysmlText, List<Group> groups) {
        this.description = text(description, "description");
        this.stagingPackage = identifier(stagingPackage, "staging_package");
        if (sysmlText == null || sysmlText.isBlank()) { throw new IllegalArgumentException("Native SysML text is required"); }
        this.sysmlText = sysmlText;
        this.groups = List.copyOf(groups);
        if (this.groups.isEmpty()) { throw new IllegalArgumentException("At least one import group is required"); }
        Set<String> sources = new LinkedHashSet<>();
        Set<String> targets = new LinkedHashSet<>();
        for (Group group : this.groups) {
            if (!group.sourceNamespace().startsWith(stagingPackage + "::")) {
                throw new IllegalArgumentException("Each source namespace must be inside the unique staging package");
            }
            if (!sources.add(group.sourceNamespace()) || !targets.add(group.targetElementId())) {
                throw new IllegalArgumentException("Source and target packages must each occur once");
            }
        }
    }

    public String description() { return description; }
    public String stagingPackage() { return stagingPackage; }
    public String sysmlText() { return sysmlText; }
    public List<Group> groups() { return groups; }
    public int declarationCount() { return groups.stream().mapToInt(group -> group.declarations().size()).sum(); }

    public static CatalogAdditionPlan fromJson(Map<String, Object> input) {
        keys(input, Set.of("schema", "description", "staging_package", "sysml_text", "groups"));
        if (!SCHEMA.equals(input.get("schema"))) { throw new IllegalArgumentException("Expected update schema " + SCHEMA); }
        List<Group> groups = new ArrayList<>();
        for (Object raw : Json.array(input.get("groups"))) {
            Map<String, Object> row = Json.object(raw);
            keys(row, Set.of("source_namespace", "target_element_id", "target_qualified_name", "declarations"));
            List<Declaration> declarations = new ArrayList<>();
            for (Object value : Json.array(row.get("declarations"))) {
                Map<String, Object> declaration = Json.object(value);
                keys(declaration, Set.of("name", "kind"));
                declarations.add(new Declaration(Json.string(declaration.get("name")), Json.string(declaration.get("kind"))));
            }
            groups.add(new Group(Json.string(row.get("source_namespace")), Json.string(row.get("target_element_id")),
                    Json.string(row.get("target_qualified_name")), declarations));
        }
        return new CatalogAdditionPlan(input.containsKey("description") ? Json.string(input.get("description"))
                : "Add new Glue catalog declarations", Json.string(input.get("staging_package")),
                Json.string(input.get("sysml_text")), groups);
    }

    private static void keys(Map<String, Object> row, Set<String> allowed) {
        for (String key : row.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown catalog-addition field: " + key); }
        }
    }

    private static String identifier(String value, String field) {
        String result = text(value, field);
        if (!result.matches("[A-Za-z_][A-Za-z0-9_]*")) {
            throw new IllegalArgumentException("A simple SysML identifier is required for " + field);
        }
        return result;
    }

    private static String qualified(String value, String field) {
        String result = text(value, field);
        if (!result.contains("::")) { throw new IllegalArgumentException("Fully qualified " + field + " required"); }
        return result;
    }

    private static String targetName(String value) {
        String result = text(value, "target_qualified_name");
        if (!result.contains("::") && !result.matches("[A-Za-z_][A-Za-z0-9_]*")) {
            throw new IllegalArgumentException("A qualified name or simple root identifier is required for target_qualified_name");
        }
        return result;
    }

    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        for (int index = 0; index < value.length(); index++) {
            if (Character.isISOControl(value.charAt(index))) { throw new IllegalArgumentException("Control character in " + field); }
        }
        return value;
    }
}
