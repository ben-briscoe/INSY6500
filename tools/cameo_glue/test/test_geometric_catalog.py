"""Geometric catalog source/contract coverage; not a Cameo import test."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from glue_cameo.audit import validate_manifest


def public_header(declared, repository, dependency_roots):
    """Locate owned sources directly and external sources in pinned includes."""
    parts = PurePosixPath(declared).parts
    if ".." not in parts:
        return repository / declared
    if "src" not in parts:
        raise ValueError("External header has no declared public source path: " + declared)
    relative = PurePosixPath(*parts[parts.index("src") + 1:])
    if not relative.parts or ".." in relative.parts:
        raise ValueError("External public header path is invalid: " + declared)
    matches = {candidate.resolve() for root in dependency_roots
               if (candidate := root / relative).is_file()}
    if len(matches) != 1:
        raise FileNotFoundError("Expected one pinned dependency header for " + declared
                                + "; configure GLUE_CAMEO_DEPENDENCY_INCLUDE_ROOTS through CMake. Found: "
                                + str(sorted(map(str, matches))))
    return matches.pop()


class GeometricCatalogTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / "bindings/glue-optics.json").read_text())
        self.source = ROOT / "library/GlueOptics.sysml"
        self.provenance = json.loads((ROOT / "library/GlueOptics.provenance.json").read_text())
        self.external = json.loads((ROOT / "bindings/glue-models-api.json").read_text())
        self.definitions = {entry["native_type"]: entry for entry
                            in [*self.manifest["definitions"], *self.external["definitions"]]
                            if entry["native_type"]}
        self.support = {entry["sysml_type"]: entry for entry in self.manifest["definitions"]
                        if entry["native_type"] is None}

    def test_canonical_models_cover_native_geometric_and_optional_adapter_libraries(self):
        validate_manifest(self.manifest)
        models = [entry for entry in self.definitions.values() if entry["role"] == "model"]
        self.assertEqual(len(models), 141)
        self.assertEqual(sum(entry["library"] == "glue_optics" for entry in models), 50)
        self.assertEqual(sum(entry["library"] == "glue_optics_models" for entry in models), 3)
        self.assertEqual(len(self.definitions), 219)
        self.assertTrue(all(entry["source_contract"]["sha256"] for entry in self.definitions.values()))
        self.assertFalse(self.provenance["live_cameo_reorganization_verified"])
        self.assertFalse(self.provenance["native_instance_export_verified"])

    def test_descriptive_values_do_not_count_as_native_components(self):
        self.assertEqual(set(self.support), {"glueoptics::OpticsApi::AlignedThermalMapping"})
        mapping = self.support["glueoptics::OpticsApi::AlignedThermalMapping"]
        self.assertEqual(mapping["role"], "resource")
        self.assertFalse(mapping.get("constructible", False))
        self.assertNotIn("source_contract", mapping)

    def test_hardware_and_computation_services_are_distinct(self):
        components = {row["native_type"]: row for row in self.provenance["components"]}
        prefix = "glue::optics::objects::"
        self.assertEqual(components[prefix + "LensElement"]["owning_cmake_target"], "glue_optics")
        self.assertEqual(components[prefix + "FsmModel"]["owning_cmake_target"], "glue_optics")
        self.assertEqual(components[prefix + "TraceSim"]["owning_cmake_target"], "glue_optics")
        self.assertEqual(components[prefix + "IntegralController"]["owning_cmake_target"], "glue_optics")
        source_api = self.definitions["glue::optics::api::FieldSource"]
        self.assertEqual(source_api["role"], "api")
        self.assertFalse(source_api["constructible"])
        self.assertNotEqual(source_api["sysml_type"], self.definitions["Api::Optics::FieldSource"]["sysml_type"])

    def test_native_units_references_and_file_resources_are_explicit(self):
        placement = self.definitions["glue::optics::objects::PlacedElementBase"]
        self.assertEqual(placement["inputs"]["center"]["units"], "m")
        self.assertEqual(placement["inputs"]["rotation"]["units"], "rad")
        bench = self.definitions["glue::optics::objects::Bench"]
        self.assertTrue(bench["references"]["elements"]["many"])
        self.assertEqual(bench["references"]["elements"]["contract"]["target_type"], "glue::optics::api::BenchComponent")
        self.assertEqual(self.definitions["glue::optics::objects::CadElement"]["inputs"]["file"]["resource_role"], "prescription")
        writer = self.definitions["glue::optics::objects::TraceRunWriter"]
        self.assertFalse(any("resource_role" in entry for entry in writer["inputs"].values()))

    def test_dotted_native_input_names_are_single_unrestricted_sysml_names(self):
        detector = self.definitions["glue::optics::objects::DetectorElement"]
        names = {name for name in detector["inputs"] if "." in name}
        self.assertEqual(len(names), 6)
        text = self.source.read_text()
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(detector["inputs"][name]["path"], name)
                self.assertIn("attribute '" + name + "' :", text)
                self.assertNotIn("attribute " + name + " :", text)

    def test_raw_interfaces_are_explicit_cameo_definitions_without_native_registry(self):
        geometric = self.definitions["glue::optics::objects::GeometricSource"]
        self.assertIn("glueoptics::glue_optics::api::PreviewSourceApi", geometric["semantic_bases"])
        field = self.definitions["glue::optics::api::FieldSource"]
        self.assertEqual(field["role"], "api")
        self.assertFalse(field["constructible"])
        for entry in self.definitions.values():
            self.assertNotIn("native_registration", entry)
            self.assertNotIn("native_bases", entry)

    def test_authored_source_identity_and_inherited_members_are_preserved(self):
        authored = json.loads((ROOT / "bindings/glue-optics-authored.json").read_text())
        self.assertEqual(authored["binding"], self.manifest)
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.assertEqual(authored["source_model"]["sha256"], digest)
        self.assertEqual(self.provenance["source_candidate"]["sha256"], digest)
        text = self.source.read_text()
        lens = text.split("part def LensElement ", 1)[1].split("\n            }", 1)[0]
        self.assertNotIn("attribute center :", lens)
        self.assertNotIn("ref part responses", lens)
        self.assertIn("private import GlueCore::*;", text)

    def test_source_fingerprints_match_the_declared_public_headers(self):
        repository = ROOT.parents[1]
        dependency_roots = [Path(value) for value in os.environ.get("GLUE_CAMEO_DEPENDENCY_INCLUDE_ROOTS", "").split("|")
                            if value]
        for definition in self.definitions.values():
            header = public_header(definition["source_contract"]["header"], repository, dependency_roots)
            self.assertEqual(hashlib.sha256(header.read_bytes()).hexdigest(),
                             definition["source_contract"]["sha256"])

    def test_external_fingerprints_use_dependency_headers_and_never_a_sibling_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repository = root / "product"
            sibling = root / "models/src/glue/models/api/Camera.hpp"
            sibling.parent.mkdir(parents=True)
            sibling.write_text("Unselected neighboring checkout")
            include = root / "selected/include"
            selected = include / "glue/models/api/Camera.hpp"
            selected.parent.mkdir(parents=True)
            selected.write_text("Pinned dependency header")
            declared = "../models/src/glue/models/api/Camera.hpp"
            self.assertEqual(public_header(declared, repository, [include]), selected)
            with self.assertRaisesRegex(FileNotFoundError, "pinned dependency header"):
                public_header(declared, repository, [])


if __name__ == "__main__":
    unittest.main()
