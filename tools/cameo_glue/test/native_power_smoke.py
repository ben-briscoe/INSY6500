"""Resolved-snapshot -> Core XML -> ordinary native Power simulation proof.

Supply a freshly emitted Java mapper request and explicit native tool/library
locations. This is not a live-Cameo test and does not implement any physics.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree


def _run(command: Path, arguments: list[str], output: Path, name: str) -> subprocess.CompletedProcess:
    argv = [str(command.resolve()), *arguments]
    if sys.platform == "win32" and command.suffix.lower() == ".cmd":
        argv = ["cmd", "/c", *argv]
    result = subprocess.run(argv, text=True, capture_output=True, timeout=30, cwd=output)
    (output / f"{name}.stdout.log").write_text(result.stdout, encoding="utf-8")
    (output / f"{name}.stderr.log").write_text(result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"{name} failed ({result.returncode}); see its saved stdout/stderr.")
    return result


def _close(actual: float, expected: float, label: str) -> None:
    if not math.isclose(actual, expected, rel_tol=1.e-9, abs_tol=1.e-8):
        raise AssertionError(f"{label}: expected {expected}, got {actual}.")


def _rows(path: Path) -> list[dict[str, float]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return [{name.strip(): float(value) for name, value in row.items()} for row in csv.DictReader(stream)]


def run_smoke(request_file: Path, configuration_cli: Path, power_library_dir: Path,
              output: Path, runner: Path | None = None) -> dict:
    """Run the canonical one-second fixture and retain all boundary evidence."""

    request_file, configuration_cli = request_file.resolve(), configuration_cli.resolve()
    output, power_library_dir = output.resolve(), power_library_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="run-", dir=output))
    request = json.loads(request_file.read_text(encoding="utf-8"))
    request.setdefault("library_paths", []).append(str(power_library_dir))
    if "Power" not in request.get("libraries", []):
        raise ValueError("The supplied request must explicitly declare the native Power library.")
    prepared = output / "power-request.json"
    prepared.write_text(json.dumps(request, indent=2) + "\n", encoding="utf-8")
    xml_path = output / "power.xml"
    exported = _run(configuration_cli, ["export", "--request", str(prepared), "--output", str(xml_path),
                                       "--report", str(output / "export-report.json")], output, "export")
    export = json.loads(exported.stdout)
    if not export.get("valid") or not export.get("roundtrip", {}).get("verified"):
        raise AssertionError("Core did not verify the native configuration round trip.")
    object_map = export["object_map"]

    def source_ids(node):
        values = {node["id"]} if "id" in node else set()
        for key in ("systems", "children", "objects", "models"):
            for child in node.get(key, []):
                values.update(source_ids(child))
        return values

    expected_ids = source_ids(request) | source_ids(request.get("executor", {}))
    if not expected_ids.issubset(object_map):
        raise AssertionError("Core's native object map lost source semantic IDs.")
    supply_id = next(key for key, entry in object_map.items()
                     if entry["type_name"] == "glue::models::power::Battery")
    demand_id = next(key for key, entry in object_map.items()
                     if entry["type_name"] == "glue::models::power::ConstantCurrentLoad")
    supply_name, demand_name = (object_map[key]["native_name"] for key in (supply_id, demand_id))
    document = ElementTree.fromstring("<document>" + xml_path.read_text(encoding="utf-8").split("?>", 1)[-1]
                                      + "</document>")
    instances = list(document.iter("simobj"))
    supply = next(node for node in instances if node.get("type") == "glue::models::power::Battery")
    demand = next(node for node in instances if node.get("type") == "glue::models::power::ConstantCurrentLoad")
    system = next(node for node in instances if node.get("type") == "glue::System")
    if any(node.get("type") == "glue::Clock" for node in instances):
        raise AssertionError("Implicit default-clock preparation leaked a Clock object into authored XML.")

    def value(node, name, units=None):
        element = node.find("inputs/" + name)
        if element is None:
            raise AssertionError(f"Missing native input: {name}.")
        if units is not None and element.get("units") != units:
            raise AssertionError(f"Wrong native units for {name}: {element.get('units')}.")
        return float(element.text)

    _close(value(system, "rate", "Hz"), 10., "system-controlled frame rate")
    _close(value(system, "tstart", "s"), 0., "system-controlled start time")
    _close(value(system, "tstop", "s"), 1., "system-controlled stop time")
    _close(value(supply, "capacity", "J"), 1500., "battery capacity")
    _close(value(supply, "voltage", "V"), 150., "battery voltage")
    _close(value(demand, "current", "A"), 10., "load current")
    _close(value(demand, "order"), 1., "load execution order")
    _close(value(supply, "order"), 2., "battery execution order")
    _close(value(demand, "initOrder"), 1., "load effective initialization order")
    _close(value(supply, "initOrder"), 2., "battery effective initialization order")
    if (demand.findtext("references/battery") or "").strip() != supply_name:
        raise AssertionError("The emitted load reference lost its source semantic target.")
    if (supply.findtext("references/loads/_0") or "").strip() != demand_name:
        raise AssertionError("The emitted battery collection lost its source semantic target/order.")

    runner = runner or configuration_cli.with_name("gluecli.cmd" if sys.platform == "win32" else "gluecli")
    run_dir = output / "run"
    _run(runner, ["-i", str(xml_path), "-o", str(run_dir)], output, "run")
    supply_rows = _rows(run_dir.joinpath(*supply_name.split(".")).with_suffix(".csv"))
    demand_rows = _rows(run_dir.joinpath(*demand_name.split(".")).with_suffix(".csv"))
    if not supply_rows or not demand_rows:
        raise AssertionError("Native Power outputs were not recorded.")
    for row in demand_rows:
        _close(row["power"], 1500., "native load power = V * I")
    _close(supply_rows[0]["soc_J"], 1500., "initial battery energy")
    _close(supply_rows[-1]["elapsedTime"], 1., "last battery sample time")
    _close(supply_rows[-1]["soc"], value(supply, "minSoC"), "battery lower state-of-charge bound")
    _close(supply_rows[-1]["soc_J"], value(supply, "capacity") * value(supply, "minSoC"),
           "final battery energy floor")
    runtime = json.loads(_run(configuration_cli, ["catalog", "--no-schemas"], output, "core-catalog").stdout)
    return {
        "schema": "glue-cameo-native-power-proof-v1", "valid": True,
        "boundary": "resolved-snapshot-to-Core-to-native-run", "live_cameo_verified": False,
        "request_sha256": hashlib.sha256(request_file.read_bytes()).hexdigest(),
        "output": str(output), "source_ids_verified": sorted(expected_ids),
        "core_version": runtime.get("core_version"), "native_roundtrip_verified": True,
        "simulated_seconds": 1., "timing_source": "authored-System-with-implicit-default-clock",
        "demand_power_W": 1500.,
        "initial_energy_J": supply_rows[0]["soc_J"], "final_energy_J": supply_rows[-1]["soc_J"],
        "final_soc": supply_rows[-1]["soc"],
        "rates_Hz": {node.get("name"): value(node, "rate", "Hz")
                     for node in instances if node.find("inputs/rate") is not None},
        "supply_sample_times_s": sorted({row["elapsedTime"] for row in supply_rows if row["elapsedTime"] >= 0}),
        "object_map": object_map,
        "qualification": "Existing Power-model integration fixture, not validation of a physical battery or live Cameo session.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--configuration-cli", required=True, type=Path)
    parser.add_argument("--power-library-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="Evidence root; each run uses a new private subdirectory.")
    parser.add_argument("--runner", type=Path, help="Native Glue runner; defaults to gluecli beside glue-config.")
    args = parser.parse_args()
    try:
        report = run_smoke(args.request, args.configuration_cli, args.power_library_dir, args.output, args.runner)
    except (OSError, ValueError, KeyError, TypeError, AssertionError, RuntimeError,
            subprocess.TimeoutExpired, StopIteration) as error:
        print(json.dumps({"schema": "glue-cameo-native-power-proof-v1", "valid": False,
                          "live_cameo_verified": False, "message": str(error)}))
        return 1
    (args.output / "proof.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (Path(report["output"]) / "proof.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
