package org.radiance.glue.cameo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Tests the bounded import manifest; the vendor service owns SysML parsing. */
public final class CatalogAdditionPlanTest {
    private static int checks;
    private static final String STAGE = "_GlueCatalogDelta_test";
    private static final String SOURCE = STAGE + "::'API Contracts'";
    private static final String TARGET = "Study::'API Contracts'";
    private static final String TEXT = "package " + STAGE + " { package 'API Contracts' { item def AddedFrame; } }\n";

    private static void check(boolean value, String message) {
        checks++;
        if (!value) { throw new AssertionError(message); }
    }

    private static void rejected(Runnable action, String message) {
        try { action.run(); }
        catch (IllegalArgumentException error) {
            check(error.getMessage().contains(message), "Expected rejection containing " + message + ": " + error);
            return;
        }
        throw new AssertionError("Expected rejection: " + message);
    }

    private static CatalogAdditionPlan.Group group(List<CatalogAdditionPlan.Declaration> declarations) {
        return new CatalogAdditionPlan.Group(SOURCE, "target-id", TARGET, declarations);
    }

    private static Map<String, Object> json() {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("schema", CatalogAdditionPlan.SCHEMA);
        result.put("staging_package", STAGE);
        result.put("sysml_text", TEXT);
        result.put("groups", List.of(Map.of("source_namespace", SOURCE, "target_element_id", "target-id",
                "target_qualified_name", TARGET, "declarations", List.of(Map.of("name", "AddedFrame", "kind", "item")))));
        return result;
    }

