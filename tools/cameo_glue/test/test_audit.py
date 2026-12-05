"""Controlled contract regressions; fixtures are not native execution evidence."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from glue_cameo.audit import audit_libraries, resolve_definition_bindings, validate_manifest


class ContractAuditTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / "bindings" / "glue-core.json").read_text())
        self.catalog = json.loads((ROOT / "test" / "fixtures" / "native-catalog.json").read_text())
        self.snapshot = {
            "schema": "glue-cameo-semantic-snapshot-v1",
            "libraries": [{
                "library_id": self.manifest["library_id"], "version": self.manifest["version"],
                "element_id": "test-library", "classification": "glue",
                "definitions": [{
                    "sysml_type": definition["sysml_type"], "element_id": f"element-{index}",
                    "bases": definition.get("semantic_bases", []),
                    "features": list(definition["inputs"]) + list(definition["references"])
                        + ([definition["children"]] if "children" in definition else []),
                    "used_in_composition": False,
                } for index, definition in enumerate(self.manifest["definitions"])],
            }, {
                "library_id": "standard.scalar-values", "version": "pinned-standard",
                "element_id": "standard-root", "classification": "non-glue", "definitions": [],
            }],
        }

    def audit(self, **changes):
        return audit_libraries([self.manifest], self.catalog, snapshot=self.snapshot,
                               core_contract_version="2026.11.1", **changes)

    def codes(self, report):
        return {entry["code"] for entry in report["issues"]}

    def native_schema(self, name):
        return next(entry for entry in self.catalog["catalog"]["models"] if entry["type_name"] == name)

    def test_positive_audit_keeps_contract_separate_from_instance_proof(self):
        report = self.audit(baseline_catalog=copy.deepcopy(self.catalog))
        self.assertTrue(report["valid"], report["issues"])
        self.assertEqual(report["instance_exports_verified"], 0)
        self.assertTrue(all(entry["instance_status"] == "unverified" for entry in report["definitions"]))
        statuses = {entry["sysml_type"]: entry["contract_status"] for entry in report["definitions"]}
        self.assertEqual(statuses["GlueCore::IClock"], "declared-api")
        self.assertEqual(statuses["GlueCore::ObjectContainer"], "declared-mixin")
        self.assertEqual(report["libraries"][-1]["status"], "not-applicable")

    def test_detects_removed_native_type_without_abstract_instantiation(self):
        catalog = self.catalog["catalog"]
        catalog["model_types"].remove("glue::Clock")
        report = self.audit()
        self.assertFalse(report["valid"])
        self.assertIn("native_type_unavailable", self.codes(report))

    def test_uses_native_runtime_version_and_rejects_override_mismatch(self):
        self.catalog["core_version"] = "2026.11.1"
        report = audit_libraries([self.manifest], self.catalog, snapshot=self.snapshot)
        self.assertTrue(report["valid"], report["issues"])
        self.assertTrue(report["runtime_version_verified"])
        self.assertEqual(report["runtime_version_source"], "native-catalog")
        report = audit_libraries([self.manifest], self.catalog, core_contract_version="2099.1.0")
        self.assertFalse(report["valid"])
        self.assertIn("runtime_version_override_mismatch", self.codes(report))

    def test_does_not_present_caller_version_assertion_as_runtime_evidence(self):
        report = self.audit()
        self.assertFalse(report["runtime_version_verified"])
        self.assertEqual(report["runtime_version_source"], "caller-declared")
        self.assertIn("runtime_version_unverified", self.codes(report))

    def test_detects_missing_required_input_and_reference_collection_shape(self):
        self.native_schema("glue::System")["inputs"].append({"path": "new_required", "required": True})
        self.native_schema("glue::System")["references"][0]["is_collection"] = True
        report = self.audit()
        self.assertIn("required_member_unmapped", self.codes(report))
        self.assertIn("native_reference_multiplicity_changed", self.codes(report))

    def test_detects_default_and_units_drift_against_reviewed_baseline(self):
        baseline = copy.deepcopy(self.catalog)
        rate = next(entry for entry in self.native_schema("glue::System")["inputs"] if entry["path"] == "rate")
        rate["current_value"] = "2.00000"
        rate["unit_family"] = "Distance"
        rate["io_units"] = "m"
        rate["available_units"] = ["m"]
        report = self.audit(baseline_catalog=baseline)
        self.assertFalse(report["valid"])
        self.assertIn("native_default_changed", self.codes(report))
        self.assertIn("native_units_incompatible", self.codes(report))
        self.assertIn("native_contract_changed", self.codes(report))

    def test_detects_missing_schema_instead_of_claiming_an_abstract_type(self):
        self.catalog["catalog"]["models"] = [entry for entry in self.catalog["catalog"]["models"]
                                                if entry["type_name"] != "glue::Clock"]
        report = self.audit()
        self.assertFalse(report["valid"])
        self.assertIn("native_schema_unavailable", self.codes(report))

    def test_detects_semantic_drift_and_retains_persistent_element_id(self):
        definition = next(entry for entry in self.snapshot["libraries"][0]["definitions"]
                          if entry["sysml_type"] == "GlueCore::Clock")
        definition["features"].remove("utcRefTime")
        report = self.audit()
        issue = next(entry for entry in report["issues"] if entry["code"] == "semantic_features_missing")
        self.assertEqual(issue["element_id"], definition["element_id"])
        self.assertEqual(issue["native_type"], "glue::Clock")

    def test_import_inventory_does_not_silently_skip_unmapped_libraries(self):
        self.snapshot["libraries"].append({"library_id": "new-domain", "version": "1",
                                           "classification": "unmapped", "element_id": "missing-mapping", "definitions": []})
        report = self.audit()
        self.assertFalse(report["valid"])
        self.assertIn("library_unmapped", self.codes(report))
        self.assertEqual(len(report["libraries"]), 3)

    def display_interface(self):
        return {
            "sysml_type": "GlueCore::DiagramLink", "native_type": None, "role": "display-interface",
            "library": "", "constructible": False, "inputs": {}, "references": {},
            "semantic_bases": ["Interfaces::BinaryInterface"],
            "non_native_features": {
                name: {"role": "display-port", "reason": "Diagram endpoint; native references supply the wiring."}
                for name in ("sending", "receiving")
            },
        }

    def add_display_interface(self):
        definition = self.display_interface()
        self.manifest["definitions"].append(definition)
        semantic = {"sysml_type": definition["sysml_type"], "element_id": "display-link",
                    "bases": definition["semantic_bases"], "features": ["sending", "receiving"],
                    "used_in_composition": False}
        self.snapshot["libraries"][0]["definitions"].append(semantic)
        return semantic

    def test_explicit_display_interface_has_no_native_factory_contract(self):
        self.add_display_interface()
        report = self.audit()
        self.assertTrue(report["valid"], report["issues"])
        row = next(row for row in report["definitions"] if row["sysml_type"] == "GlueCore::DiagramLink")
        self.assertEqual(row["contract_status"], "display-contract")
        self.assertIsNone(row["native_type"])
        self.assertEqual(row["instance_status"], "unverified")

    def test_display_interface_rejects_native_configuration_and_missing_endpoint_reasons(self):
        changes = [
            {"native_type": "glue::Object"}, {"constructible": True}, {"library": "Optics"},
            {"inputs": {"order": {"path": "order"}}},
            {"references": {"field": {"name": "field", "many": False}}},
            {"children": "*"}, {"execution_role": "executor"}, {"semantic_bases": []},
            {"source_contract": {"header": "invented.hpp", "sha256": "0" * 64, "public_bases": []}},
            {"non_native_features": {"sending": {"role": "display-port", "reason": ""},
                                     "receiving": {"role": "display-port", "reason": "A receiver."}}},
        ]
        for change in changes:
            with self.subTest(change=change):
                definition = self.display_interface()
                definition.update(change)
                self.manifest["definitions"].append(definition)
                with self.assertRaises(ValueError):
                    validate_manifest(self.manifest)
                self.manifest["definitions"].pop()

    def test_display_interface_semantic_drift_is_still_checked(self):
        semantic = self.add_display_interface()
        semantic["features"].remove("receiving")
        semantic["bases"] = []
        report = self.audit()
        self.assertFalse(report["valid"])
        self.assertIn("semantic_features_missing", self.codes(report))
        self.assertIn("semantic_display_interface_changed", self.codes(report))

    def test_explicit_display_binding_does_not_exclude_unknown_interfaces_or_native_parts(self):
        self.add_display_interface()
        self.snapshot["libraries"].append({
            "library_id": "unknown-user-interfaces", "version": "1", "classification": "unmapped",
            "element_id": "user-interface-root", "definitions": [{
                "sysml_type": "User::NewLink", "bases": ["Interfaces::BinaryInterface"],
                "features": ["sending", "receiving"], "used_in_composition": False,
            }],
        })
        self.snapshot["libraries"][0]["definitions"].append({
            "sysml_type": "GlueCore::UnknownNativePart", "element_id": "unknown-native",
            "bases": ["GlueCore::Object"], "features": [], "used_in_composition": True,
        })
        report = self.audit()
        self.assertFalse(report["valid"])
        self.assertIn("library_unmapped", self.codes(report))
        self.assertIn("semantic_definition_unmapped", self.codes(report))

    def unused_manifest(self):
        return {
            "schema": "glue-cameo-library-v1", "library_id": "configured-unused", "version": "2026.11.1",
            "core_contract_version": "2026.11.1", "sysml_root": "UnusedOptics",
            "definitions": [{"sysml_type": "UnusedOptics::Lens", "native_type": "UnavailableNativeLens",
                             "role": "model", "library": "UnusedNativeLibrary", "inputs": {}, "references": {}}],
        }

    def audit_with_unused_manifest(self, manifest=None, *, snapshot=True):
        return audit_libraries([self.manifest, manifest or self.unused_manifest()], self.catalog,
                               snapshot=self.snapshot if snapshot else None, core_contract_version="2026.11.1")

    def test_preseed_only_library_is_reported_outside_snapshot_scope(self):
        self.snapshot["libraries"].append({
            "library_id": "configured-unused", "version": "2026.11.1", "classification": "glue",
            "version_source": "binding-manifest", "element_id": "", "definitions": [],
        })
        report = self.audit_with_unused_manifest()
        self.assertTrue(report["valid"], report["issues"])
        unused = next(row for row in report["libraries"] if row["library_id"] == "configured-unused")
        self.assertEqual(unused["status"], "not-in-snapshot-scope")
        self.assertEqual(unused["semantic_status"], "not-audited")
        self.assertEqual(unused["definitions"], 1)

    def test_absent_required_dependency_remains_an_audit_failure(self):
        self.manifest["dependencies"] = [{"library_id": "configured-unused", "version": "2026.11.1"}]
        self.snapshot["libraries"].append({
            "library_id": "configured-unused", "version": "2026.11.1", "classification": "glue",
            "version_source": "binding-manifest", "element_id": "", "definitions": [],
        })
        report = self.audit_with_unused_manifest()
        self.assertFalse(report["valid"])
        self.assertIn("semantic_library_missing", self.codes(report))
        self.assertIn("semantic_definition_missing", self.codes(report))
        self.assertIn("native_type_unavailable", self.codes(report))
        self.assertFalse(any(row["status"] == "not-in-snapshot-scope" for row in report["libraries"]))

    def test_partially_present_library_still_checks_every_mapped_definition(self):
        self.snapshot["libraries"][0]["definitions"] = [
            row for row in self.snapshot["libraries"][0]["definitions"]
            if row["sysml_type"] != "GlueCore::Clock"]
        report = self.audit_with_unused_manifest()
        self.assertFalse(report["valid"])
        issue = next(row for row in report["issues"] if row["code"] == "semantic_definition_missing")
        self.assertEqual(issue["sysml_type"], "GlueCore::Clock")

    def test_used_instance_type_keeps_an_absent_library_in_scope(self):
        self.snapshot["instances"] = [{"id": "selected-lens", "types": ["UnusedOptics::Lens"]}]
        report = self.audit_with_unused_manifest()
        self.assertFalse(report["valid"])
        self.assertIn("semantic_library_missing", self.codes(report))
        self.assertIn("native_type_unavailable", self.codes(report))

    def test_loaded_library_identity_keeps_empty_definitions_in_scope(self):
        self.snapshot["libraries"].append({
            "library_id": "configured-unused", "version": "2026.11.1", "classification": "glue",
            "element_id": "real-empty-package", "definitions": [],
        })
        report = self.audit_with_unused_manifest()
        self.assertFalse(report["valid"])
        self.assertIn("semantic_definition_missing", self.codes(report))

    def test_project_scope_does_not_skip_manifest_validation_or_native_only_checks(self):
        invalid = self.unused_manifest()
        invalid["unsupported_mapping_option"] = "not ignored"
        with self.assertRaises(ValueError):
            self.audit_with_unused_manifest(invalid)
        native_only = self.audit_with_unused_manifest(snapshot=False)
        self.assertFalse(native_only["valid"])
        self.assertIn("native_type_unavailable", self.codes(native_only))
        self.assertFalse(any(row["status"] == "not-in-snapshot-scope" for row in native_only["libraries"]))

    def test_rejects_unknown_mapping_versions_and_keys(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["schema"] = "glue-cameo-library-v2"
        with self.assertRaises(ValueError):
            validate_manifest(manifest)
        manifest = copy.deepcopy(self.manifest)
        manifest["definitions"][0]["inputs"]["initOrder"]["unsupported_transform"] = "guess"
        with self.assertRaises(ValueError):
            validate_manifest(manifest)
        for filename in ("glue-core.json", "glue-models-power-example.json"):
            validate_manifest(json.loads((ROOT / "bindings" / filename).read_text()))

    def test_source_declares_explicit_native_input_removal(self):
        power = json.loads((ROOT / "bindings" / "glue-models-power-example.json").read_text())
        current_load = next(entry for entry in power["definitions"]
                            if entry["native_type"] == "glue::models::power::ConstantCurrentLoad")
        self.assertEqual(current_load["absent_inputs"], ["power"])
        self.assertNotIn("power", current_load["inputs"])
        self.assertIn("unregisters", current_load["excluded_inputs"]["power"])

    def test_power_example_optional_inputs_remain_distinct_from_required_references(self):
        power = json.loads((ROOT / "bindings" / "glue-models-power-example.json").read_text())
        rows = {entry["native_type"]: entry for entry in power["definitions"]}
        battery = rows["glue::models::power::Battery"]
        load = rows["glue::models::power::ConstantCurrentLoad"]
        # Pinned Models RegisterIO uses optional InputOptions for these values;
        # the explicit verification instance still supplies all five of them.
        for name in ("capacity", "soc", "voltage", "minSoC"):
            self.assertFalse(battery["inputs"][name]["contract"]["required"])
        self.assertFalse(load["inputs"]["current"]["contract"]["required"])
        self.assertTrue(battery["references"]["loads"]["contract"]["required"])
        self.assertTrue(load["references"]["battery"]["contract"]["required"])

    def test_executor_exposes_configured_run_and_logging_settings(self):
        executor = next(entry for entry in self.manifest["definitions"] if entry["native_type"] == "glue::Executor")
        for name, kind in {"threaded": "boolean", "enableOutput": "boolean", "clevel": "choice", "flevel": "choice"}.items():
            self.assertEqual(executor["inputs"][name]["path"], name)
            self.assertEqual(executor["inputs"][name]["contract"]["value_kind"], kind)
            self.assertNotIn(name, executor.get("excluded_inputs", {}))

    def test_core_catalog_maps_all_constructible_types_and_registered_inputs(self):
        definitions = {row["sysml_type"]: row for row in self.manifest["definitions"]}
        native = {row["type_name"]: row for row in self.catalog["catalog"]["models"]
                  if row["is_registered"] and row["is_constructible"]}
        mapped = {row["native_type"]: row for row in definitions.values() if row["role"] == "model"}
        self.assertEqual(set(mapped), set(native))
        for name, row in mapped.items():
            with self.subTest(native_type=name):
                self.assertFalse(row.get("excluded_inputs"))
                self.assertFalse(row.get("excluded_references"))
                inputs = resolve_definition_bindings(row, definitions, "inputs")
                references = resolve_definition_bindings(row, definitions, "references")
                self.assertEqual({entry["path"] for entry in inputs.values()},
                                 {entry["path"] for entry in native[name]["inputs"]})
                self.assertEqual({entry["name"] for entry in references.values()},
                                 {entry["path"] for entry in native[name]["references"]})

    def test_realtime_clock_and_logger_retain_their_actual_native_bases(self):
        definitions = {row["sysml_type"]: row for row in self.manifest["definitions"]}
        realtime = definitions["GlueCore::RTClock"]
        logger = definitions["GlueCore::ModelLogger"]
        self.assertEqual(realtime["semantic_bases"], ["GlueCore::Clock"])
        self.assertEqual(logger["semantic_bases"], ["GlueCore::OrderObject"])
        self.assertEqual(realtime["inputs"]["realtimerates"]["units"], "Hz")
        self.assertEqual(realtime["inputs"]["realtimerates"]["contract"]["container_kind"], "sequence")
        self.assertEqual(realtime["inputs"]["processingdelay"]["units"], "ns")
        self.assertTrue(set(resolve_definition_bindings(realtime, definitions, "inputs"))
                        .isdisjoint({"rate", "tstart", "tstop"}))
        for name in ("tstart", "tstop", "threadSynchronized", "threadSyncRate", "realtimeLogging", "logfilename"):
            self.assertIn(name, definitions["GlueCore::Executor"]["inputs"])

    def test_raw_apis_and_mixins_do_not_require_a_native_registration_graph(self):
        native = self.catalog["catalog"]
        self.assertNotIn("glue::IClock", native["model_types"])
        self.assertNotIn("glue::ObjectContainer", native["model_types"])
        self.assertNotIn("inheritance_types", native)
        self.assertNotIn("inheritance_edges", native)
        report = self.audit()
        self.assertTrue(report["valid"], report["issues"])
        statuses = {row["sysml_type"]: row["contract_status"] for row in report["definitions"]}
        self.assertEqual(statuses["GlueCore::IClock"], "declared-api")
        self.assertEqual(statuses["GlueCore::ObjectContainer"], "declared-mixin")

    def test_reference_mapping_drift_uses_factory_schema_not_api_compatibility_graph(self):
        self.native_schema("glue::System")["references"][0]["target_type"] = "ChangedNativeClockApi"
        report = self.audit()
        self.assertFalse(report["valid"])
        self.assertIn("native_contract_changed", self.codes(report))

    def test_api_mapping_features_still_require_the_declared_cameo_feature(self):
        definition = next(row for row in self.manifest["definitions"] if row["role"] == "api")
        definition["non_native_features"] = {"newDeclaredMethod": {
            "role": "api-signature", "reason": "Explicit documented API declaration."}}
        report = self.audit()
        self.assertIn("semantic_features_missing", self.codes(report))

    def add_transparent_assembly(self):
        definition = {
            "sysml_type": "GlueCore::OpticalTrain", "native_type": None,
            "role": "transparent-assembly", "library": "", "inputs": {}, "references": {},
            "children": "*", "non_native_features": {
                "purpose": {"role": "assembly-setting", "reason": "Declared assembly metadata."}},
        }
        semantic = {
            "sysml_type": definition["sysml_type"], "element_id": "assembly-id",
            "bases": [], "features": ["purpose", "lens"], "used_in_composition": False,
        }
        self.manifest["definitions"].append(definition)
        self.snapshot["libraries"][0]["definitions"].append(semantic)
        return definition, semantic

    def test_transparent_assembly_wildcard_does_not_require_a_literal_star_feature(self):
        self.add_transparent_assembly()
        report = self.audit()
        self.assertTrue(report["valid"], report["issues"])
        self.assertNotIn("semantic_features_missing", self.codes(report))

    def test_transparent_wildcard_keeps_named_features_and_child_slots_required(self):
        definition, semantic = self.add_transparent_assembly()
        semantic["features"].remove("purpose")
        report = self.audit()
        issue = next(row for row in report["issues"] if row["code"] == "semantic_features_missing")
        self.assertEqual(set(issue["expected"]) - set(issue["actual"]), {"purpose"})
        self.assertEqual(issue["element_id"], "assembly-id")

        semantic["features"].append("purpose")
        definition["children"] = "components"
        report = self.audit()
        issue = next(row for row in report["issues"] if row["code"] == "semantic_features_missing")
        self.assertEqual(set(issue["expected"]) - set(issue["actual"]), {"components"})

    def test_headless_cli_uses_same_engine_and_emits_structured_report(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            snapshot = directory / "snapshot.json"
            snapshot.write_text(json.dumps(self.snapshot))
            report = directory / "report.json"
            command = [sys.executable, str(ROOT / "python" / "glue_cameo" / "audit.py"),
                       "--manifest", str(ROOT / "bindings" / "glue-core.json"),
                       "--catalog", str(ROOT / "test" / "fixtures" / "native-catalog.json"),
                       "--snapshot", str(snapshot), "--core-contract-version", "2026.11.1", "--report", str(report)]
            result = subprocess.run(command, check=True, text=True, capture_output=True, timeout=10)
            self.assertEqual(json.loads(result.stdout), json.loads(report.read_text()))

    def test_external_input_contract_is_explicit_and_resource_only(self):
        resource = {
            "sysml_type": "GlueCore::JsonResource", "native_type": None, "role": "resource",
            "library": "", "inputs": {}, "references": {},
            "external_inputs": {"format": "json", "uri_feature": "uri", "sha256_feature": "sha256",
                "target_reference": "targetModel", "inputs_feature": "nativeInputNames",
                "values_pointer": "/values", "nonempty_inputs": ["response"]},
        }
        self.manifest["definitions"].append(resource)
        validate_manifest(self.manifest)
        for change in ({"native_type": "glue::Object", "role": "model"},
                       {"children": "objects"}, {"inputs": {"value": {"path": "value"}}}):
            with self.subTest(change=change):
                invalid = copy.deepcopy(self.manifest)
                invalid["definitions"][-1].update(change)
                with self.assertRaisesRegex(ValueError, "external_inputs"):
                    validate_manifest(invalid)
        for change in ({"nonempty_inputs": 2}, {"nonempty_inputs": ["x", "x"]},
                       {"values_pointer": "/bad~2escape"}, {"format": "http"}, {"unknown": "ignored"}):
            with self.subTest(change=change):
                invalid = copy.deepcopy(self.manifest)
                invalid["definitions"][-1]["external_inputs"].update(change)
                with self.assertRaisesRegex(ValueError, "external_inputs"):
                    validate_manifest(invalid)


if __name__ == "__main__":
    unittest.main()
