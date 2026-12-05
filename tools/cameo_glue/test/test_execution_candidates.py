"""Source/capture coverage assertions, never a SysML parser or live API proof."""

import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from glue_cameo.audit import validate_manifest


class ExecutionCandidateTests(unittest.TestCase):
    def setUp(self):
        self.source = ROOT / "library/AdaptiveOpticsStudy.sysml"
        self.provenance = json.loads((ROOT / "library/AdaptiveOpticsStudy.provenance.json").read_text())["execution_fixtures"]

    def test_three_execution_cases_reuse_types_and_have_explicit_native_counts(self):
        text = self.source.read_text()
        self.assertEqual(text.count(" : GlueCore::Executor[1]"), 3)
        self.assertEqual(text.count(" : GlueCore::System[1]"), 3)
        self.assertEqual(text.count("part ConfiguredBench : ConfigurationAssembly[1]"), 3)
        self.assertIn("package Configurations {", text)
        self.assertNotIn("part def PhysicalCamera", text)
        cases = {case["case"]: case for case in self.provenance["cases"]}
        self.assertEqual({name: case["native_counts"]["objects"] for name, case in cases.items()},
                         {"mcao": 216, "scao": 136, "uncorrected": 73})
        self.assertTrue(all(case["configured_attributes"] > 900 for case in cases.values()))
        self.assertFalse(self.provenance["live_cameo_verified"])
        self.assertFalse(self.provenance["native_export_verified"])
        self.assertFalse(self.provenance["physics_parity_verified"])

    def test_provenance_preserves_source_and_records_declared_resources(self):
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),
                         self.provenance["source_candidate"]["sha256"])
        self.assertEqual(len(self.provenance["original_design_export_sha256"]), 64)
        self.assertTrue(self.provenance["original_design_export_is_historical"])
        for case in self.provenance["cases"]:
            self.assertEqual(case["unresolved_required_references"], [{"native_id": "object:Bench", "reference_path": "clock"}])
            self.assertIn("Core prepares", case["default_clock_policy"])
            self.assertTrue(case["value_precision"])
            self.assertTrue(case["native_xml_value_capture_complete"])
            self.assertTrue(case["source_template"]["sha256"])
            self.assertTrue(all(len(asset["sha256"]) == 64 and asset["source_path"] for asset in case["assets"]))

    def test_instance_package_only_declares_imported_library_dependencies(self):
        manifest = json.loads((ROOT / "bindings/adaptive-optics-study.json").read_text())
        validate_manifest(manifest)
        self.assertEqual(len(manifest["definitions"]), 25)
        self.assertTrue(all(row["native_type"] is None for row in manifest["definitions"]))
        self.assertEqual({row["library_id"] for row in manifest["dependencies"]},
                         {"org.radiance.glue.core", "org.radiance.glue.optics"})

    def test_splitter_port_redefinitions_quote_the_sysml_keyword(self):
        text = self.source.read_text().split("    package Configurations {", 1)[1]
        self.assertNotIn(':>> port =', text)
        self.assertEqual(text.count(':>> \'port\' = "reflected";'), 3)
        self.assertEqual(text.count(':>> \'port\' = "transmitted";'), 3)

    def test_validation_fixture_seeds_are_deterministic_exact_int31_values(self):
        policy = self.provenance["validation_fixture_seeds"]
        maximum = 2**31 - 1
        self.assertTrue(policy["enabled"])
        self.assertEqual(policy["assignments"], 105)
        self.assertEqual(policy["changed_assignments"], 102)
        self.assertEqual(policy["preserved_assignments"], 3)
        self.assertEqual(policy["mapping_collision_count"], 0)
        self.assertEqual(policy["production_changes"], 0)
        self.assertEqual(policy["native_type_changes"], 0)
        self.assertEqual(policy["physics_parameter_changes"], 0)
        mapping = policy["seed_mapping"]
        self.assertEqual(len(mapping), policy["unique_source_values"])
        self.assertEqual(len({row["fixture_decimal"] for row in mapping}), len(mapping))
        for row in mapping:
            original = int(row["source_decimal"])
            expected = original if original <= maximum else (
                int.from_bytes(hashlib.sha256((policy["algorithm"]["domain"]
                                              + row["source_decimal"]).encode()).digest(), "big")
                % maximum + 1)
            self.assertEqual(int(row["fixture_decimal"]), expected)
        text = self.source.read_text()
        seeds = re.findall(r"^\s*:>> (?:seed|fixedPatternSeed) = ([0-9]+);", text, re.M)
        self.assertEqual(len(seeds), policy["assignments"])
        self.assertTrue(set(seeds) <= {row["fixture_decimal"] for row in mapping})
        literals = re.findall(r"^\s*:>> (?:'[^']+'|[A-Za-z_]\w*) = (-?[0-9]+);", text, re.M)
        self.assertTrue(all(-2**31 <= int(value) <= maximum for value in literals))

    def test_seed_fixture_changes_preserve_every_other_candidate_value(self):
        text = self.source.read_text()
        masked = re.sub(r"^(\s*:>> (?:seed|fixedPatternSeed) = )[0-9]+(;\s*)$",
                        lambda match: match[1] + "<seed>" + match[2], text, flags=re.M)
        self.assertEqual(hashlib.sha256(masked.encode()).hexdigest(),
                         self.provenance["validation_fixture_seeds"]["canonical_non_seed_sha256"])


if __name__ == "__main__":
    unittest.main()
