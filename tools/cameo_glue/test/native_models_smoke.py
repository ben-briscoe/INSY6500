"""Java semantic mapping -> Core XML -> bounded cross-library native execution.

This fixture uses a stationary platform and an attached optical frame. It proves
Core/Models/Optics composition and reference preservation, not live Cameo behavior
or optical physics accuracy. No campaign or remote process is launched.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree


ROOT = Path(__file__).resolve().parents[1]


def run(argv: list[str], directory: Path, name: str, *, timeout: int = 60) -> str:
    completed = subprocess.run(argv, cwd=directory, capture_output=True, text=True, timeout=timeout)
    (directory / (name + ".stdout.log")).write_text(completed.stdout, encoding="utf-8")
    (directory / (name + ".stderr.log")).write_text(completed.stderr, encoding="utf-8")
    if completed.returncode:
        raise RuntimeError(f"{name} failed ({completed.returncode}); see {directory / (name + '.stderr.log')}")
    return completed.stdout


def native_command(command: Path, *arguments: str) -> list[str]:
    values = [str(command.resolve()), *arguments]
    return ["cmd", "/d", "/c", *values] if os.name == "nt" and command.suffix.lower() == ".cmd" else values


def smoke(configuration_cli: Path, library_paths: list[Path], output: Path, *,
          jdk: Path | None = None, bindings_directory: Path | None = None,
          snapshot: Path | None = None, runner: Path | None = None) -> dict:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="run-", dir=output))
    bindings_directory = (bindings_directory or ROOT / "bindings").resolve()
    snapshot = (snapshot or ROOT / "test/fixtures/models-platform-instance.json").resolve()
    compile_command = [sys.executable, str(ROOT / "java/build_plugin.py"), "--pure-tests",
                       "--output", str(directory / "java")]
    if jdk is not None:
        compile_command.extend(["--jdk", str(jdk.resolve())])
    compiled = json.loads(run(compile_command, directory, "compile", timeout=180))
    receipt = json.loads(Path(compiled["receipt"]).read_text(encoding="utf-8"))
    if receipt["compile_status"] != "passed" or receipt["contract_test_status"] != "passed":
        raise AssertionError("The Java semantic mapping checks did not pass.")
    compiled_root = Path(compiled["output"])
    java = Path(receipt["javac"]).with_name("java.exe" if os.name == "nt" else "java")
    request_file = directory / "models-platform-request.json"
    mapping = [str(java), "-classpath", os.pathsep.join(map(str, [compiled_root / "classes",
                                                               compiled_root / "test-classes"])),
               "org.radiance.glue.cameo.SemanticFixtureExport", "--snapshot", str(snapshot),
               "--output", str(request_file)]
    for name in ("glue-core.json", "glue-models-api.json", "glue-optics.json"):
        mapping.extend(["--manifest", str(bindings_directory / name)])
    for path in library_paths:
        mapping.extend(["--library-path", str(path.resolve())])
    run(mapping, directory, "map")
    request = json.loads(request_file.read_text(encoding="utf-8"))
    expected_libraries = {"Platform", "glue_optics_models", "glue_optics"}
    if set(request["libraries"]) != expected_libraries:
        raise AssertionError("The mapper did not discover exactly the consumer's native libraries.")
    xml = directory / "models-platform.xml"
    exported = json.loads(run(native_command(configuration_cli, "export", "--request", str(request_file),
                                            "--output", str(xml), "--report", str(directory / "export-report.json"),
                                            "--simple"), directory, "export"))
    if not exported.get("valid") or not exported.get("roundtrip", {}).get("verified"):
        raise AssertionError("Core did not verify the mapped configuration round trip.")
    expected_types = {
        "fixture/models-platform": "glue::Executor",
        "fixture/models-platform/system": "glue::System",
        "fixture/models-platform/system/stationary": "glue::models::platform::Stationary",
        "fixture/models-platform/system/platformState": "glue::optics::integrations::models::PlatformStateProvider",
        "fixture/models-platform/system/sensorFrame": "glue::optics::objects::AttachedFrame",
    }
    object_map = exported["object_map"]
    for source_id, native_type in expected_types.items():
        if object_map[source_id]["type_name"] != native_type:
            raise AssertionError("Native object identity/type changed: " + source_id)
    document = ElementTree.fromstring("<document>" + xml.read_text(encoding="utf-8").split("?>", 1)[-1]
                                      + "</document>")
    objects = {node.get("type"): node for node in document.iter("simobj")}
    platform = objects["glue::models::platform::Stationary"]

    def native_value(node, name, expected, units=None):
        value = node.find("inputs/" + name)
        if value is None or (units is not None and value.get("units") != units):
            raise AssertionError("Missing input or wrong units: " + name)
        if isinstance(expected, (int, float)):
            if float(value.text) != expected:
                raise AssertionError("Native input changed: " + name)
        elif (value.text or "").strip() != expected:
            raise AssertionError("Native input changed: " + name)

    for name, value, units in (("order", 1, None), ("rate", 10, "Hz"), ("tstart", 0, "s"),
                               ("tstop", .2, "s"), ("initOrder", 1, None)):
        native_value(platform, name, value, units)
    native_value(platform, "enableProfiling", "false")
    native_value(platform, "frame", "ENU")

    def native_vector(node, name, expected, units):
        value = node.find("inputs/" + name)
        if value is None or value.get("units") != units:
            raise AssertionError("Missing vector or wrong units: " + name)
        actual = [float(part) for part in (value.text or "").strip("{} \n").split(",")]
        if actual != list(expected):
            raise AssertionError("Native vector changed: " + name)

    native_vector(platform, "position", (1., 2., 3.), "m")
    native_vector(platform, "orientation", (0., 0., 0.), "rad")
    root_id = "fixture/models-platform/system/"
    platform_name = object_map[root_id + "stationary"]["native_name"]
    state_name = object_map[root_id + "platformState"]["native_name"]
    state = objects["glue::optics::integrations::models::PlatformStateProvider"]
    attached = objects["glue::optics::objects::AttachedFrame"]
    native_vector(attached, "position", (.1, .2, .3), "m")
    native_vector(attached, "rotation", (0., 0., 0.), "rad")
    if (state.findtext("references/platform") or "").strip() != platform_name:
        raise AssertionError("Models platform reference lost its semantic target.")
    if (attached.findtext("references/parentState") or "").strip() != state_name:
        raise AssertionError("Attached-frame reference lost its shared platform-state target.")
    runner = runner or configuration_cli.with_name("gluecli.cmd" if os.name == "nt" else "gluecli")
    run_directory = directory / "run"
    run(native_command(runner, "-i", str(xml), "-o", str(run_directory)), directory, "run")
    output_file = run_directory.joinpath(*platform_name.split(".")).with_suffix(".csv")
    with output_file.open(newline="", encoding="utf-8") as stream:
        rows = [{name.strip(): value for name, value in row.items()} for row in csv.DictReader(stream)]
    times = sorted({float(row["elapsedTime"]) for row in rows if float(row["elapsedTime"]) >= 0})
    if times != [0., .1, .2]:
        raise AssertionError("The stationary platform did not execute at its inherited 10 Hz rate through 0.2 s.")
    for row in rows:
        for prefix, expected in (("posENU", (1., 2., 3.)), ("posECEF", (6378140., 1., 2.))):
            for index, value in enumerate(expected):
                if not math.isclose(float(row[f"{prefix}[{index}]"]), value, rel_tol=0, abs_tol=1.e-8):
                    raise AssertionError("Stationary platform output lost its configured physical position.")
    proof = {
        "schema": "glue-cameo-cross-library-proof-v1", "valid": True,
        "boundary": "resolved-semantic-fixture-to-Java-RequestMapper-to-Core-XML-to-native-run",
        "live_cameo_verified": False, "native_roundtrip_verified": True,
        "source_ids_verified": sorted(expected_types), "libraries": sorted(expected_libraries),
        "stationary_sample_times_s": times, "simulated_seconds": .2,
        "stationary_position_ENU_m": [1., 2., 3.], "stationary_position_ECEF_m": [6378140., 1., 2.],
        "request_sha256": hashlib.sha256(request_file.read_bytes()).hexdigest(),
        "java_receipt": compiled["receipt"], "output": str(directory),
    }
    (directory / "proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    return proof


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configuration-cli", type=Path, required=True)
    parser.add_argument("--library-path", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--jdk", type=Path)
    parser.add_argument("--bindings-directory", type=Path)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--runner", type=Path)
    args = parser.parse_args()
    try:
        proof = smoke(args.configuration_cli, args.library_path, args.output, jdk=args.jdk,
                      bindings_directory=args.bindings_directory, snapshot=args.snapshot, runner=args.runner)
    except (OSError, ValueError, KeyError, TypeError, AssertionError, RuntimeError,
            subprocess.SubprocessError, StopIteration) as error:
        proof = {"schema": "glue-cameo-cross-library-proof-v1", "valid": False, "message": str(error)}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(proof))
    return 0 if proof["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
