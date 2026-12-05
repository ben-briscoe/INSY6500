"""Compare versioned Cameo bindings and semantic snapshots with Core catalogs.

This module never imports native models, constructs a simulation, parses SysML
text, or writes Glue XML. Native instance validation/export remains in Glue Core.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Mapping, Sequence


ROLES = {"model", "api", "container-mixin", "transparent-assembly", "resource", "display-interface"}
INPUT_FIELDS = ("required", "type_name", "value_kind", "container_kind", "unit_family",
                "unit_base", "has_units", "model_units", "io_units", "choices", "current_value")
REFERENCE_FIELDS = ("required", "target_type", "is_collection", "is_constrained", "constrained_size")


def resolve_definition_bindings(definition: Mapping[str, Any], definitions: Mapping[str, Mapping[str, Any]],
                                key: str, visiting: tuple[str, ...] = ()) -> dict[str, Any]:
    """Resolve authored inherited member bindings without evaluating a model."""

    name = definition["sysml_type"]
    if name in visiting:
        raise ValueError(f"Cyclic binding inheritance: {' -> '.join((*visiting, name))}.")
    bases = definition.get("semantic_bases", [])
    values = {}
    for base in bases:
        if base in definitions:
            values.update(resolve_definition_bindings(definitions[base], definitions, key, (*visiting, name)))
    values.update(definition.get(key, {}))
    if key in {"inputs", "references"}:
        member_key = "path" if key == "inputs" else "name"
        removed = set(definition.get("excluded_" + key, {}))
        if key == "inputs":
            removed.update(definition.get("absent_inputs", []))
        values = {feature: binding for feature, binding in values.items() if binding[member_key] not in removed}
    return values


def validate_manifest(manifest: Mapping[str, Any]) -> None:
    """Check the binding format used here without a runtime JSON-schema dependency.

    The full public schema is bindings/schema.json. This check rejects unknown
    mapping keys rather than silently ignoring an unsupported mapping feature.
    """

    top = {"schema", "library_id", "version", "core_contract_version", "sysml_root", "description",
           "dependencies", "definitions"}
    if not isinstance(manifest, dict) or set(manifest) - top:
        raise ValueError("Manifest must be an object with supported version-1 fields.")
    if manifest.get("schema") != "glue-cameo-library-v1":
        raise ValueError("Expected schema glue-cameo-library-v1.")
    for key in ("library_id", "version", "core_contract_version", "sysml_root"):
        if not isinstance(manifest.get(key), str) or not manifest[key]:
            raise ValueError(f"Manifest needs a nonempty {key}.")
    if not isinstance(manifest.get("definitions"), list):
        raise ValueError("Manifest definitions must be an array.")
    seen = set()
    for definition in manifest["definitions"]:
        allowed = {"sysml_type", "native_type", "role", "library", "semantic_bases",
                   "constructible", "execution_role", "children", "inputs", "references",
                   "excluded_inputs", "excluded_references", "absent_inputs", "source_contract", "non_native_features",
                   "external_inputs"}
        if not isinstance(definition, dict) or set(definition) - allowed:
            raise ValueError("Definition contains unsupported binding fields.")
        for key in ("sysml_type", "native_type", "role", "library", "inputs", "references"):
            if key not in definition:
                raise ValueError(f"Definition needs {key}.")
        name = definition["sysml_type"]
        if not isinstance(name, str) or not name.startswith(manifest["sysml_root"] + "::") or name in seen:
            raise ValueError(f"Invalid or duplicate qualified SysML type: {name}.")
        seen.add(name)
        if definition["role"] not in ROLES:
            raise ValueError(f"Unsupported role for {name}.")
        if "external_inputs" in definition:
            contract = definition["external_inputs"]
            fields = {"format", "uri_feature", "sha256_feature", "target_reference", "inputs_feature", "values_pointer"}
            if (definition["role"] != "resource" or definition["native_type"] is not None
                    or definition["library"] != "" or definition["inputs"] or definition["references"]
                    or "children" in definition or not isinstance(contract, dict)
                    or set(contract) - (fields | {"nonempty_inputs"}) or not fields <= contract.keys()
                    or contract["format"] != "json"
                    or any(not isinstance(contract[key], str) or not contract[key].strip()
                           or any(ord(c) < 32 for c in contract[key]) for key in fields - {"format"})
                    or not contract["values_pointer"].startswith("/")
                    or not isinstance(contract.get("nonempty_inputs", []), list)
                    or any(not isinstance(value, str) or not value for value in contract.get("nonempty_inputs", []))
                    or len(contract.get("nonempty_inputs", [])) != len(set(contract.get("nonempty_inputs", [])))):
                raise ValueError(f"{name}.external_inputs needs an explicit non-native JSON resource contract.")
            if re.search(r"~(?![01])", contract["values_pointer"]):
                raise ValueError(f"{name}.external_inputs needs an RFC 6901 values_pointer.")
        if definition["role"] == "display-interface":
            endpoints = definition.get("non_native_features", {})
            if (definition["native_type"] is not None or definition.get("constructible") is not False
                    or definition["library"] != "" or definition["inputs"] or definition["references"]
                    or "children" in definition or "source_contract" in definition
                    or definition.get("execution_role", "object") != "object"
                    or definition.get("semantic_bases") != ["Interfaces::BinaryInterface"]
                    or set(endpoints) != {"sending", "receiving"}
                    or any(not isinstance(value, dict) or value.get("role") != "display-port"
                           for value in endpoints.values())):
                raise ValueError(f"Display interface {name} must declare only its non-native diagram endpoints.")
        for key in ("semantic_bases", "absent_inputs"):
            if key in definition and (not isinstance(definition[key], list)
                                      or any(not isinstance(value, str) for value in definition[key])):
                raise ValueError(f"{name}.{key} must contain type names.")
        if definition.get("execution_role", "object") not in {"executor", "system", "subsystem", "object"}:
            raise ValueError(f"Unsupported execution role for {name}.")
        for kind, required, fields in (("inputs", "path", {"path", "units", "resource_role", "contract"}),
                                       ("references", "name", {"name", "many", "satisfaction", "contract"})):
            if not isinstance(definition[kind], dict):
                raise ValueError(f"{name}.{kind} must be an object.")
            for feature, binding in definition[kind].items():
                if not isinstance(binding, dict) or set(binding) - fields or not binding.get(required):
                    raise ValueError(f"Unsupported {kind} binding for {name}.{feature}.")
                if kind == "references" and not isinstance(binding.get("many"), bool):
                    raise ValueError(f"Reference {name}.{feature} needs boolean many.")
                contract = binding.get("contract", {})
                if not isinstance(contract, dict) or set(contract) - set(INPUT_FIELDS + REFERENCE_FIELDS):
                    raise ValueError(f"Unsupported native contract field for {name}.{feature}.")
                if binding.get("resource_role", "input-file") not in {"calibration", "prescription", "input-file"}:
                    raise ValueError(f"Unsupported resource role for {name}.{feature}.")
                if binding.get("satisfaction", "explicit") not in {"explicit", "core-system-clock"}:
                    raise ValueError(f"Unsupported satisfaction policy for {name}.{feature}.")
        for key in ("excluded_inputs", "excluded_references"):
            if not isinstance(definition.get(key, {}), dict) or any(
                not isinstance(reason, str) or not reason for reason in definition.get(key, {}).values()
            ):
                raise ValueError(f"{name}.{key} needs explicit exclusion reasons.")
        if "source_contract" in definition:
            source = definition["source_contract"]
            if not isinstance(source, dict) or set(source) != {"header", "sha256", "public_bases"}:
                raise ValueError(f"{name}.source_contract needs header, sha256 and public_bases.")
        for feature, annotation in definition.get("non_native_features", {}).items():
            if not isinstance(annotation, dict) or set(annotation) != {"role", "reason"} or not annotation["reason"]:
                raise ValueError(f"Invalid non-native feature annotation: {name}.{feature}.")
            if annotation["role"] not in {"observation", "display-port", "api-signature", "resource-link", "assembly-setting"}:
                raise ValueError(f"Unsupported non-native feature role: {name}.{feature}.")


def _catalog(value: Mapping[str, Any]) -> dict[str, Any]:
    payload = value.get("catalog", value)
    if not isinstance(payload, dict) or not isinstance(payload.get("model_types"), list):
        raise ValueError("Native catalog needs model_types and per-type models from glue-config catalog.")
    if not isinstance(payload.get("models"), list):
        raise ValueError("Native catalog has no models array; shallow inventories cannot verify schemas.")
    return payload


def audit_libraries(manifests: Sequence[Mapping[str, Any]], catalog: Mapping[str, Any], *,
                    baseline_catalog: Mapping[str, Any] | None = None,
                    snapshot: Mapping[str, Any] | None = None,
                    core_contract_version: str | None = None,
                    public_bases: Mapping[str, Sequence[str]] | None = None,
                    required_native_types: Sequence[str] = (),
                    reference_fixtures: Sequence[Mapping[str, str]] = ()) -> dict[str, Any]:
    """Return contract/coverage evidence, separately from concrete instance proof."""

    issues = []
    rows = []
    libraries = []

    def issue(code, message, *, definition=None, library_id="", severity="error", feature="",
              native_member="", expected=None, actual=None, element_id=""):
        definition = definition or {}
        issues.append(dict(severity=severity, code=code, message=message, library_id=library_id,
                           sysml_type=definition.get("sysml_type", ""), native_type=definition.get("native_type"),
                           element_id=element_id, feature=feature, native_member=native_member,
                           expected=expected, actual=actual))

    native = _catalog(catalog)
    native_version = catalog.get("core_version", native.get("core_version"))
    if native_version is not None and not isinstance(native_version, str):
        raise ValueError("Native core_version must be a version string.")
    if native_version and core_contract_version and native_version != core_contract_version:
        issue("runtime_version_override_mismatch", "The requested runtime version disagrees with the native catalog.",
              expected=core_contract_version, actual=native_version)
    runtime_version = native_version or core_contract_version
    schemas = {entry["type_name"]: entry for entry in native["models"]}
    known = set(native["model_types"])
    baseline = _catalog(baseline_catalog) if baseline_catalog is not None else None
    old_schemas = {entry["type_name"]: entry for entry in baseline["models"]} if baseline else {}
    by_name, owners, type_owners = {}, {}, {}
    for manifest in manifests:
        validate_manifest(manifest)
        library_id = manifest["library_id"]
        if library_id in owners:
            raise ValueError(f"Duplicate manifest library_id: {library_id}.")
        owners[library_id] = manifest
        for definition in manifest["definitions"]:
            if definition["sysml_type"] in by_name:
                raise ValueError(f"Duplicate definition: {definition['sysml_type']}.")
            by_name[definition["sysml_type"]] = definition
            type_owners[definition["sysml_type"]] = library_id

    snapshot_libraries = {}
    if snapshot is not None:
        if snapshot.get("schema") != "glue-cameo-semantic-snapshot-v1" or not isinstance(snapshot.get("libraries"), list):
            raise ValueError("Expected a versioned glue-cameo-semantic-snapshot-v1 libraries inventory.")
        for entry in snapshot["libraries"]:
            identity = entry["library_id"]
            if identity in snapshot_libraries:
                raise ValueError(f"Duplicate semantic library identity: {identity}.")
            snapshot_libraries[identity] = entry

    def semantic_present(entry):
        # The host pre-seeds configured manifests. An empty record with no
        # semantic identity does not establish that a library is in the project.
        return entry is not None and bool(entry.get("definitions") or entry.get("element_id"))

    active_libraries = set(owners)
    if snapshot is not None:
        active_libraries = {name for name, entry in snapshot_libraries.items()
                            if name in owners and semantic_present(entry)}
        used_types = {definition["sysml_type"] for entry in snapshot_libraries.values()
                      for definition in entry.get("definitions", []) if definition.get("used_in_composition")}
        for instance in snapshot.get("instances", []):
            used_types.update(instance.get("types", []))
        active_libraries.update(type_owners[name] for name in used_types if name in type_owners)
        pending = list(active_libraries)
        while pending:
            for dependency in owners[pending.pop()].get("dependencies", []):
                name = dependency["library_id"]
                if name in owners and name not in active_libraries:
                    active_libraries.add(name)
                    pending.append(name)

    # Keep this check in the normal CLI/plugin audit path, not merely a separate
    # source test. A direct isolated invocation also imports only this installed
    # package; it must not depend on a working-directory or PYTHONPATH module.
    if __package__:
        from .structure import check_structure
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from glue_cameo.structure import check_structure
    structure = check_structure([owners[name] for name in owners if name in active_libraries],
        catalog=catalog, public_bases=public_bases, required_native_types=required_native_types,
        reference_fixtures=reference_fixtures)
    structural_issues = {}
    for entry in structure['issues']:
        structural_issues.setdefault(entry['sysml_type'], []).append(entry)

    def effective(definition, key):
        return resolve_definition_bindings(definition, by_name, key)

    semantic_all = {entry["sysml_type"]: entry for library in snapshot_libraries.values()
                    for entry in library.get("definitions", [])}

    def semantic_features(definition, visiting=()):
        name = definition["sysml_type"]
        if name in visiting:
            raise ValueError(f"Cyclic semantic inheritance at {name}.")
        features = set(definition.get("features", []))
        for base in definition.get("bases", []):
            if base in semantic_all:
                features.update(semantic_features(semantic_all[base], (*visiting, name)))
        return features

    def compare_contract(actual, binding, definition, library_id, feature, member):
        for field, expected in binding.get("contract", {}).items():
            if field not in actual or actual[field] != expected:
                issue("native_contract_changed", f"Native {field} differs from the declared binding.",
                      definition=definition, library_id=library_id, feature=feature, native_member=member,
                      expected=expected, actual=actual.get(field))

    for library_id, manifest in owners.items():
        if library_id not in active_libraries:
            libraries.append(dict(library_id=library_id, version=manifest["version"], classification="glue",
                                  definitions=len(manifest["definitions"]), instance_exports_verified=0,
                                  status="not-in-snapshot-scope", semantic_status="not-audited"))
            continue
        begin = len(issues)
        if native_version is None:
            issue("runtime_version_unverified", "Native catalog does not identify its runtime version.",
                  library_id=library_id, severity="warning", expected=manifest["core_contract_version"], actual=runtime_version)
        if runtime_version and manifest["core_contract_version"] != runtime_version:
            issue("core_contract_version_changed", "The pinned Core contract version differs; review before adoption.",
                  library_id=library_id, expected=manifest["core_contract_version"], actual=runtime_version)
        for dependency in manifest.get("dependencies", []):
            found = owners.get(dependency["library_id"])
            if found is None or found["version"] != dependency["version"]:
                issue("binding_dependency_unavailable", "Required versioned binding library is unavailable.",
                      library_id=library_id, expected=dependency, actual=found and found["version"])
        semantic = snapshot_libraries.get(library_id)
        if snapshot is not None and not semantic_present(semantic):
            issue("semantic_library_missing", "Required library has no semantic definition or namespace identity in the supplied inventory.",
                  library_id=library_id)
        semantic_defs = {entry["sysml_type"]: entry for entry in (semantic or {}).get("definitions", [])}
        if semantic and semantic.get("version") != manifest["version"]:
            issue("semantic_library_version_changed", "Snapshot and binding library versions differ.", library_id=library_id,
                  expected=manifest["version"], actual=semantic.get("version"), element_id=semantic.get("element_id", ""))

        for definition in manifest["definitions"]:
            start = len(issues)
            name, native_type, role = (definition[key] for key in ("sysml_type", "native_type", "role"))
            semantic_def = semantic_defs.get(name)
            element_id = (semantic_def or {}).get("element_id", "")
            for entry in structural_issues.get(name, []):
                issue(entry['code'], "Native/semantic class or reference closure is incomplete or inconsistent.",
                      definition=definition, library_id=library_id, element_id=element_id,
                      native_member=entry.get('reference', ''), expected=entry.get('expected'),
                      actual=entry.get('actual', entry.get('base', entry.get('target', entry.get('provider')))))
            if semantic is not None:
                if semantic_def is None:
                    issue("semantic_definition_missing", "Bound definition is missing from the semantic library.",
                          definition=definition, library_id=library_id)
                else:
                    expected_bases = definition.get('semantic_bases', [])
                    # Standard SysML implicit bases have no native counterpart.
                    # All mapped component/contract bases must remain exact and
                    # ordered, even when inherited feature names happen to match.
                    actual_bases = [base for base in semantic_def.get('bases', []) if base in by_name]
                    compared_bases = [base for base in expected_bases if base in by_name]
                    if actual_bases != compared_bases:
                        issue('semantic_inheritance_changed', "Semantic direct bases differ from the component contract.",
                              definition=definition, library_id=library_id, element_id=element_id,
                              expected=compared_bases, actual=actual_bases)
                    expected_features = set(definition["inputs"]) | set(definition["references"])
                    expected_features.update(definition.get("non_native_features", {}))
                    resource = definition.get("external_inputs", {})
                    expected_features.update(resource[key] for key in
                                             ("uri_feature", "sha256_feature", "target_reference", "inputs_feature")
                                             if key in resource)
                    # '*' selects arbitrary owned parts in transparent
                    # assemblies; it is not a declared semantic feature name.
                    if definition.get("children") and definition["children"] != "*":
                        expected_features.add(definition["children"])
                    missing = expected_features - semantic_features(semantic_def)
                    if missing:
                        issue("semantic_features_missing", "Mapped features are missing from the semantic definition.",
                              definition=definition, library_id=library_id, element_id=element_id,
                              expected=sorted(expected_features), actual=semantic_def.get("features", []))
                    if role == "display-interface" and "Interfaces::BinaryInterface" not in semantic_def.get("bases", []):
                        issue("semantic_display_interface_changed", "Display interface no longer specializes BinaryInterface.",
                              definition=definition, library_id=library_id, element_id=element_id,
                              expected=["Interfaces::BinaryInterface"], actual=semantic_def.get("bases", []))

            schema = schemas.get(native_type)
            status = "compatible-contract"
            if role == "display-interface":
                status = "display-contract"
            elif role in {"transparent-assembly", "resource"} and native_type is None:
                status = "structural-contract"
            elif role in {"api", "container-mixin"}:
                # Raw APIs and implementation mixins are declared in Cameo only.
                # Their presence in a native factory/registration graph is irrelevant.
                status = "declared-api" if role == "api" else "declared-mixin"
            elif native_type not in known:
                issue("native_type_unavailable", "Native model factory type is absent from the selected library closure.",
                      definition=definition, library_id=library_id, element_id=element_id)
            elif schema is None:
                issue("native_schema_unavailable", "Native type exists, but its schema was not supplied; not verified.",
                      definition=definition, library_id=library_id)
            elif not schema.get("is_constructible", False):
                issue("native_not_constructible", "A model binding requires a constructible native type.",
                      definition=definition, library_id=library_id)
            else:
                for kind in ("inputs", "references"):
                    if not isinstance(schema.get(kind), list):
                        issue("native_schema_incomplete", f"Native {kind} schema is unavailable.",
                              definition=definition, library_id=library_id)
                actual_input_names = {entry["path"] for entry in schema.get("inputs", [])}
                for member in definition.get("absent_inputs", []):
                    if member in actual_input_names:
                        issue("removed_input_reappeared", "Native subclass no longer removes the declared base input.",
                              definition=definition, library_id=library_id, native_member=member)
                if schema.get("library") != definition["library"]:
                    issue("native_library_changed", "Native type is owned by a different library.", definition=definition,
                          library_id=library_id, expected=definition["library"], actual=schema.get("library"))
                for kind, member_key in (("inputs", "path"), ("references", "name")):
                    actual_members = {entry["path"]: entry for entry in schema.get(kind, [])}
                    mappings = effective(definition, kind)
                    exclusions = effective(definition, "excluded_" + kind)
                    mapped_members = set()
                    for feature, binding in mappings.items():
                        member = binding[member_key]
                        mapped_members.add(member)
                        actual = actual_members.get(member)
                        if actual is None:
                            issue("native_member_unavailable", "Mapped native member is unavailable.",
                                  definition=definition, library_id=library_id, feature=feature, native_member=member)
                            continue
                        compare_contract(actual, binding, definition, library_id, feature, member)
                        if kind == "inputs" and "units" in binding:
                            if binding["units"] not in set(actual.get("available_units", [])) | {actual.get("io_units")}:
                                issue("native_units_incompatible", "The declared numeric unit is not accepted natively.",
                                      definition=definition, library_id=library_id, feature=feature,
                                      native_member=member, expected=binding["units"], actual=actual.get("available_units", []))
                        if kind == "references" and actual.get("is_collection") != binding["many"]:
                            issue("native_reference_multiplicity_changed", "Single/collection reference shape differs.",
                                  definition=definition, library_id=library_id, feature=feature, native_member=member,
                                  expected=binding["many"], actual=actual.get("is_collection"))
                    for member, actual in actual_members.items():
                        if actual.get("required") and member not in mapped_members:
                            if member in exclusions:
                                issue("required_member_excluded", "Required native member is intentionally outside this facade; no generic instance proof.",
                                      definition=definition, library_id=library_id, native_member=member,
                                      severity="warning", actual=exclusions[member])
                            else:
                                issue("required_member_unmapped", "Required native member has no semantic mapping.",
                                      definition=definition, library_id=library_id, native_member=member)

                old = old_schemas.get(native_type)
                if baseline is not None and old is None:
                    issue("baseline_type_unavailable", "No previous type schema is available for upgrade comparison.",
                          definition=definition, library_id=library_id, severity="warning")
                elif old is not None:
                    for field in ("is_constructible", "supports_outputs", "outputs", "output_groups"):
                        if old.get(field) != schema.get(field):
                            issue("native_type_contract_changed", f"Native {field} differs from the reviewed baseline.",
                                  definition=definition, library_id=library_id,
                                  expected=old.get(field), actual=schema.get(field))
                    for kind, fields in (("inputs", INPUT_FIELDS), ("references", REFERENCE_FIELDS)):
                        before = {entry["path"]: entry for entry in old.get(kind, [])}
                        after = {entry["path"]: entry for entry in schema.get(kind, [])}
                        for member in sorted(before.keys() - after.keys()):
                            issue("native_member_removed", "A member in the reviewed baseline was removed.",
                                  definition=definition, library_id=library_id, native_member=member)
                        for member in sorted(after.keys() - before.keys()):
                            issue("native_member_added", "A native member was added after the reviewed baseline.",
                                  definition=definition, library_id=library_id, native_member=member,
                                  severity="error" if after[member].get("required") else "info", actual=after[member])
                        for member in sorted(before.keys() & after.keys()):
                            for field in fields:
                                if before[member].get(field) != after[member].get(field):
                                    issue("native_default_changed" if field == "current_value" else "native_schema_changed",
                                          f"Native {field} differs from the reviewed constructor-schema baseline.",
                                          definition=definition, library_id=library_id, native_member=member,
                                          expected=before[member].get(field), actual=after[member].get(field))
            errors = sum(entry["severity"] == "error" for entry in issues[start:])
            if errors:
                status = "incompatible"
            rows.append(dict(library_id=library_id, sysml_type=name, native_type=native_type, role=role,
                             element_id=element_id, contract_status=status, instance_status="unverified",
                             source_fingerprint="provided" if definition.get("source_contract") else "not-provided",
                             issues=len(issues) - start))

        for name, entry in semantic_defs.items():
            if name not in by_name:
                issue("semantic_definition_unmapped", "Definition has no declared native or structural mapping.",
                      library_id=library_id, element_id=entry.get("element_id", ""), actual=name,
                      severity="error" if entry.get("used_in_composition") else "warning")
        libraries.append(dict(library_id=library_id, version=manifest["version"], classification="glue",
                              definitions=len(manifest["definitions"]), instance_exports_verified=0,
                              status="incompatible" if any(entry["severity"] == "error" for entry in issues[begin:])
                              else "compatible-contract", semantic_status="checked" if semantic else "not-provided"))

    for library_id, semantic in snapshot_libraries.items():
        if library_id in owners:
            continue
        classification = semantic.get("classification", "unmapped")
        unrelated = classification == "non-glue"
        libraries.append(dict(library_id=library_id, version=semantic.get("version"), classification=classification,
                              definitions=len(semantic.get("definitions", [])), instance_exports_verified=0,
                              status="not-applicable" if unrelated else "unmapped", semantic_status="inventoried"))
        if not unrelated:
            issue("library_unmapped", "Reachable library has no versioned binding manifest; coverage is unavailable.",
                  library_id=library_id, element_id=semantic.get("element_id", ""))
    for entry in structural_issues.get(None, []):
        issue(entry['code'], "The qualified native scope contains an unmapped class or reference owner.",
              actual=entry.get('required_native_type', entry.get('owner', entry.get('provider'))))
    return dict(schema="glue-cameo-audit-v1", valid=not any(entry["severity"] == "error" for entry in issues),
                core_contract_version=runtime_version, runtime_version_verified=bool(native_version),
                runtime_version_source="native-catalog" if native_version else "caller-declared" if runtime_version else "unavailable",
                baseline_compared=baseline is not None,
                semantic_snapshot_checked=snapshot is not None, instance_exports_verified=0,
                structural_contract=structure, libraries=libraries, definitions=rows, issues=issues)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Cameo/Glue contracts without constructing or running models.")
    parser.add_argument("--manifest", action="append", required=True, type=Path)
    parser.add_argument("--catalog", required=True, type=Path)
    parser.add_argument("--baseline-catalog", type=Path)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--core-contract-version")
    parser.add_argument("--public-bases", type=Path,
                        help="Independent fully qualified public C++ base observations as a JSON type-to-array mapping.")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    try:
        inputs = [*args.manifest, args.catalog, args.baseline_catalog, args.snapshot, args.public_bases]
        if args.report and args.report.resolve() in {path.resolve() for path in inputs if path is not None}:
            raise ValueError("Audit --report must not overwrite a manifest, catalog, or semantic snapshot.")
        result = audit_libraries([load(path) for path in args.manifest], load(args.catalog),
                                baseline_catalog=load(args.baseline_catalog) if args.baseline_catalog else None,
                                snapshot=load(args.snapshot) if args.snapshot else None,
                                core_contract_version=args.core_contract_version,
                                public_bases=load(args.public_bases) if args.public_bases else None)
        if args.report:
            args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        result = {"schema": "glue-cameo-audit-v1", "valid": False,
                  "issues": [{"severity": "error", "code": "audit_input_error", "message": str(error)}]}
    print(json.dumps(result))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
