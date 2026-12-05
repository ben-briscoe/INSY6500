"""Inspect an existing native configuration for explicit model authoring.

This is evidence about a native XML input, not an export from Cameo. Values are
the native input API's existing XML representation, together with its schema; this
module does not reinterpret custom values, initialize science, or write XML.
Use the CLI in a separate process: native library loading registers types in
Core's process-wide factory and cannot be undone safely by this helper.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence
import xml.etree.ElementTree as ET


SCHEMA = "glue-native-configuration-snapshot-v1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@contextmanager
def _native_environment(glue: Any, paths: Sequence[Path], simulation_root: Path | None):
    manager = glue.simulation.LibManager.GetInstance()
    before = set(manager.GetSearchPaths())
    previous_root = os.environ.get("SIMDIR")
    try:
        if simulation_root is not None:
            os.environ["SIMDIR"] = str(simulation_root)
        for path in paths:
            manager.AddSearchPath(str(path))
        yield manager
    finally:
        # Native XML may itself have added paths; preserve the caller's set.
        for path in set(manager.GetSearchPaths()) - before:
            manager.RemoveSearchPath(path)
        if simulation_root is not None:
            if previous_root is None:
                os.environ.pop("SIMDIR", None)
            else:
                os.environ["SIMDIR"] = previous_root


def _resource_bindings(manifests: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    if not manifests:
        return {}
    from .audit import resolve_definition_bindings, validate_manifest

    definitions = {}
    for manifest in manifests:
        validate_manifest(manifest)
        for definition in manifest["definitions"]:
            name = definition["sysml_type"]
            if name in definitions:
                raise ValueError("Duplicate binding definition: " + name)
            definitions[name] = definition
    resources: dict[str, dict[str, dict[str, Any]]] = {}
    for definition in definitions.values():
        native_type = definition.get("native_type", "")
        if not native_type:
            continue
        for feature, binding in resolve_definition_bindings(definition, definitions, "inputs").items():
            if "resource_role" not in binding:
                continue
            path = binding["path"]
            result = dict(resource_role=binding["resource_role"], sysml_type=definition["sysml_type"],
                          sysml_feature=feature)
            previous = resources.setdefault(native_type, {}).get(path)
            if previous is not None and previous["resource_role"] != result["resource_role"]:
                raise ValueError("Conflicting resource roles for " + native_type + "." + path)
            resources[native_type][path] = result
    return resources


def _resource_record(owner: Mapping[str, Any], schema: Mapping[str, Any], binding: Mapping[str, Any]) -> dict[str, Any]:
    value = schema.get("configuration_text", schema["current_value"])
    result = dict(native_id=owner["native_id"], native_name=owner["native_name"],
                  native_type=owner["native_type"], input_path=schema["path"],
                  configured_value=value, **binding)
    # Only declared scalar file inputs qualify. No filename-name heuristics or
    # interpretation of native custom/collection syntax is allowed here.
    if schema["container_kind"] != "scalar" or schema["type_name"] not in ("string", "std::string", "path"):
        result.update(status="unsupported_value_representation", resolved_path=None)
        return result
    if schema.get("configuration_has_children"):
        result.update(status="structured_native_resource_requires_explicit_mapping", resolved_path=None)
        return result
    if not value:
        result.update(status="unset", resolved_path=None)
        return result
    # Native filesystem inputs have already passed Core's expansion/canonical
    # path handling. A string field may have different per-model rules; do not
    # silently expand its variables or choose a base for a relative filename.
    path = Path(value)
    if not path.is_absolute():
        result.update(status="requires_declared_path_resolution", resolved_path=None)
        return result
    path = path.resolve()
    result["resolved_path"] = str(path)
    if not path.is_file():
        result["status"] = "missing_file"
    else:
        result.update(status="file_observed", bytes=path.stat().st_size, sha256=_sha256(path))
    return result


def _capture_inputs(obj: Any, glue: Any) -> list[dict[str, Any]]:
    """Keep display schema separate from the native parameter XML representation.

    Parsing the XML returned by one InputParam extracts its public text/attribute
    envelope only. Nested custom encodings remain intact in configuration_xml;
    this helper neither interprets them nor reads a Glue object graph from XML.
    """

    rows = [dict(entry) for entry in glue.simulation.ExportInputSchema(obj)]
    collect = getattr(glue.simulation, "CollectParseableInputs", None)
    inputs = {entry.path: entry.input for entry in collect(obj)} if collect is not None else {}
    for row in rows:
        row["display_value"] = row["current_value"]
        parameter = inputs.get(row["path"])
        writer = getattr(parameter, "ToXMLString", None)
        if writer is None:
            row["configuration_value_status"] = "native_xml_writer_unavailable"
            continue
        native_xml = writer()
        root = ET.fromstring(native_xml)
        row.update(configuration_value_status="native_xml_writer", configuration_xml=native_xml,
                   configuration_attributes=dict(root.attrib), configuration_has_children=bool(len(root)))
        if not len(root):
            row["configuration_text"] = root.text or ""
    return rows


def capture_executor(executor: Any, *, glue: Any, build_execution_tree: Any,
                     resource_bindings: Mapping[str, Mapping[str, Mapping[str, Any]]] | None = None,
                     simulation_root: Path) -> dict[str, Any]:
    """Capture public native metadata without validating or initializing models."""

    rows = []
    objects = []
    resources = []
    factory = glue.simulation.ObjectFactory.GetInstance()
    resource_bindings = resource_bindings or {}

    def visit(obj: Any, kind: str, parent: dict[str, Any] | None, ordinal: int,
              execution: Mapping[str, Any] | None = None) -> dict[str, Any]:
        name = obj.GetName()
        row = dict(native_id=("executor:" if kind == "executor" else "object:") + name,
                   native_name=name, instance_name=obj.GetInstanceName(), native_type=obj.GetTypeName(),
                   kind=kind, parent_native_id=parent["native_id"] if parent else None,
                   parent_native_name=parent["native_name"] if parent else None, ordinal=ordinal,
                   children_native_ids=[], inputs=_capture_inputs(obj, glue),
                   references=[dict(entry) for entry in glue.simulation.ExportReferenceSchema(obj)], loggers=[])
        row["execution"] = dict(execution or {}, effective_init_order=obj.GetInitOrder())
        if obj.HasLogger():
            row["loggers"] = [dict(type=config.GetType().name, mode=config.GetMode().name,
                                   fraction=config.GetFraction(), filename=config.GetFilename(),
                                   params=list(config.GetParams())) for config in obj.GetLoggerConfigs()]
        if parent:
            parent["children_native_ids"].append(row["native_id"])
        rows.append(row)
        objects.append(obj)
        for schema in row["inputs"]:
            binding = resource_bindings.get(row["native_type"], {}).get(schema["path"])
            if binding is not None:
                resources.append(_resource_record(row, schema, binding))
        return row

    def children(container: Any, parent: dict[str, Any]) -> None:
        for ordinal, holder in enumerate(container.GetObjectHolders()):
            obj = holder.GetObject()
            row = visit(obj, "object", parent, ordinal,
                        dict(order=holder.GetOrder(), init_order=holder.GetInitOrder(), rate=holder.GetRate(),
                             is_temporal_object=holder.IsTemporalObject(), is_order_object=holder.IsOrderObject(),
                             is_container=holder.IsContainer()))
            if holder.IsContainer():
                children(obj, row)

    root = visit(executor, "executor", None, 0)
    for ordinal, system in enumerate(executor):
        row = visit(system, "system", root, ordinal)
        children(system, row)
    if len({row["native_id"] for row in rows}) != len(rows):
        raise ValueError("Native graph contains duplicate configuration identities.")

    by_name: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_name.setdefault(row["native_name"], []).append(row)
    for row in rows:
        for reference in row["references"]:
            names = (reference["current_targets"] if reference["is_collection"]
                     else [reference["current_target"]] if reference["current_target"] else [])
            target_ids = []
            for name in names:
                candidates = by_name.get(name, [])
                # Native Glue owns reference compatibility. A name-only schema
                # cannot identify a same-name target without guessing its type.
                target_ids.append(candidates[0]["native_id"] if len(candidates) == 1 else None)
            reference["target_native_ids"] = target_ids

    libraries = list(executor.GetLibraries())
    for obj in objects:
        library = factory.GetLibrary(obj.GetTypeName())
        if library and library not in libraries:
            libraries.append(library)
    manager = glue.simulation.LibManager.GetInstance()
    active_libraries = list(manager.GetActiveLibraries())
    for name in active_libraries:
        if name not in libraries:
            libraries.append(name)
    closure = []
    for name in libraries:
        filename = manager.GetLibraryPath(name)
        record = dict(name=name, path=str(filename) if filename else None)
        if filename and Path(filename).is_file():
            record.update(bytes=Path(filename).stat().st_size, sha256=_sha256(Path(filename)))
        closure.append(record)
    return dict(objects=rows, execution_tree=build_execution_tree(executor), resources=resources,
                libraries=closure, active_library_names=active_libraries,
                library_closure_scope="native-declared-object-provider-and-active-libraries",
                configured_library_search_paths=list(executor.GetLibrarySearchPaths()),
                required_unset_inputs=[dict(native_id=row["native_id"], input_path=entry["path"])
                                       for row in rows for entry in row["inputs"]
                                       if entry["required"] and not entry["is_set"]],
                required_unsatisfied_references=[dict(native_id=row["native_id"], reference_path=entry["path"])
                                                for row in rows for entry in row["references"]
                                                if entry["required"] and not entry["is_satisfied"]],
                counts=dict(systems=sum(row["kind"] == "system" for row in rows),
                            objects=sum(row["kind"] == "object" for row in rows),
                            references=sum(len(row["references"]) for row in rows),
                            resources=len(resources)))


def inspect_configuration(input_file: str | Path, *, library_paths: Sequence[str | Path] = (),
                          manifests: Sequence[Mapping[str, Any]] = (), simulation_root: str | Path | None = None,
                          glue_module: Any = None, execution_tree_builder: Any = None) -> dict[str, Any]:
    """Parse one existing XML through Core's configuration-only public API.

    ``simulation_root`` is explicit when supplied. Otherwise Core's existing
    SIMDIR environment is honored; absent SIMDIR, native library search paths
    use the input file's directory. Source XML is never evaluated in Python.
    Library search-path additions and an explicit SIMDIR override are restored.
    """

    path = Path(input_file).expanduser().resolve(strict=True)
    if not path.is_file():
        raise ValueError("The native configuration input must be a regular file.")
    paths = [Path(value).expanduser().resolve(strict=True) for value in library_paths]
    if any(not value.is_dir() for value in paths):
        raise ValueError("Every explicit native library path must be a directory.")
    root = Path(simulation_root).expanduser().resolve(strict=True) if simulation_root is not None else None
    if root is not None and not root.is_dir():
        raise ValueError("The simulation root must be a directory.")
    if glue_module is None:
        import glue as glue_module
    if execution_tree_builder is None:
        from glue_simserver.composition import build_execution_tree as execution_tree_builder
    raw = path.read_bytes()
    bindings = _resource_bindings(manifests)
    with _native_environment(glue_module, paths, root):
        effective_root = Path(os.environ.get("SIMDIR", str(path.parent))).expanduser().resolve()
        executor = glue_module.parsing.ParseConfigurationXMLString(raw.decode("utf-8"), str(path))
        graph = capture_executor(executor, glue=glue_module, build_execution_tree=execution_tree_builder,
                                 resource_bindings=bindings, simulation_root=effective_root)
        graph.update(schema=SCHEMA, scope="native-configuration-authoring-evidence", valid=True,
                     source=dict(path=str(path), sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw)),
                     core_version=getattr(glue_module, "__version__", None),
                     simulation_root=str(effective_root), explicit_library_paths=[str(value) for value in paths],
                     scientific_initialization_performed=False, simulation_executed=False,
                     native_configuration_validated=False, cameo_export_verified=False,
                     value_representation="native-input-xml-with-separate-display-schema",
                     value_precision="Native InputParam.ToXMLString writer precision/custom formatter contract; current_value is display-only",
                     native_xml_value_capture_complete=all(entry["configuration_value_status"] == "native_xml_writer"
                         for row in graph["objects"] for entry in row["inputs"]))
        if not graph["native_xml_value_capture_complete"]:
            graph["value_precision"] = "Incomplete native XML capture; unavailable values retain display-only precision"
        graph["binding_manifests"] = [dict(library_id=manifest["library_id"], version=manifest["version"],
            canonical_json_sha256=hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()) for manifest in manifests]
        # Reject non-finite native scheduling metadata rather than emitting
        # non-standard JSON or silently substituting a value.
        json.dumps(graph, allow_nan=False)
        return graph


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect native Glue XML for explicit Cameo authoring; no simulation runs.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--library-path", action="append", default=[], type=Path)
    parser.add_argument("--manifest", action="append", default=[], type=Path,
                        help="Bindings declaring file-resource input roles; repeatable.")
    parser.add_argument("--simulation-root", type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New authoring-evidence JSON; never overwrites a file.")
    args = parser.parse_args(argv)
    try:
        protected = {path.resolve() for path in [args.input, *args.manifest]}
        if args.output.resolve() in protected:
            raise ValueError("Snapshot output must not overwrite an input or binding manifest.")
        if args.output.exists():
            raise ValueError("Snapshot output already exists; choose a new evidence file.")
        manifests = [json.loads(path.read_text(encoding="utf-8")) for path in args.manifest]
        snapshot = inspect_configuration(args.input, library_paths=args.library_path, manifests=manifests,
                                         simulation_root=args.simulation_root)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(snapshot, indent=2, allow_nan=False) + "\n")
        report = dict(schema=SCHEMA, valid=True, output=str(args.output.resolve()),
                      counts=snapshot["counts"], scope=snapshot["scope"])
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        report = dict(schema=SCHEMA, valid=False, error=str(error),
                      scope="native-configuration-authoring-evidence")
    print(json.dumps(report, allow_nan=False))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
