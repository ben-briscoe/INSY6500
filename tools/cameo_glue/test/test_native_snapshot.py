"""Configuration-authoring evidence tests, never live-Cameo or physics proof."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from glue_cameo.native_snapshot import capture_executor, inspect_configuration, main


def input_schema(path, value, *, required=False, is_set=True, kind="number", type_name="double", io_units=""):
    return dict(path=path, name=path, type_name=type_name, value_kind=kind, container_kind="scalar",
                current_value=value, required=required, is_set=is_set, model_units=io_units,
                io_units=io_units, has_units=bool(io_units))


def reference_schema(name, targets, *, many=False):
    result = dict(name=name, path=name, target_type="Fixture::Source", is_collection=many,
                  required=True, is_satisfied=bool(targets), is_constrained=False,
                  constrained_size=-1, size=len(targets) if many else 1)
    result["current_targets" if many else "current_target"] = list(targets) if many else targets[0] if targets else ""
    return result


class Object:
    def __init__(self, name, type_name="Fixture::Source", *, inputs=(), references=(), holders=(), init_order=0):
        self.name, self.type_name = name, type_name
        self.inputs, self.references, self.holders = list(inputs), list(references), list(holders)
        self.init_order = init_order

    def GetName(self): return self.name
    def GetInstanceName(self): return self.name.rsplit(".", 1)[-1]
    def GetTypeName(self): return self.type_name
    def GetInitOrder(self): return self.init_order
    def HasLogger(self): return False
    def GetObjectHolders(self): return self.holders
    def Initialize(self): raise AssertionError("Scientific initialization is forbidden")
    def FrameworkInitialize(self): raise AssertionError("Runtime initialization is forbidden")
    def Execute(self): raise AssertionError("Simulation execution is forbidden")


class Holder:
    def __init__(self, obj, *, order=0, rate=100, container=False):
        self.obj, self.order, self.rate, self.container = obj, order, rate, container
    def GetObject(self): return self.obj
    def GetOrder(self): return self.order
    def GetInitOrder(self): return self.obj.GetInitOrder()
    def GetRate(self): return self.rate
    def IsTemporalObject(self): return True
    def IsOrderObject(self): return True
    def IsContainer(self): return self.container


class Executor(Object):
    def __init__(self, systems):
        super().__init__("Bench", "glue::Executor", inputs=[input_schema("seed", "1771", kind="integer", type_name="int")])
        self.systems = systems
    def __iter__(self): return iter(self.systems)
    def GetLibraries(self): return ["Fixture"]
    def GetLibrarySearchPaths(self): return ["native-relative-libraries"]


class Manager:
    def __init__(self): self.paths = {"caller-path"}
    def GetSearchPaths(self): return list(self.paths)
    def AddSearchPath(self, path): self.paths.add(path)
    def RemoveSearchPath(self, path): self.paths.remove(path)
    def GetLibraryPath(self, name): return None
    def GetActiveLibraries(self): return ["Fixture", "Dependency"]


def fixture():
    source = Object("Bench.Source", inputs=[input_schema("waist", ".000123457", io_units="m"),
                                           input_schema("unset", "", required=True, is_set=False)])
    first = Object("Bench.Group.First", references=[reference_schema("field", [source.name])], init_order=7)
    second = Object("Bench.Group.Second", references=[reference_schema("fields", [source.name, source.name], many=True)])
    group = Object("Bench.Group", "glue::Subsystem", holders=[Holder(first, order=3), Holder(second, order=4)])
    system = Object("Bench", "glue::System", holders=[Holder(source, order=1), Holder(group, order=2, container=True)])
    executor = Executor([system])
    manager = Manager()
    factory = SimpleNamespace(GetLibrary=lambda name: "Fixture" if name.startswith("Fixture::") else "")
    parse_calls = []

    def parse(text, source_name):
        parse_calls.append((text, source_name, os.environ.get("SIMDIR")))
        manager.AddSearchPath("path-added-by-native-xml")
        return executor

    glue = SimpleNamespace(__version__="2026.11.1",
        parsing=SimpleNamespace(ParseConfigurationXMLString=parse),
        simulation=SimpleNamespace(LibManager=SimpleNamespace(GetInstance=lambda: manager),
                                   ObjectFactory=SimpleNamespace(GetInstance=lambda: factory),
                                   ExportInputSchema=lambda obj: copy.deepcopy(obj.inputs),
                                   ExportReferenceSchema=lambda obj: copy.deepcopy(obj.references)))
    return executor, glue, manager, parse_calls


class NativeSnapshotContractTests(unittest.TestCase):
    def test_name_only_reference_evidence_does_not_guess_api_compatibility(self):
        executor, glue, _, _ = fixture()
        source = executor.systems[0].holders[0].obj
        source.references = [reference_schema("sameName", ["Bench"])]
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=Path.cwd())
        row = next(row for row in result["objects"] if row["native_name"] == source.name)
        self.assertEqual(row["references"][0]["current_target"], "Bench")
        self.assertEqual(row["references"][0]["target_native_ids"], [None])

    def test_nested_counts_shared_targets_and_native_order(self):
        executor, glue, _, _ = fixture()
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {"native": "tree"},
                                  simulation_root=Path.cwd())
        rows = {row["native_id"]: row for row in result["objects"]}
        self.assertEqual(len(rows), 6)
        self.assertIn("executor:Bench", rows)
        self.assertIn("object:Bench", rows)
        group = rows["object:Bench.Group"]
        self.assertEqual(group["parent_native_id"], "object:Bench")
        self.assertEqual(group["children_native_ids"], ["object:Bench.Group.First", "object:Bench.Group.Second"])
        self.assertEqual(rows["object:Bench.Group.First"]["execution"]["order"], 3)
        self.assertEqual(rows["object:Bench.Group.First"]["execution"]["init_order"], 7)
        refs = rows["object:Bench.Group.Second"]["references"][0]
        self.assertEqual(refs["current_targets"], ["Bench.Source", "Bench.Source"])
        self.assertEqual(refs["target_native_ids"], ["object:Bench.Source", "object:Bench.Source"])
        self.assertEqual(result["counts"]["objects"], 4)
        self.assertEqual(result["active_library_names"], ["Fixture", "Dependency"])

    def test_preserves_native_lexical_values_schema_and_required_flags(self):
        executor, glue, _, _ = fixture()
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=Path.cwd())
        source = next(row for row in result["objects"] if row["native_name"] == "Bench.Source")
        self.assertEqual(source["inputs"][0]["current_value"], ".000123457")
        self.assertEqual(source["inputs"][0]["io_units"], "m")
        self.assertEqual(result["required_unset_inputs"], [{"native_id": "object:Bench.Source", "input_path": "unset"}])

    def test_native_xml_keeps_exact_text_units_and_display_value_separate(self):
        executor, glue, _, _ = fixture()
        value = "0.00012345678901234567"
        glue.simulation.CollectParseableInputs = lambda obj: [SimpleNamespace(path=row["path"],
            input=SimpleNamespace(ToXMLString=lambda: '<input units="m">' + value + '</input>')) for row in obj.inputs]
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=Path.cwd())
        source = next(row for row in result["objects"] if row["native_name"] == "Bench.Source")
        schema = source["inputs"][0]
        self.assertEqual(schema["current_value"], ".000123457")
        self.assertEqual(schema["display_value"], ".000123457")
        self.assertEqual(schema["configuration_text"], value)
        self.assertEqual(schema["configuration_attributes"], {"units": "m"})
        self.assertFalse(schema["configuration_has_children"])

    def test_native_custom_xml_is_preserved_without_flattening_or_guessing_a_scalar(self):
        executor, glue, _, _ = fixture()
        custom = '<input kind="custom"><real units="m">0.12345678901234567</real></input>'
        glue.simulation.CollectParseableInputs = lambda obj: [SimpleNamespace(path=row["path"],
            input=SimpleNamespace(ToXMLString=lambda: custom)) for row in obj.inputs]
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=Path.cwd())
        schema = result["objects"][0]["inputs"][0]
        self.assertEqual(schema["configuration_xml"], custom)
        self.assertTrue(schema["configuration_has_children"])
        self.assertNotIn("configuration_text", schema)

    def test_native_parser_receives_unchanged_text_and_absolute_source_name(self):
        _, glue, manager, calls = fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.xml"
            original = '<?xml version="1.0"?><native arbitrary="&amp;">No Python XML evaluation.</native>'
            source.write_text(original)
            before = dict(os.environ)
            with patch.dict(os.environ, {"SIMDIR": "original-simdir"}):
                result = inspect_configuration(source, library_paths=[root], simulation_root=root,
                                               glue_module=glue, execution_tree_builder=lambda obj: {})
                self.assertEqual(os.environ["SIMDIR"], "original-simdir")
            self.assertEqual(dict(os.environ), before)
            self.assertEqual(calls, [(original, str(source.resolve()), str(root.resolve()))])
            self.assertEqual(manager.paths, {"caller-path"})
            self.assertEqual(result["source"]["sha256"], hashlib.sha256(original.encode()).hexdigest())
            self.assertFalse(result["scientific_initialization_performed"])
            self.assertFalse(result["simulation_executed"])
            self.assertFalse(result["cameo_export_verified"])
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["input.xml"])

    def test_restores_native_paths_and_simdir_on_parse_failure(self):
        _, glue, manager, _ = fixture()
        def fail(*args):
            manager.AddSearchPath("native-before-failure")
            raise RuntimeError("Native parser diagnostic")
        glue.parsing.ParseConfigurationXMLString = fail
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.xml"
            source.write_text("bad native input")
            before = dict(os.environ)
            with self.assertRaisesRegex(RuntimeError, "Native parser"):
                inspect_configuration(source, library_paths=[directory], simulation_root=directory,
                                      glue_module=glue, execution_tree_builder=lambda obj: {})
            self.assertEqual(manager.paths, {"caller-path"})
            self.assertEqual(dict(os.environ), before)

    def test_resource_evidence_requires_declared_binding(self):
        executor, glue, _, _ = fixture()
        source = executor.systems[0].holders[0].obj
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "calibration.dat").write_bytes(b"calibration bytes")
            source.inputs += [input_schema("filename", str(root / "calibration.dat"), kind="string", type_name="string")]
            result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=root)
            self.assertEqual(result["resources"], [])
            result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=root,
                resource_bindings={"Fixture::Source": {"filename": {"resource_role": "calibration"}}})
            self.assertEqual(result["resources"][0]["resolved_path"], str(root / "calibration.dat"))
            self.assertEqual(result["resources"][0]["sha256"], hashlib.sha256(b"calibration bytes").hexdigest())

    def test_relative_string_resources_need_explicit_resolution_semantics(self):
        executor, glue, _, _ = fixture()
        source = executor.systems[0].holders[0].obj
        source.inputs += [input_schema("filename", "${SIMDIR}/calibration.dat", kind="string", type_name="string")]
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=Path.cwd(),
            resource_bindings={"Fixture::Source": {"filename": {"resource_role": "calibration"}}})
        self.assertEqual(result["resources"][0]["configured_value"], "${SIMDIR}/calibration.dat")
        self.assertEqual(result["resources"][0]["status"], "requires_declared_path_resolution")
        self.assertIsNone(result["resources"][0]["resolved_path"])

    def test_resolves_resource_roles_from_explicit_inherited_manifest_bindings(self):
        executor, glue, _, _ = fixture()
        manifest = dict(schema="glue-cameo-library-v1", library_id="fixture", version="1",
                        core_contract_version="2026.11.1", sysml_root="Fixture", definitions=[
            dict(sysml_type="Fixture::FileSource", native_type="Fixture::FileSource", role="api", library="Fixture",
                 semantic_bases=[], inputs={"calibration": {"path": "filename", "resource_role": "calibration"}},
                 references={}),
            dict(sysml_type="Fixture::Source", native_type="Fixture::Source", role="model", library="Fixture",
                 semantic_bases=["Fixture::FileSource"], inputs={}, references={})])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.xml"
            source.write_text("native input")
            asset = root / "sensor-calibration.dat"
            asset.write_bytes(b"measured sensor data")
            executor.systems[0].holders[0].obj.inputs += [input_schema("filename", str(asset), kind="string", type_name="string")]
            result = inspect_configuration(source, manifests=[manifest], glue_module=glue,
                                           execution_tree_builder=lambda obj: {})
            self.assertEqual(result["resources"][0]["sysml_feature"], "calibration")
            self.assertEqual(result["resources"][0]["resource_role"], "calibration")
            self.assertEqual(result["resources"][0]["status"], "file_observed")
            self.assertEqual(result["binding_manifests"][0]["library_id"], "fixture")

    def test_no_custom_or_collection_resource_value_guessing(self):
        executor, glue, _, _ = fixture()
        source = executor.systems[0].holders[0].obj
        schema = input_schema("assets", "{a,b}", kind="custom", type_name="vector<string>")
        schema["container_kind"] = "sequence"
        source.inputs += [schema]
        result = capture_executor(executor, glue=glue, build_execution_tree=lambda obj: {}, simulation_root=Path.cwd(),
            resource_bindings={"Fixture::Source": {"assets": {"resource_role": "input-file"}}})
        self.assertEqual(result["resources"][0]["status"], "unsupported_value_representation")
        self.assertIsNone(result["resources"][0]["resolved_path"])

    def test_cli_never_overwrites_native_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.xml"
            source.write_text("native original")
            self.assertEqual(main(["--input", str(source), "--output", str(source)]), 1)
            self.assertEqual(source.read_text(), "native original")


@unittest.skipUnless(importlib.util.find_spec("glue") is not None, "Core native Python runtime is not loaded")
class NativeConfigurationOnlyTests(unittest.TestCase):
    def test_real_native_parser_creates_no_output_or_log_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.xml"
            source.write_text('''<?xml version="1.0"?>
<libraries/>
<executor name="Bench" type="glue::Executor"><inputs>
  <seed>1771</seed><enableOutput>true</enableOutput><outputPath>never-create-executor-output</outputPath>
</inputs><simobj name="Bench" type="glue::System"><inputs>
  <rate units="Hz">10</rate><tstart>0</tstart><tstop>1</tstop>
  <outputPath>never-create-system-output</outputPath>
</inputs></simobj></executor>''')
            before = dict(os.environ)
            result = inspect_configuration(source, simulation_root=root)
            self.assertEqual(dict(os.environ), before)
            self.assertEqual({row["native_id"] for row in result["objects"]}, {"executor:Bench", "object:Bench"})
            self.assertEqual(result["counts"]["systems"], 1)
            self.assertEqual(result["counts"]["objects"], 0)
            seed = next(entry for entry in result["objects"][0]["inputs"] if entry["path"] == "seed")
            self.assertEqual(seed["current_value"], "1771")
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["input.xml"])
            json.dumps(result, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
