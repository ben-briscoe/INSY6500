#!/usr/bin/env python3
"""Check the relocated Cameo client assets and their installed contract auditor.

This check does not compile the vendor plugin, inspect a live Cameo model, or
execute a Glue simulation. Native contract proof requires an explicit Core CLI.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


REQUIRED_ASSETS = (
    "library/GlueCore.sysml",
    "bindings/glue-core.json",
    "bindings/schema.json",
    "python/glue_cameo/__init__.py",
    "python/glue_cameo/audit.py",
    "python/glue_cameo/structure.py",
    "java/build_plugin.py",
    "java/plugin.xml",
    "java/src/org/radiance/glue/cameo/RuntimeSettings.java",
    "java/src/org/radiance/glue/cameo/sdk/Refresh1SemanticAdapter.java",
)


def _run(command: list[str], working_directory: Path) -> dict:
    environment = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"):
        environment.pop(name, None)
    completed = subprocess.run(command, cwd=working_directory, env=environment,
                               capture_output=True, text=True, timeout=60)
    try:
        response = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Installed command did not return JSON: {completed.stderr.strip()}") from error
    if completed.returncode or not isinstance(response, dict) or not response.get("valid"):
        raise RuntimeError(f"Installed command failed: {response}")
    return response


def check_installation(root: Path, output: Path, core_cli: Path | None = None) -> dict:
    """Check only the supplied installed tree; never search a source checkout."""

    root = root.resolve()
    output = output.resolve()
    checked_assets = []
    for name in REQUIRED_ASSETS:
        asset = root / name
        if not asset.is_file() or not asset.resolve().is_relative_to(root):
            raise RuntimeError(f"Installed Cameo asset is missing or points outside its package: {asset}")
        if not asset.stat().st_size:
            raise RuntimeError(f"Installed Cameo asset is empty: {asset}")
        if asset.suffix == ".json":
            json.loads(asset.read_text(encoding="utf-8"))
        checked_assets.append(name)

    report = {
        "schema": "glue-cameo-installed-check-v1",
        "status": "assets-only",
        "assets_verified": True,
        "assets": checked_assets,
        "installed_root": str(root),
        "native_audit_verified": False,
        "native_audit_requirement": "An explicitly configured Glue Core 2026.11.1+ glue-config CLI",
        "live_cameo_verified": False,
        "instance_exports_verified": 0,
    }
    output.mkdir(parents=True, exist_ok=True)
    if core_cli is None:
        report["native_audit_status"] = "unavailable: no supported Core CLI configured"
        return report
    core_cli = core_cli.resolve()
    if not core_cli.is_file():
        raise RuntimeError(f"Configured Core CLI is missing: {core_cli}")
    command = [str(core_cli), "catalog"]
    if os.name == "nt":
        command = ["cmd.exe", "/d", "/c", *command]
    native_catalog = _run(command, output)
    if not native_catalog.get("core_version"):
        raise RuntimeError("Configured Core CLI does not provide native version metadata; Core 2026.11.1+ is required.")
    catalog_path = output / "native-catalog.json"
    catalog_path.write_text(json.dumps(native_catalog, indent=2) + "\n", encoding="utf-8")
    audit_path = output / "native-audit.json"
    audit = _run([
        sys.executable, "-I", str(root / "python/glue_cameo/audit.py"),
        "--manifest", str(root / "bindings/glue-core.json"),
        "--catalog", str(catalog_path), "--report", str(audit_path),
    ], output)
    if not audit.get("runtime_version_verified") or audit.get("instance_exports_verified") != 0:
        raise RuntimeError("Installed auditor did not retain the native-only verification boundary.")
    report.update(status="passed", native_audit_verified=True,
                  native_audit_status="passed", core_version=native_catalog["core_version"],
                  native_catalog=str(catalog_path), native_audit=str(audit_path))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-cli", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = check_installation(Path(__file__).resolve().parent, args.output, args.core_cli)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        report = {"schema": "glue-cameo-installed-check-v1", "status": "failed", "error": str(error),
                  "native_audit_verified": False, "live_cameo_verified": False}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "installed-check.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
