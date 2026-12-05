package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Pure plan guards only; actual model moves require a live supported SDK project. */
public final class PackageReorganizationPlanTest {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++; if (!value) { throw new AssertionError(message); }
    }
    private static void reject(Runnable runnable, String message) {
        boolean failed = false;
        try { runnable.run(); } catch (IllegalArgumentException expected) { failed = true; }
        check(failed, message);
    }
    private static Map<String, Object> fixture() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", PackageReorganizationPlan.SCHEMA); result.put("description", "Move a preserved library definition");
        result.put("project_id", "project-id"); result.put("expected_project_version", "17"); result.put("expected_save_id", "save-id");
        result.put("packages", List.of(Map.of("key", "root", "name", "glueoptics", "qualified_name", "glueoptics", "parent_element_id", "compilation-root"),
                Map.of("key", "models", "name", "models", "qualified_name", "glueoptics::models", "parent_key", "root")));
        result.put("moves", List.of(Map.of("element_id", "lens-id", "owning_membership_id", "lens-membership",
                "expected_qualified_name", "OldOptics::ThinLens", "expected_owner_id", "old-package", "target_package_key", "models")));
        result.put("remove_imports", List.of(Map.of("element_id", "old-import", "expected_imported_element_id", "old-package", "expected_owner_id", "consumer")));
        result.put("remove_empty_packages", List.of(Map.of("element_id", "old-package", "owning_membership_id", "old-package-membership",
                "expected_qualified_name", "OldOptics", "expected_owner_id", "compilation-root")));
        return result;
    }
    private static Map<String, Object> existingDestination() {
        Map<String, Object> result = fixture();
        result.put("packages", List.of());
        result.put("moves", List.of(Map.of("element_id", "port-id", "owning_membership_id", "port-membership",
                "expected_qualified_name", "Study::FieldPort", "expected_owner_id", "study-api",
                "target_package_id", "optics-api", "expected_target_qualified_name", "glueoptics::OpticsApi")));
        result.put("remove_imports", List.of());
        result.put("remove_empty_packages", List.of());
        return result;
    }
    private static Map<String, Object> firstMove(Map<String, Object> source) {
        return new LinkedHashMap<>(Json.object(Json.array(source.get("moves")).get(0)));
    }
    public static void main(String[] args) {
        PackageReorganizationPlan plan = PackageReorganizationPlan.fromJson(fixture());
        check(plan.moves().size() == 1 && plan.packages().size() == 2, "Exact planned moves and skeleton are retained");
        check(plan.moves().get(0).membershipId().equals("lens-membership"), "The existing membership is explicitly pinned");
        plan.inspectProject("project-id", "17", "save-id"); check(true, "Exact project revision is accepted");
        reject(() -> plan.inspectProject("other", "17", "save-id"), "Wrong project is rejected");
        reject(() -> plan.inspectProject("project-id", "18", "save-id"), "Changed saved version is rejected");
        reject(() -> plan.inspectProject("project-id", "17", "other"), "Changed save identity is rejected");
        Map<String, Object> unknown = fixture(); unknown.put("sysml_text", "package Replacement {}");
        reject(() -> PackageReorganizationPlan.fromJson(unknown), "Replacement/import text is outside this schema");
        Map<String, Object> missing = fixture(); missing.remove("expected_save_id");
        reject(() -> PackageReorganizationPlan.fromJson(missing), "Saved identity must be provided");
        Map<String, Object> cycle = fixture(); cycle.put("packages", List.of(Map.of("key", "root", "name", "glueoptics",
                "qualified_name", "glueoptics", "parent_key", "root")));
        reject(() -> PackageReorganizationPlan.fromJson(cycle), "Self-containing package skeleton is rejected");
        Map<String, Object> forward = fixture(); forward.put("packages", List.of(Map.of("key", "root", "name", "glueoptics",
                "qualified_name", "glueoptics", "parent_key", "later")));
        reject(() -> PackageReorganizationPlan.fromJson(forward), "Unknown/forward parent keys are rejected");
        Map<String, Object> twoParents = fixture(); twoParents.put("packages", List.of(Map.of("key", "root", "name", "glueoptics",
                "qualified_name", "glueoptics", "parent_key", "other", "parent_element_id", "compilation-root")));
        reject(() -> PackageReorganizationPlan.fromJson(twoParents), "Ambiguous parent definitions are rejected");
        Map<String, Object> target = fixture(); target.put("moves", List.of(Map.of("element_id", "lens-id", "owning_membership_id", "lens-membership",
                "expected_qualified_name", "OldOptics::ThinLens", "expected_owner_id", "old-package", "target_package_key", "missing")));
        reject(() -> PackageReorganizationPlan.fromJson(target), "Unknown move targets are rejected");
        Map<String, Object> duplicate = fixture(); Object move = Json.array(duplicate.get("moves")).get(0); duplicate.put("moves", List.of(move, move));
        reject(() -> PackageReorganizationPlan.fromJson(duplicate), "Duplicate moved element IDs are rejected");
        Map<String, Object> membership = fixture(); membership.put("remove_imports", List.of(Map.of("element_id", "lens-membership",
                "expected_imported_element_id", "old-package", "expected_owner_id", "consumer")));
        reject(() -> PackageReorganizationPlan.fromJson(membership), "A moved owning membership cannot be deleted separately");
        Map<String, Object> deleteMoved = fixture(); deleteMoved.put("remove_empty_packages", List.of(Map.of("element_id", "lens-id",
                "owning_membership_id", "other-membership", "expected_qualified_name", "OldOptics::ThinLens", "expected_owner_id", "old-package")));
        reject(() -> PackageReorganizationPlan.fromJson(deleteMoved), "Moved and deleted identities must be disjoint");
        Map<String, Object> unstableParent = fixture(); unstableParent.put("packages", List.of(Map.of("key", "root", "name", "glueoptics",
                "qualified_name", "glueoptics", "parent_element_id", "old-package")));
        reject(() -> PackageReorganizationPlan.fromJson(unstableParent), "New namespaces cannot be anchored in a retired package");
        List<PackageReorganizationPlan.PackageSpec> mutable = new ArrayList<>(plan.packages());
        PackageReorganizationPlan copy = new PackageReorganizationPlan(plan.description(), plan.projectId(), plan.expectedVersion(), plan.expectedSaveId(),
                mutable, plan.moves(), plan.imports(), plan.emptyPackages());
        mutable.clear(); check(copy.packages().size() == 2, "Caller cannot change a reviewed plan through mutable lists");
        boolean unmodifiable = false; try { copy.moves().clear(); } catch (UnsupportedOperationException expected) { unmodifiable = true; }
        check(unmodifiable, "Returned move list is immutable");
        check(plan.emptyPackages().get(0).expectedDocumentationIds().isEmpty(), "Cleanup without explicit documentation candidates remains strict");
        Map<String, Object> documented = fixture();
        documented.put("remove_empty_packages", List.of(Map.of("element_id", "old-package", "owning_membership_id", "old-package-membership",
                "expected_qualified_name", "OldOptics", "expected_owner_id", "compilation-root", "expected_documentation_ids", List.of("old-root-doc"))));
        PackageReorganizationPlan withDoc = PackageReorganizationPlan.fromJson(documented);
        check(withDoc.emptyPackages().get(0).expectedDocumentationIds().equals(List.of("old-root-doc")),
                "Exact old package documentation candidates are retained for live public-type verification");
        Map<String, Object> repeatedDoc = fixture();
        repeatedDoc.put("remove_empty_packages", List.of(Map.of("element_id", "old-package", "owning_membership_id", "old-package-membership",
                "expected_qualified_name", "OldOptics", "expected_owner_id", "compilation-root", "expected_documentation_ids", List.of("doc-id", "doc-id"))));
        reject(() -> PackageReorganizationPlan.fromJson(repeatedDoc), "Duplicate documentation candidate IDs are rejected");
        Map<String, Object> packageAsDoc = fixture();
        packageAsDoc.put("remove_empty_packages", List.of(Map.of("element_id", "old-package", "owning_membership_id", "old-package-membership",
                "expected_qualified_name", "OldOptics", "expected_owner_id", "compilation-root", "expected_documentation_ids", List.of("old-package"))));
        reject(() -> PackageReorganizationPlan.fromJson(packageAsDoc), "The retired package cannot be asserted to be its own Documentation");
        PackageReorganizationPlan existing = PackageReorganizationPlan.fromJson(existingDestination());
        check(existing.packages().isEmpty() && existing.moves().size() == 1,
                "Moving into an existing package needs no new package skeleton");
        check(existing.moves().get(0).targetElementId().equals("optics-api")
                        && existing.moves().get(0).targetQualifiedName().equals("glueoptics::OpticsApi"),
                "The existing destination is pinned by ID and qualified name");
        check(plan.moves().get(0).targetElementId() == null && plan.moves().get(0).targetKey().equals("models"),
                "Existing keyed plans retain their original destination behavior");
        PackageReorganizationPlan.Move legacy = new PackageReorganizationPlan.Move("id", "member", "Old::Type", "owner", "models");
        check(legacy.targetElementId() == null && legacy.targetQualifiedName() == null,
                "The original five-argument move constructor remains available");
        Map<String, Object> bothTargets = existingDestination();
        Map<String, Object> both = firstMove(bothTargets); both.put("target_package_key", "models"); bothTargets.put("moves", List.of(both));
        reject(() -> PackageReorganizationPlan.fromJson(bothTargets), "Keyed and existing destinations are mutually exclusive");
        Map<String, Object> noTarget = existingDestination();
        Map<String, Object> absent = firstMove(noTarget); absent.remove("target_package_id"); noTarget.put("moves", List.of(absent));
        reject(() -> PackageReorganizationPlan.fromJson(noTarget), "A move must select a destination");
        Map<String, Object> missingTargetName = existingDestination();
        Map<String, Object> unnamed = firstMove(missingTargetName); unnamed.remove("expected_target_qualified_name");
        missingTargetName.put("moves", List.of(unnamed));
        reject(() -> PackageReorganizationPlan.fromJson(missingTargetName), "Existing destination names must be guarded");
        Map<String, Object> blankTarget = existingDestination();
        Map<String, Object> blank = firstMove(blankTarget); blank.put("target_package_id", " "); blankTarget.put("moves", List.of(blank));
        reject(() -> PackageReorganizationPlan.fromJson(blankTarget), "Blank existing destination IDs are rejected");
        Map<String, Object> extraName = fixture();
        Map<String, Object> keyedName = firstMove(extraName); keyedName.put("expected_target_qualified_name", "glueoptics::models");
        extraName.put("moves", List.of(keyedName));
        reject(() -> PackageReorganizationPlan.fromJson(extraName), "Existing-destination name guards cannot decorate a keyed destination");
        Map<String, Object> emptyKeyed = fixture(); emptyKeyed.put("packages", List.of());
        reject(() -> PackageReorganizationPlan.fromJson(emptyKeyed), "An empty creation list cannot satisfy a keyed destination");
        Map<String, Object> emptyMoves = existingDestination(); emptyMoves.put("moves", List.of());
        reject(() -> PackageReorganizationPlan.fromJson(emptyMoves), "Existing destinations do not make an empty move list valid");
        Map<String, Object> deletedTarget = existingDestination();
        deletedTarget.put("remove_empty_packages", List.of(Map.of("element_id", "optics-api", "owning_membership_id", "api-membership",
                "expected_qualified_name", "glueoptics::OpticsApi", "expected_owner_id", "optics-root")));
        reject(() -> PackageReorganizationPlan.fromJson(deletedTarget), "An existing destination cannot be retired by the same plan");
        Map<String, Object> selfTarget = existingDestination();
        Map<String, Object> self = firstMove(selfTarget); self.put("target_package_id", "port-id"); selfTarget.put("moves", List.of(self));
        reject(() -> PackageReorganizationPlan.fromJson(selfTarget), "A moved element cannot also be its destination");
        System.out.println("PackageReorganizationPlanTest: " + checks + " checks passed");
    }
}
