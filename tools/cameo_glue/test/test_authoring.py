"""Binding authoring checks; this utility does not evaluate or rewrite SysML."""

import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from glue_cameo.authoring import check_manifest, generate_manifest
from glue_cameo.audit import resolve_definition_bindings


class CatalogAuthoringTests(unittest.TestCase):
    def setUp(self):
        self.authored = json.loads((ROOT / "bindings" / "glue-core-authored.json").read_text())
        self.catalog = json.loads((ROOT / "test" / "fixtures" / "native-catalog.json").read_text())
        self.catalog["core_version"] = "2026.11.1"
        self.source = ROOT / "library" / "GlueCore.sysml"

    def test_generates_native_contract_observations_from_explicit_mapping(self):
        manifest, report = generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.assertTrue(report["valid"], report)
        self.assertTrue(report["candidate_only"])
        self.assertFalse(report["baseline_adopted"])
        self.assertEqual(report["instance_exports_verified"], 0)
        system = next(entry for entry in manifest["definitions"] if entry["native_type"] == "glue::System")
        self.assertEqual(system["inputs"]["rate"]["contract"]["current_value"], "1.00000")
        self.assertEqual(system["inputs"]["rate"]["units"], "Hz")
        clock = next(entry for entry in manifest["definitions"] if entry["native_type"] == "glue::Clock")
        self.assertTrue(set(clock["inputs"]).isdisjoint({"rate", "tstart", "tstop"}))
        self.assertTrue(check_manifest(self.authored, manifest, self.catalog, source_file=self.source)["valid"])

    def test_regeneration_preserves_explicit_display_contract_without_a_native_schema(self):
        adaptive = json.loads((ROOT / "bindings" / "adaptive-optics-study-authored.json").read_text())
        display = [copy.deepcopy(row) for row in adaptive["binding"]["definitions"]
                   if row["role"] == "display-interface"]
        self.authored["binding"] = copy.deepcopy(adaptive["binding"])
        self.authored["binding"]["definitions"] = display
        self.authored["binding"]["dependencies"] = []
        manifest, report = generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.assertTrue(report["valid"], report["issues"])
        self.assertEqual(manifest["definitions"], display)
        self.assertEqual({row["contract_status"] for row in report["definitions"]}, {"display-contract"})

    def test_default_change_requires_saved_manifest_review(self):
        manifest, _ = generate_manifest(self.authored, self.catalog, source_file=self.source)
        system = next(entry for entry in self.catalog["catalog"]["models"] if entry["type_name"] == "glue::System")
        next(entry for entry in system["inputs"] if entry["path"] == "rate")["current_value"] = "2.00000"
        before = copy.deepcopy(manifest)
        report = check_manifest(self.authored, manifest, self.catalog, source_file=self.source)
        self.assertFalse(report["valid"])
        self.assertIn("saved_manifest_differs", {entry["code"] for entry in report["issues"]})
        self.assertEqual(manifest, before)

    def test_preserves_distinct_subclass_constructor_defaults(self):
        system = next(entry for entry in self.catalog["catalog"]["models"] if entry["type_name"] == "glue::System")
        next(entry for entry in system["inputs"] if entry["path"] == "tstop")["current_value"] = "3.00000"
        manifest, report = generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.assertTrue(report["valid"], report)
        definition = next(entry for entry in manifest["definitions"] if entry["native_type"] == "glue::System")
        self.assertEqual(definition["inputs"]["tstop"]["contract"]["current_value"], "3.00000")

    def test_clock_timing_is_owned_by_system_and_not_exposed_as_clock_inputs(self):
        definitions = {row["sysml_type"]: row for row in self.authored["binding"]["definitions"]}
        clock = definitions["GlueCore::Clock"]
        system = definitions["GlueCore::System"]
        self.assertEqual(clock["absent_inputs"], ["rate", "tstart", "tstop"])
        clock_inputs = resolve_definition_bindings(clock, definitions, "inputs")
        system_inputs = resolve_definition_bindings(system, definitions, "inputs")
        self.assertTrue(set(clock_inputs).isdisjoint({"rate", "tstart", "tstop"}))
        self.assertTrue({"rate", "tstart", "tstop"}.issubset(system_inputs))
        clock_body = self.source.read_text().split("part def Clock ", 1)[1].split("\n    }", 1)[0]
        self.assertNotIn("attribute rate", clock_body)
        self.assertNotIn("attribute tstart", clock_body)
        self.assertNotIn("attribute tstop", clock_body)
        proof = (ROOT / "library/PowerVerification.sysml").read_text()
        self.assertIn("part :>> systems[1]", proof)
        self.assertNotIn("part clock", proof)

    def test_removed_inherited_input_does_not_reappear_during_authoring(self):
        # Controlled schema drift fixture: this subclass deliberately unregisters
        # one TemporalObject input while preserving its required clock reference.
        system = next(entry for entry in self.catalog["catalog"]["models"] if entry["type_name"] == "glue::System")
        system["inputs"] = [entry for entry in system["inputs"] if entry["path"] != "tstop"]
        authored = next(entry for entry in self.authored["binding"]["definitions"]
                        if entry["native_type"] == "glue::System")
        authored["absent_inputs"] = ["tstop"]
        manifest, report = generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.assertTrue(report["valid"], report)
        definition = next(entry for entry in manifest["definitions"] if entry["native_type"] == "glue::System")
        self.assertNotIn("tstop", definition["inputs"])
        self.assertIn("rate", definition["inputs"])
        self.assertIn("clock", definition["references"])

    def test_binding_exclusions_use_native_paths_and_preserve_other_required_references(self):
        base = {"sysml_type": "Fixture::Base", "native_type": "FixtureBase",
                "inputs": {"friendlyPitch": {"path": "geometry.pitch"}, "other": {"path": "other"}},
                "references": {"friendlyResource": {"name": "nativeResource", "many": False},
                               "requiredSource": {"name": "source", "many": False,
                                                  "contract": {"required": True}}}}
        derived = {"sysml_type": "Fixture::Derived", "native_type": "FixtureDerived",
                   "semantic_bases": ["Fixture::Base"],
                   "inputs": {}, "references": {}, "absent_inputs": ["geometry.pitch"],
                   "excluded_references": {"nativeResource": "Owned by the new physical resource."}}
        definitions = {entry["sysml_type"]: entry for entry in (base, derived)}
        self.assertEqual(set(resolve_definition_bindings(derived, definitions, "inputs")), {"other"})
        references = resolve_definition_bindings(derived, definitions, "references")
        self.assertEqual(set(references), {"requiredSource"})
        self.assertTrue(references["requiredSource"]["contract"]["required"])
        derived["absent_inputs"] = []
        derived["excluded_inputs"] = {"geometry.pitch": "Read from its physical owner."}
        self.assertEqual(set(resolve_definition_bindings(derived, definitions, "inputs")), {"other"})
        # A later explicit replacement binding is allowed, as in Java's mapper.
        replacement = {"sysml_type": "Fixture::Replacement", "native_type": "FixtureReplacement",
                       "semantic_bases": ["Fixture::Derived"],
                       "inputs": {"friendlyPitch": {"path": "newPitch"}}, "references": {}}
        definitions[replacement["sysml_type"]] = replacement
        self.assertEqual(resolve_definition_bindings(replacement, definitions, "inputs")["friendlyPitch"],
                         {"path": "newPitch"})

    def test_rejects_stale_source_and_unresolved_mappings(self):
        self.authored["source_model"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.authored["unresolved_types"] = [{"sysml_type": "New::Unmapped", "reason": "Needs authored contract."}]
        with self.assertRaisesRegex(ValueError, "Unmapped"):
            generate_manifest(self.authored, self.catalog, source_file=self.source)

    def test_requires_native_version_and_available_schema(self):
        del self.catalog["core_version"]
        with self.assertRaisesRegex(ValueError, "exact authored Core"):
            generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.catalog["core_version"] = "2026.11.1"
        self.catalog["catalog"]["models"] = []
        with self.assertRaisesRegex(ValueError, "schema is unavailable"):
            generate_manifest(self.authored, self.catalog, source_file=self.source)

    def test_factory_base_graph_is_not_required_for_mapping_authoring(self):
        for schema in self.catalog["catalog"]["models"]:
            schema.pop("bases", None)
        manifest, report = generate_manifest(self.authored, self.catalog, source_file=self.source)
        self.assertTrue(report["valid"], report["issues"])
        self.assertTrue(manifest["definitions"])

    def test_canonical_study_matches_provenance_and_keeps_three_layouts(self):
        source = ROOT / "library" / "AdaptiveOpticsStudy.sysml"
        provenance = json.loads(source.with_suffix(".provenance.json").read_text())
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),
                         provenance["source_candidate"]["sha256"])
        text = source.read_text()
        for name in ("'MCAO Testbed'", "'SCAO Testbed'", "'Uncorrected Testbed'",
                     "'MCAO Overview'", "'SCAO Overview'", "'UNCORRECTED Overview'"):
            self.assertIn(name, text)
        self.assertFalse(provenance["saved_native_source_verified"])
        self.assertIn("import GlueCore", text)


if __name__ == "__main__":
    unittest.main()
