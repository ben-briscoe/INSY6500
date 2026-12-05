"""Source catalog coherence checks, not a SysML semantic evaluator/import test."""

import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from glue_cameo.audit import validate_manifest


class AdaptiveOpticsCatalogTests(unittest.TestCase):
    def setUp(self):
        self.authored = json.loads((ROOT / "bindings" / "glue-optics-authored.json").read_text())
        self.manifest = self.authored["binding"]
        self.study = json.loads((ROOT / "bindings" / "adaptive-optics-study.json").read_text())
        wave = [row for row in self.manifest["definitions"]
                if (row["native_type"] or "").startswith(("Optics::", "Api::Optics::"))
                or row["sysml_type"] == "glueoptics::OpticsApi::AlignedThermalMapping"]
        self.definitions = {entry["sysml_type"].split("::")[-1]: entry
                            for entry in [*wave, *self.study["definitions"]]}
        self.candidate = ROOT / "library" / "GlueOptics.sysml"

    def test_all_registered_facades_are_mapped_without_faking_assemblies(self):
        validate_manifest(self.manifest)
        self.assertEqual(sum(entry["role"] == "model" for entry in self.definitions.values()), 68)
        self.assertEqual(len(self.definitions), 142)
        for name in ("OpticalBench", "ConfigurationAssembly", "TurbulenceRegion", "CorrectionOptics"):
            self.assertEqual(self.definitions[name]["role"], "transparent-assembly")
            self.assertIsNone(self.definitions[name]["native_type"])
        self.assertEqual(self.definitions["CalibrationResource"]["role"], "resource")

    def test_three_diagram_interfaces_are_explicit_without_inventing_native_classes(self):
        display = [row for row in self.study["definitions"] if row["role"] == "display-interface"]
        self.assertEqual({row["sysml_type"] for row in display}, {
            "AdaptiveOpticsStudy::'API Contracts'::" + name
            for name in ("ScalarFieldLink", "BeamBundleLink", "CommandBundleLink")
        })
        saved = json.loads((ROOT / "bindings" / "adaptive-optics-study.json").read_text())
        self.assertEqual(display, [row for row in saved["definitions"] if row["role"] == "display-interface"])
        for definition in display:
            self.assertIsNone(definition["native_type"])
            self.assertFalse(definition["constructible"])
            self.assertEqual(definition["semantic_bases"], ["Interfaces::BinaryInterface"])
            self.assertEqual(set(definition["non_native_features"]), {"sending", "receiving"})
            self.assertNotIn("source_contract", definition)

    def test_study_keeps_layouts_separate_from_reusable_library(self):
        source = ROOT / "library" / "AdaptiveOpticsStudy.sysml"
        text = source.read_text()
        for name in ("'MCAO Testbed'", "'SCAO Testbed'", "'Uncorrected Testbed'",
                     "'MCAO Overview'", "'SCAO Overview'", "'UNCORRECTED Overview'"):
            self.assertIn(name, text)
        self.assertIn("package Configurations {", text)
        self.assertTrue(text.startswith("package AdaptiveOpticsStudy {"))
        self.assertNotIn("McaoStudy::", text)
        self.assertNotIn("package 'Optics Components'", text)
        self.assertIn("private import GlueCore::*;", text)
        self.assertEqual(hashlib.sha256(self.candidate.read_bytes()).hexdigest(),
                         self.authored["source_model"]["sha256"])

    def test_reusable_optics_library_owns_its_display_port_types(self):
        # Native bindings do not inventory ports. Check this separate textual
        # dependency so a complete binding audit cannot hide missing port types.
        text = self.candidate.read_text()
        api = text.split("    package OpticsApi {", 1)[1].split("    package Optics {", 1)[0]
        used = set(re.findall(r"^\s*port\s+(?!def\b)\w+\s*:\s*~?(\w+)", text, re.MULTILINE))
        declared = set(re.findall(r"\bport def (\w+)\b", api))
        self.assertTrue(used)
        self.assertFalse(used - declared, "Port types missing from reusable OpticsApi: " + str(used - declared))
        payloads = set(re.findall(r"\bitem def (\w+)\b", api))
        contracts = dict(re.findall(r"port def (\w+)\s*\{\s*out item value\s*:\s*(\w+)\s*;\s*\}", api))
        self.assertFalse(used - contracts.keys(), "A shared port has no publication payload contract")
        for name, payload in contracts.items():
            with self.subTest(port=name):
                self.assertIn(payload, payloads)
        self.assertNotIn("McaoStudy::", text)
        self.assertNotIn("AdaptiveOpticsStudy::", text)
        study = (ROOT / "library" / "AdaptiveOpticsStudy.sysml").read_text()
        study_api = study.split("    package 'API Contracts' {", 1)[1].split("    package 'Simulation Assets' {", 1)[0]
        self.assertIn("private import glueoptics::OpticsApi::*;", study_api)
        study_ports = set(re.findall(r"\bport def (\w+)\b", study))
        self.assertFalse(declared & study_ports, "Study redeclares a reusable port contract")

    def test_thermal_mapping_value_belongs_to_reusable_optics(self):
        text = self.candidate.read_text()
        api = text.split("    package OpticsApi {", 1)[1].split("    package Optics {", 1)[0]
        self.assertIn("part def AlignedThermalMapping :> ThermalDepositMapping", api)
        self.assertNotIn("part def AlignedThermalMapping", (ROOT / "library" / "AdaptiveOpticsStudy.sysml").read_text())
        definition = self.definitions["AlignedThermalMapping"]
        self.assertEqual(definition["sysml_type"], "glueoptics::OpticsApi::AlignedThermalMapping")
        self.assertIsNone(definition["native_type"])
        self.assertFalse(definition.get("constructible", False))
        self.assertEqual(definition["semantic_bases"], ["glueoptics::OpticsApi::ThermalDepositMapping"])
        self.assertFalse(any(row["sysml_type"].endswith("::AlignedThermalMapping")
                             for row in self.study["definitions"]))

    def test_api_definitions_are_separate_from_constructible_native_models(self):
        spectral = self.definitions["SpectralPhysicalCamera"]
        self.assertEqual(spectral["semantic_bases"], ["glueoptics::Optics::PhysicalCamera"])
        self.assertEqual(self.definitions["FieldSource"]["role"], "api")
        self.assertFalse(self.definitions["FieldSource"]["constructible"])
        self.assertEqual(self.definitions["FieldSourceApi"]["native_type"], "Api::Optics::FieldSource")
        self.assertIn("abstract part def FieldSource", self.candidate.read_text())
        self.assertFalse(any("native_registration" in row or "native_bases" in row
                             for row in self.definitions.values()))

    def test_observed_values_and_resource_links_are_not_native_parameters(self):
        count = 0
        for definition in self.definitions.values():
            self.assertFalse(any(name.startswith("observed_") for name in definition["inputs"]))
            count += sum(entry["role"] == "observation" for entry in definition.get("non_native_features", {}).values())
        self.assertGreaterEqual(count, 49)
        nominal = self.definitions["PinnedNominalFieldSource"]
        self.assertNotIn("nominalData", nominal["references"])
        self.assertEqual(nominal["non_native_features"]["nominalData"]["role"], "resource-link")
        self.assertRegex(self.candidate.read_text(), r"ref part nominalData\s*:\s*Parts::Part\s*\[0\.\.1\]")
        for name in ("PinnedNominalFieldSource", "StaticFieldSource"):
            self.assertEqual(self.definitions[name]["inputs"]["filename"]["resource_role"], "input-file")
        self.assertNotIn("resource_role", self.definitions["FieldWriter"]["inputs"]["filename"])


if __name__ == "__main__":
    unittest.main()
