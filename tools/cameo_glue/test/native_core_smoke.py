"""Resolved semantic Core instance -> Core XML -> ordinary native execution.

This boundary check loads no Models or Optics libraries and needs no Cameo SDK
or licensed session. The request comes from the Java semantic mapper fixture.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree


def _run(command: Path, arguments: list[str], output: Path, name: str) -> dict:
    argv = [str(command.resolve()), *arguments]
    if sys.platform == "win32" and command.suffix.lower() == ".cmd":
        argv = ["cmd", "/d", "/c", *argv]
    result = subprocess.run(argv, text=True, capture_output=True, timeout=30, cwd=output)
    (output / f"{name}.stdout.log").write_text(result.stdout, encoding="utf-8")
    (output / f"{name}.stderr.log").write_text(result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"{name} failed ({result.returncode}); see saved stdout/stderr.")
    return json.loads(result.stdout) if name != "run" else {}


def run_smoke(request_file: Path, configuration_cli: Path, output: Path,
              runner: Path | None = None) -> dict:
    request_file, configuration_cli = request_file.resolve(), configuration_cli.resolve()
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="run-", dir=output))
    request = json.loads(request_file.read_text(encoding="utf-8"))
    if request.get("libraries") or request.get("library_paths"):
        raise ValueError("Core-only proof must not declare extension libraries or product paths.")
    xml_path = output / "core.xml"
    export = _run(configuration_cli,
                  ["export", "--request", str(request_file), "--output", str(xml_path),
                   "--report", str(output / "export-report.json"), "--simple"], output, "export")
    if not export.get("valid") or not export.get("roundtrip", {}).get("verified"):
        raise AssertionError("Core did not verify the native configuration round trip.")
    expected = {
        "fixture/core": "glue::Executor",
        "fixture/core/system": "glue::System",
        "fixture/core/system/objects": "glue::Subsystem",
        "fixture/core/system/objects/timer": "glue::OrderObject",
    }
    object_map = export["object_map"]
    for source_id, native_type in expected.items():
        if object_map[source_id]["type_name"] != native_type:
            raise AssertionError(f"Core lost the semantic identity/type for {source_id}.")
    document = ElementTree.fromstring("<document>" + xml_path.read_text(encoding="utf-8").split("?>", 1)[-1]
                                      + "</document>")
    objects = [*document.iter("executor"), *document.iter("simobj")]
    if {node.get("type") for node in objects} != set(expected.values()):
        raise AssertionError("Core-only XML contains missing or unexpected model types.")
    system = next(node for node in objects if node.get("type") == "glue::System")
    for name, value, units in (("rate", 10., "Hz"), ("tstart", 0., "s"), ("tstop", .2, "s")):
        element = system.find("inputs/" + name)
        if element is None or float(element.text) != value or element.get("units") != units:
            raise AssertionError(f"Core-only XML changed System {name} or its units.")
    runner = runner or configuration_cli.with_name("gluecli.cmd" if sys.platform == "win32" else "gluecli")
    _run(runner, ["-i", str(xml_path), "-o", str(output / "run")], output, "run")
    catalog = _run(configuration_cli, ["catalog", "--no-schemas"], output, "catalog")
    return {
        "schema": "glue-cameo-native-core-proof-v1", "valid": True,
        "boundary": "resolved-Core-snapshot-to-Core-XML-to-native-run",
        "live_cameo_verified": False, "native_roundtrip_verified": True,
        "request_sha256": hashlib.sha256(request_file.read_bytes()).hexdigest(),
        "source_ids_verified": sorted(expected), "object_map": object_map,
        "core_version": catalog.get("core_version"), "simulated_seconds": .2,
        "extension_libraries_required": [], "output": str(output),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--configuration-cli", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--runner", type=Path)
    args = parser.parse_args()
    try:
        report = run_smoke(args.request, args.configuration_cli, args.output, args.runner)
    except (OSError, ValueError, KeyError, TypeError, AssertionError, RuntimeError,
            subprocess.TimeoutExpired, StopIteration) as error:
        report = {"schema": "glue-cameo-native-core-proof-v1", "valid": False,
                  "live_cameo_verified": False, "message": str(error)}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "proof.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
