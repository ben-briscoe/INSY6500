package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Guarded edits to existing definition bases and abstract flags; contains no SysML evaluator. */
public final class DefinitionUpdatePlan {
    public static final String SCHEMA = "glue-cameo-definition-update-v1";

    public record Update(String elementId, String qualifiedName, List<String> expectedBases,
                         List<String> desiredBases, Boolean expectedAbstract, Boolean desiredAbstract) {
        public Update(String elementId, String qualifiedName, List<String> expectedBases, List<String> desiredBases) {
            this(elementId, qualifiedName, expectedBases, desiredBases, null, null);
        }

        public Update {
            elementId = text(elementId, "element_id");
            qualifiedName = qualified(qualifiedName, "qualified_name");
            expectedBases = names(expectedBases, "expected_bases");
            desiredBases = names(desiredBases, "desired_bases");
            if (desiredBases.contains(qualifiedName)) {
                throw new IllegalArgumentException("A definition cannot be its own direct base: " + qualifiedName);
            }
            if ((expectedAbstract == null) != (desiredAbstract == null)) {
                throw new IllegalArgumentException("expected_abstract and desired_abstract must be provided together");
            }
        }
    }

    public record Change(List<String> allCurrentBases, List<String> declaredBases,
                         List<String> desiredBases, int retained, int retargeted, int created,
                         int removed, boolean changed, Boolean expectedAbstract, Boolean desiredAbstract) {
        public Change {
            allCurrentBases = List.copyOf(allCurrentBases);
            declaredBases = List.copyOf(declaredBases);
            desiredBases = List.copyOf(desiredBases);
        }

        public boolean abstractChanged() {
            return expectedAbstract != null && !expectedAbstract.equals(desiredAbstract);
        }

        public Map<String, Object> report() {
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("all_current_bases", allCurrentBases);
            result.put("declared_bases", declaredBases);
            result.put("desired_bases", desiredBases);
            result.put("retained_links", retained);
            result.put("retargeted_links", retargeted);
            result.put("created_links", created);
            result.put("removed_links", removed);
            if (expectedAbstract != null) {
                result.put("expected_abstract", expectedAbstract);
                result.put("desired_abstract", desiredAbstract);
            }
            result.put("abstract_changed", abstractChanged());
            result.put("changed", changed);
            return result;
        }
    }

    private final String description;
    private final List<Update> updates;

    public DefinitionUpdatePlan(String description, List<Update> updates) {
        this.description = text(description, "description");
        this.updates = List.copyOf(updates);
        if (this.updates.isEmpty()) { throw new IllegalArgumentException("At least one update is required"); }
        Set<String> ids = new LinkedHashSet<>();
        Set<String> names = new LinkedHashSet<>();
        for (Update update : this.updates) {
            if (!ids.add(update.elementId()) || !names.add(update.qualifiedName())) {
                throw new IllegalArgumentException("A definition occurs more than once in the update plan");
            }
        }
    }

    public String description() { return description; }
    public List<Update> updates() { return updates; }

    public static DefinitionUpdatePlan fromJson(Map<String, Object> input) {
        keys(input, Set.of("schema", "description", "updates"));
        if (!SCHEMA.equals(input.get("schema"))) {
            throw new IllegalArgumentException("Expected update schema " + SCHEMA);
        }
        List<Update> rows = new ArrayList<>();
        for (Object raw : Json.array(input.get("updates"))) {
            Map<String, Object> row = Json.object(raw);
            keys(row, Set.of("element_id", "qualified_name", "expected_bases", "desired_bases",
                    "expected_abstract", "desired_abstract"));
            rows.add(new Update(Json.string(row.get("element_id")), Json.string(row.get("qualified_name")),
                    strings(row.get("expected_bases")), strings(row.get("desired_bases")),
                    optionalBoolean(row, "expected_abstract"), optionalBoolean(row, "desired_abstract")));
        }
        return new DefinitionUpdatePlan(input.containsKey("description")
                ? Json.string(input.get("description")) : "Update existing Glue definition bases", rows);
    }

    /** expected_bases includes implied links, exactly as captured by the public SDK. */
    public static Change inspect(Update update, List<String> allCurrentBases, List<String> declaredBases) {
        return inspect(update, allCurrentBases, declaredBases, null);
    }

    public static Change inspect(Update update, List<String> allCurrentBases, List<String> declaredBases,
                                 Boolean currentAbstract) {
        if (!update.expectedBases().equals(allCurrentBases)) {
            throw new IllegalArgumentException("Bases changed since preview for " + update.qualifiedName()
                    + "; expected " + update.expectedBases() + ", found " + allCurrentBases);
        }
        if (update.expectedAbstract() != null && !update.expectedAbstract().equals(currentAbstract)) {
            throw new IllegalArgumentException("Abstract flag changed since preview for " + update.qualifiedName()
                    + "; expected " + update.expectedAbstract() + ", found " + currentAbstract);
        }
        List<String> declared = names(declaredBases, "current declared bases");
        int overlap = Math.min(declared.size(), update.desiredBases().size());
        int retained = 0;
        for (int index = 0; index < overlap; index++) {
            if (declared.get(index).equals(update.desiredBases().get(index))) { retained++; }
        }
        // Retarget in place by position. Even a base-order change retains the
        // existing relationship objects, without reordering a derived list.
        int retargeted = overlap - retained;
        return new Change(allCurrentBases, declared, update.desiredBases(), retained, retargeted,
                update.desiredBases().size() - overlap, declared.size() - overlap,
                !declared.equals(update.desiredBases()) || (update.expectedAbstract() != null
                        && !update.expectedAbstract().equals(update.desiredAbstract())),
                update.expectedAbstract(), update.desiredAbstract());
    }

    private static Boolean optionalBoolean(Map<String, Object> row, String field) {
        if (!row.containsKey(field)) { return null; }
        if (!(row.get(field) instanceof Boolean value)) {
            throw new IllegalArgumentException("A JSON boolean is required for " + field);
        }
        return value;
    }

    private static void keys(Map<String, Object> row, Set<String> allowed) {
        for (String key : row.keySet()) {
            if (!allowed.contains(key)) { throw new IllegalArgumentException("Unknown update field: " + key); }
        }
    }

    private static List<String> strings(Object value) {
        List<String> result = new ArrayList<>();
        for (Object raw : Json.array(value)) { result.add(Json.string(raw)); }
        return result;
    }

    private static List<String> names(List<String> values, String field) {
        List<String> result = new ArrayList<>();
        for (String value : values) {
            String name = qualified(value, field);
            if (result.contains(name)) { throw new IllegalArgumentException("Duplicate " + field + ": " + name); }
            result.add(name);
        }
        return List.copyOf(result);
    }

    private static String qualified(String value, String field) {
        String result = text(value, field);
        if (!result.contains("::")) { throw new IllegalArgumentException("Fully qualified " + field + " required"); }
        return result;
    }

    private static String text(String value, String field) {
        if (value == null || value.isBlank() || !value.equals(value.trim())) {
            throw new IllegalArgumentException("A nonempty, unpadded " + field + " is required");
        }
        for (int i = 0; i < value.length(); i++) {
            if (Character.isISOControl(value.charAt(i))) {
                throw new IllegalArgumentException("Control character in " + field);
            }
        }
        return value;
    }
}
