"""Populate/check authored bindings using native metadata, never SysML evaluation."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .audit import INPUT_FIELDS, REFERENCE_FIELDS, audit_libraries, resolve_definition_bindings, validate_manifest


def generate_manifest(authored: Mapping[str, Any], catalog: Mapping[str, Any], *,
                      source_file: Path,
                      dependencies: Sequence[Mapping[str, Any]] = ()) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return a candidate from an explicit mapping and verified source identity.

    Native type names, roles, attribute/reference mappings, units and exclusions
    are authored inputs. Observed constructor metadata enriches those mappings;
    it does not invent missing mappings or silently approve an upgrade baseline.
    """

    if authored.get("schema") != "glue-cameo-authored-types-v1":
        raise ValueError("Expected glue-cameo-authored-types-v1 authored mapping.")
    unknown = set(authored) - {"schema", "source_model", "binding", "unresolved_types"}
    if unknown:
        raise ValueError(f"Unsupported authored mapping fields: {sorted(unknown)}.")
    unresolved = authored.get("unresolved_types", [])
    if unresolved:
        names = ", ".join(entry["sysml_type"] for entry in unresolved)
        raise ValueError(f"Mapping is not ready; resolve these explicitly listed types first: {names}.")
    source = authored["source_model"]
    actual_digest = hashlib.sha256(source_file.read_bytes()).hexdigest()
    if actual_digest != source["sha256"]:
        raise ValueError("Source model digest differs from the reviewed authored mapping.")
    manifest = copy.deepcopy(authored["binding"])
    validate_manifest(manifest)
    payload = catalog.get("catalog", catalog)
    runtime_version = catalog.get("core_version", payload.get("core_version"))
    if runtime_version != manifest["core_contract_version"]:
        raise ValueError("Native catalog must identify the exact authored Core contract version.")
    models = {entry["type_name"]: entry for entry in payload.get("models", [])}
    definitions = {entry["sysml_type"]: entry for library in [*dependencies, manifest]
                   for entry in library["definitions"]}
    # Resolve before enrichment so a parent's observed constructor defaults are
    # not misinterpreted as authored requirements for its concrete subclasses.
    authored_members = {name: {kind: copy.deepcopy(resolve_definition_bindings(definition, definitions, kind))
                              for kind in ("inputs", "references")}
                        for name, definition in definitions.items()}

    for definition in manifest["definitions"]:
        if definition["role"] != "model":
            continue
        native = models.get(definition["native_type"])
        if native is None or not native.get("is_constructible"):
            raise ValueError(f"Native schema is unavailable for {definition['sysml_type']}.")
        for kind, key, fields in (("inputs", "path", INPUT_FIELDS), ("references", "name", REFERENCE_FIELDS)):
            members = {entry["path"]: entry for entry in native.get(kind, [])}
            definition[kind] = authored_members[definition["sysml_type"]][kind]
            for feature, binding in definition[kind].items():
                member = members.get(binding[key])
                if member is None:
                    raise ValueError(f"Mapped native {kind} member is absent: {definition['sysml_type']}.{feature}.")
                for field, expected in binding.get("contract", {}).items():
                    if member.get(field) != expected:
                        raise ValueError(f"Authored {field} changed for {definition['sysml_type']}.{feature}; review before regeneration.")
                if kind == "inputs" and "units" not in binding and member.get("has_units"):
                    binding["units"] = member["io_units"]
                binding["contract"] = {field: copy.deepcopy(member[field]) for field in fields if field in member}

    report = audit_libraries([*dependencies, manifest], catalog)
    if not report["valid"]:
        messages = "; ".join(entry["message"] for entry in report["issues"] if entry["severity"] == "error")
        raise ValueError("Candidate failed native contract validation: " + messages)
    report.update(candidate_only=True, source_model={"uri": source["uri"], "sha256": actual_digest},
                  baseline_adopted=False)
    return manifest, report


def check_manifest(authored: Mapping[str, Any], manifest: Mapping[str, Any], catalog: Mapping[str, Any], *,
                   source_file: Path, dependencies: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Check a saved manifest without replacing it or adopting changed defaults."""

    candidate, report = generate_manifest(authored, catalog, source_file=source_file, dependencies=dependencies)
    if candidate != manifest:
        report["valid"] = False
        report["issues"].append({"severity": "error", "code": "saved_manifest_differs",
                                 "message": "Saved manifest differs from the authored/native candidate; review it explicitly."})
    return report


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Author native binding contracts from an explicit mapping, without parsing SysML.")
    parser.add_argument("action", choices=("generate", "check"))
    parser.add_argument("--mapping", required=True, type=Path)
    parser.add_argument("--catalog", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="New candidate manifest for generate.")
    parser.add_argument("--manifest", type=Path, help="Saved manifest to verify with check.")
    parser.add_argument("--dependency-manifest", action="append", default=[], type=Path,
                        help="Imported versioned binding manifest; repeatable.")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    try:
        if (args.action == "generate" and args.output is None) or (args.action == "check" and args.manifest is None):
            raise ValueError("generate needs --output; check needs --manifest.")
        authored = json.loads(args.mapping.read_text(encoding="utf-8"))
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        dependencies = [json.loads(path.read_text(encoding="utf-8")) for path in args.dependency_manifest]
        source_file = (args.mapping.parent / authored["source_model"]["uri"]).resolve()
        protected = {path.resolve() for path in (args.mapping, args.catalog, args.manifest, source_file,
                                                 *args.dependency_manifest) if path is not None}
        if args.output and args.output.resolve() in protected:
            raise ValueError("Candidate output must not overwrite source, mapping, catalog or saved manifest.")
        if args.report and args.report.resolve() in protected | ({args.output.resolve()} if args.output else set()):
            raise ValueError("Report must not overwrite any input or candidate manifest.")
        if args.action == "generate":
            manifest, report = generate_manifest(authored, catalog, source_file=source_file, dependencies=dependencies)
            text = json.dumps(manifest, indent=2) + "\n"
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(text)
            report["output"] = str(args.output)
        else:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            report = check_manifest(authored, manifest, catalog, source_file=source_file, dependencies=dependencies)
        if args.report:
            args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        report = {"schema": "glue-cameo-audit-v1", "valid": False, "candidate_only": True,
                  "issues": [{"severity": "error", "code": "authoring_error", "message": str(error)}]}
    print(json.dumps(report))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
