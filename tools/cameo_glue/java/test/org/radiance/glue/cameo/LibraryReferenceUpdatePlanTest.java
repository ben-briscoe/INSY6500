package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Guards actual migration inputs without inventing a substitute Cameo model. */
public final class LibraryReferenceUpdatePlanTest {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++;
        if (!value) { throw new AssertionError(message); }
    }
    private static void rejected(Runnable action, String text) {
        try { action.run(); }
        catch (IllegalArgumentException expected) {
            check(expected.getMessage().contains(text), "Expected " + text + ": " + expected);
            return;
        }
        throw new AssertionError("Expected rejection: " + text);
    }
    private static Map<String, Object> mapping() {
        return new LinkedHashMap<>(Map.of("old_element_id", "old", "new_element_id", "new",
                "qualified_name", "glueoptics::LaserSource", "kind", "PartDefinition"));
    }
    private static Map<String, Object> json() {
        return new LinkedHashMap<>(Map.of("schema", LibraryReferenceUpdatePlan.SCHEMA, "project_id", "study",
                "expected_project_version", "40", "expected_save_id", "save-40", "source_package_ids", List.of("catalog"),
                "mappings", List.of(mapping())));
    }
    public static void main(String[] args) {
        LibraryReferenceUpdatePlan plan = LibraryReferenceUpdatePlan.fromJson(Json.object(Json.parse(Json.write(json()))));
        check(!plan.retireSourcePackages(), "Retirement is explicit and defaults off");
        check(plan.mappings().get(0).newElementId().equals("new"), "Destination IDs survive JSON transport");
        plan.inspectProject("study", "40", "save-40");
        check(true, "Exact project revision passes");
        rejected(() -> plan.inspectProject("other", "40", "save-40"), "differs from this plan");
        rejected(() -> plan.inspectProject("study", "41", "save-40"), "differs from this plan");
        rejected(() -> plan.inspectProject("study", "40", "other-save"), "differs from this plan");
        var row = plan.mappings().get(0);
        LibraryReferenceUpdatePlan.inspectMapping(row, row.qualifiedName(), row.kind(), true,
                row.qualifiedName(), row.kind(), true);
        check(true, "Exact primary-to-attached correspondence passes");
        rejected(() -> LibraryReferenceUpdatePlan.inspectMapping(row, row.qualifiedName(), row.kind(), false,
                row.qualifiedName(), row.kind(), true), "primary-project");
        rejected(() -> LibraryReferenceUpdatePlan.inspectMapping(row, row.qualifiedName(), row.kind(), true,
                row.qualifiedName(), row.kind(), false), "attached-library");
        rejected(() -> LibraryReferenceUpdatePlan.inspectMapping(row, "renamed", row.kind(), true,
                row.qualifiedName(), row.kind(), true), "qualified name");
        rejected(() -> LibraryReferenceUpdatePlan.inspectMapping(row, row.qualifiedName(), row.kind(), true,
                "renamed", row.kind(), true), "qualified name");
        rejected(() -> LibraryReferenceUpdatePlan.inspectMapping(row, row.qualifiedName(), "Feature", true,
                row.qualifiedName(), row.kind(), true), "element kind");
        rejected(() -> LibraryReferenceUpdatePlan.inspectMapping(row, row.qualifiedName(), row.kind(), true,
                row.qualifiedName(), "Feature", true), "element kind");
        var anonymous = new LibraryReferenceUpdatePlan.Mapping("member-old", "member-new", "", "OwningMembership");
        LibraryReferenceUpdatePlan.inspectMapping(anonymous, "", "OwningMembership", true, "", "OwningMembership", true);
        check(true, "Unnamed memberships retain kind and identity guards");
        LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("port"), List.of("conjugate"),
                List.of("port", "conjugate"));
        check(true, "Derived binary interface endpoints agree with their owned port types");
        LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("new-port"), List.of("new-conjugate"),
                List.of("new-port", "new-conjugate"));
        check(true, "Both interface ends agree after port typing replacement");
        rejected(() -> LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("port"), List.of("conjugate"),
                List.of("conjugate", "port")), "explicit owned port typings");
        rejected(() -> LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("port"), List.of("conjugate"),
                List.of("port")), "explicit owned port typings");
        rejected(() -> LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("port"), List.of("conjugate"),
                List.of("port", "conjugate", "third")), "explicit owned port typings");
        rejected(() -> LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("port", "second"), List.of("conjugate"),
                List.of("port", "conjugate")), "explicit owned port typings");
        rejected(() -> LibraryReferenceUpdatePlan.inspectDerivedInterfaceEndpoints(List.of("port"), List.of("other"),
                List.of("port", "conjugate")), "explicit owned port typings");
        rejected(() -> new LibraryReferenceUpdatePlan.Mapping("same", "same", "name", "kind"), "distinct");
        rejected(() -> new LibraryReferenceUpdatePlan.Mapping(" old", "new", "name", "kind"), "exact");
        rejected(() -> new LibraryReferenceUpdatePlan.Mapping("old", "new", "name\n", "kind"), "exact");
        rejected(() -> new LibraryReferenceUpdatePlan.Mapping("old", "new", "name", ""), "nonempty");
        Map<String, Object> invalid = json(); invalid.put("schema", "other");
        rejected(() -> LibraryReferenceUpdatePlan.fromJson(invalid), "Expected update schema");
        Map<String, Object> unknown = json(); unknown.put("delete_all", true);
        rejected(() -> LibraryReferenceUpdatePlan.fromJson(unknown), "Unknown library-reference field");
        Map<String, Object> unknownRow = mapping(); unknownRow.put("rename", "something");
        Map<String, Object> extra = json(); extra.put("mappings", List.of(unknownRow));
        rejected(() -> LibraryReferenceUpdatePlan.fromJson(extra), "Unknown library-reference field");
        Map<String, Object> wrongFlag = json(); wrongFlag.put("retire_source_packages", "true");
        rejected(() -> LibraryReferenceUpdatePlan.fromJson(wrongFlag), "JSON boolean");
        Map<String, Object> retire = json(); retire.put("retire_source_packages", true);
        check(LibraryReferenceUpdatePlan.fromJson(retire).retireSourcePackages(), "Retirement requires affirmative boolean");
        rejected(() -> new LibraryReferenceUpdatePlan("test", "study", "40", "save", List.of(), List.of(row), false), "Nonempty");
        rejected(() -> new LibraryReferenceUpdatePlan("test", "study", "40", "save", List.of("p"), List.of(), false), "Nonempty");
        rejected(() -> new LibraryReferenceUpdatePlan("test", "study", "40", "save", List.of("p", "p"), List.of(row), false), "Duplicate source");
        rejected(() -> new LibraryReferenceUpdatePlan("test", "study", "40", "save", List.of("p"), List.of(row, row), false), "only once");
        var reusedDestination = new LibraryReferenceUpdatePlan.Mapping("other-old", "new", "other", "kind");
        rejected(() -> new LibraryReferenceUpdatePlan("test", "study", "40", "save", List.of("p"), List.of(row, reusedDestination), false), "only once");
        var overlapping = new LibraryReferenceUpdatePlan.Mapping("new", "another", "other", "kind");
        rejected(() -> new LibraryReferenceUpdatePlan("test", "study", "40", "save", List.of("p"), List.of(row, overlapping), false), "disjoint");
        List<String> mutablePackages = new ArrayList<>(List.of("p"));
        List<LibraryReferenceUpdatePlan.Mapping> mutableRows = new ArrayList<>(List.of(row));
        var copied = new LibraryReferenceUpdatePlan("test", "study", "40", "save", mutablePackages, mutableRows, false);
        mutablePackages.clear(); mutableRows.clear();
        check(copied.sourcePackageIds().size() == 1 && copied.mappings().size() == 1, "Input collections are copied");
        try { copied.mappings().clear(); throw new AssertionError("Mutable mapping list"); }
        catch (UnsupportedOperationException expected) { check(true, "Mappings are immutable"); }
        System.out.println("LibraryReferenceUpdatePlanTest: " + checks + " checks passed");
    }
}