    public static void main(String[] args) {
        CatalogAdditionPlan parsed = CatalogAdditionPlan.fromJson(Json.object(Json.parse(Json.write(json()))));
        check(parsed.sysmlText().equals(TEXT), "The exact native source including its newline is retained");
        check(parsed.stagingPackage().equals(STAGE) && parsed.groups().get(0).sourceNamespace().equals(SOURCE),
                "Source namespace and reserved staging identity survive JSON parsing");
        check(parsed.groups().get(0).targetElementId().equals("target-id")
                && parsed.groups().get(0).targetQualifiedName().equals(TARGET), "The destination is pinned by ID and qualified name");
        check(parsed.description().equals("Add new Glue catalog declarations"), "Default command description");
        check(parsed.declarationCount() == 1, "Manifest counts definitions without parsing SysML text");
        CatalogAdditionPlan.Declaration frame = new CatalogAdditionPlan.Declaration("AddedFrame", "item");
        CatalogAdditionPlan.Declaration source = new CatalogAdditionPlan.Declaration("AddedSource", "part");
        List<CatalogAdditionPlan.Declaration> declarations = new ArrayList<>(List.of(frame, source));
        CatalogAdditionPlan.Group copied = group(declarations);
        declarations.clear();
        check(copied.declarations().size() == 2, "Caller cannot remove declarations after constructing the group");
        List<CatalogAdditionPlan.Group> groups = new ArrayList<>(List.of(copied));
        CatalogAdditionPlan plan = new CatalogAdditionPlan("Two new types", STAGE, TEXT, groups);
        groups.clear();
        check(plan.declarationCount() == 2, "Caller cannot remove a group after constructing the plan");
        try {
            plan.groups().clear();
            throw new AssertionError("Groups must be immutable");
        } catch (UnsupportedOperationException expected) { check(true, "Groups are immutable"); }
        try {
            copied.declarations().clear();
            throw new AssertionError("Declarations must be immutable");
        } catch (UnsupportedOperationException expected) { check(true, "Declarations are immutable"); }

        CatalogAdditionPlan.Declaration attribute = new CatalogAdditionPlan.Declaration("outputPath", "attribute");
        CatalogAdditionPlan.Declaration reference = new CatalogAdditionPlan.Declaration("platform", "reference");
        check(attribute.feature() && reference.feature(), "Attributes and reference usages are member additions");
        check(!frame.feature() && !source.feature(), "Original definition kinds retain package targets");
        CatalogAdditionPlan.Group members = new CatalogAdditionPlan.Group(STAGE + "::Members", "definition-id",
                "GlueCore::Object", List.of(attribute, reference));
        check(members.features(), "Member groups require part-definition staging and target containers");
        check(!copied.features(), "Existing definition groups remain package additions");
        Map<String, Object> memberJson = json();
        memberJson.put("sysml_text", "package " + STAGE + " { part def Members { attribute outputPath : ScalarValues::String[0..1]; ref part platform : GlueCore::Object[0..1]; } }");
        memberJson.put("groups", List.of(Map.of("source_namespace", members.sourceNamespace(), "target_element_id", members.targetElementId(),
                "target_qualified_name", members.targetQualifiedName(), "declarations", List.of(Map.of("name", "outputPath", "kind", "attribute"),
                        Map.of("name", "platform", "kind", "reference")))));
        CatalogAdditionPlan parsedMembers = CatalogAdditionPlan.fromJson(Json.object(Json.parse(Json.write(memberJson))));
        check(parsedMembers.groups().get(0).features() && parsedMembers.declarationCount() == 2,
                "Member groups survive the existing versioned JSON schema");
        check(parsedMembers.sysmlText().equals(memberJson.get("sysml_text")), "Native parser owns member types and multiplicities");
        CatalogAdditionPlan.Declaration action = new CatalogAdditionPlan.Declaration("ExpectedResponse", "action");
        CatalogAdditionPlan.Declaration namespace = new CatalogAdditionPlan.Declaration("environment", "package");
        check(action.feature() && !namespace.feature(), "Action usages target definitions; packages target packages");
        check(group(List.of(attribute, reference, action)).features(), "Action usages can accompany other new features");
        check(!group(List.of(frame, source, namespace)).features(), "Packages can accompany new definitions");
        Map<String, Object> actionJson = json();
        actionJson.put("sysml_text", "package " + STAGE + " { part def Members { action ExpectedResponse; } }");
        actionJson.put("groups", List.of(Map.of("source_namespace", members.sourceNamespace(), "target_element_id", "api-id",
                "target_qualified_name", "Library::DetectorCoreApi", "declarations", List.of(Map.of("name", "ExpectedResponse", "kind", "action")))));
        check(CatalogAdditionPlan.fromJson(actionJson).groups().get(0).features(), "Action additions survive the versioned plan schema");
        Map<String, Object> packageJson = json();
        packageJson.put("sysml_text", "package " + STAGE + " { package Packages { package environment; } }");
        packageJson.put("groups", List.of(Map.of("source_namespace", STAGE + "::Packages", "target_element_id", "models-id",
                "target_qualified_name", "models", "declarations", List.of(Map.of("name", "environment", "kind", "package")))));
        check(!CatalogAdditionPlan.fromJson(packageJson).groups().get(0).features(), "Nested package additions survive the versioned plan schema");
        rejected(() -> group(List.of(namespace, action)), "cannot mix definitions and feature usages");
        rejected(() -> group(List.of(action, frame)), "cannot mix definitions and feature usages");
        rejected(() -> group(List.of(reference, namespace)), "cannot mix definitions and feature usages");
        rejected(() -> group(List.of(action, action)), "Duplicate new declaration");
        rejected(() -> group(List.of(frame, attribute)), "cannot mix definitions and feature usages");
        rejected(() -> group(List.of(reference, source)), "cannot mix definitions and feature usages");
        rejected(() -> group(List.of(attribute, new CatalogAdditionPlan.Declaration("outputPath", "reference"))), "Duplicate new declaration");
        rejected(() -> new CatalogAdditionPlan.Declaration("Added", "port"), "Only item/part");
        rejected(() -> new CatalogAdditionPlan.Declaration("Existing::Added", "part"), "simple SysML identifier");
        rejected(() -> group(List.of()), "Every group");
        rejected(() -> group(List.of(frame, frame)), "Duplicate new declaration");
        rejected(() -> new CatalogAdditionPlan("Empty", STAGE, " ", List.of(copied)), "Native SysML text");
        rejected(() -> new CatalogAdditionPlan("Empty", STAGE, TEXT, List.of()), "At least one");
        rejected(() -> new CatalogAdditionPlan("Bad stage", "Root::Existing", TEXT, List.of(copied)), "simple SysML identifier");
        rejected(() -> new CatalogAdditionPlan("Duplicate group", STAGE, TEXT, List.of(copied, copied)), "occur once");
        CatalogAdditionPlan.Group outside = new CatalogAdditionPlan.Group("ExistingRoot::'API Contracts'", "target-id", TARGET, List.of(frame));
        rejected(() -> new CatalogAdditionPlan("Outside staging", STAGE, TEXT, List.of(outside)), "inside the unique staging");
        rejected(() -> new CatalogAdditionPlan.Group(SOURCE, " target-id", TARGET, List.of(frame)), "unpadded");
        check(new CatalogAdditionPlan.Group(SOURCE, "target-id", "GlueCore", List.of(source))
                .targetQualifiedName().equals("GlueCore"), "An existing root package is a valid target namespace");
        rejected(() -> new CatalogAdditionPlan.Group(SOURCE, "target-id", "Bad root", List.of(frame)), "simple root identifier");
        rejected(() -> new CatalogAdditionPlan.Group("Source", "target-id", TARGET, List.of(frame)), "Fully qualified");

        Map<String, Object> wrong = json(); wrong.put("schema", "other");
        rejected(() -> CatalogAdditionPlan.fromJson(wrong), "Expected update schema");
        Map<String, Object> unknown = json(); unknown.put("replace_existing", true);
        rejected(() -> CatalogAdditionPlan.fromJson(unknown), "Unknown catalog-addition field");
        Map<String, Object> unknownGroup = json();
        Map<String, Object> row = Json.object(Json.array(unknownGroup.get("groups")).get(0));
        row.put("merge", true); unknownGroup.put("groups", List.of(row));
        rejected(() -> CatalogAdditionPlan.fromJson(unknownGroup), "Unknown catalog-addition field");
        Map<String, Object> unknownDeclaration = json();
        Map<String, Object> group = Json.object(Json.array(unknownDeclaration.get("groups")).get(0));
        group.put("declarations", List.of(Map.of("name", "AddedFrame", "kind", "item", "overwrite", true)));
        unknownDeclaration.put("groups", List.of(group));
        rejected(() -> CatalogAdditionPlan.fromJson(unknownDeclaration), "Unknown catalog-addition field");
        System.out.println("CatalogAdditionPlanTest: " + checks + " checks passed");
    }
}
