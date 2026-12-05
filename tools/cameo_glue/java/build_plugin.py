#!/usr/bin/env python3
"""Build the direct Refresh1 Cameo plugin or its SDK-independent contract tests.

No vendor classes or substitute SDK stubs are generated or bundled. This helper
compiles only the Java companion; native Glue builds use the project buildit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


REQUIRED_REFRESH1_CLASSES = (
    "com/dassault_systemes/modeler/kerml/model/RootNamespaces.class",
    "com/dassault_systemes/modeler/kerml/model/Features.class",
    "com/dassault_systemes/modeler/kerml/model/FeatureValues.class",
    "com/dassault_systemes/modeler/kerml/model/kerml/Element.class",
    "com/dassault_systemes/modeler/sysml/model/sysml/PartUsage.class",
)
TEST_CLASSES = (
    "org.radiance.glue.cameo.SemanticRequestTest",
    "org.radiance.glue.cameo.RuntimeLaunchTest",
    "org.radiance.glue.cameo.ConfigurationTaskTest",
    "org.radiance.glue.cameo.DefinitionUpdatePlanTest",
    "org.radiance.glue.cameo.DocumentationUpdatePlanTest",
    "org.radiance.glue.cameo.ExpressionReferenceUpdatePlanTest",
    "org.radiance.glue.cameo.FeatureTypingUpdatePlanTest",
    "org.radiance.glue.cameo.CatalogAdditionPlanTest",
    "org.radiance.glue.cameo.NamespaceRenamePlanTest",
    "org.radiance.glue.cameo.PackageReorganizationPlanTest",
    "org.radiance.glue.cameo.ProjectUsageUpdatePlanTest",
    "org.radiance.glue.cameo.LibraryReferenceUpdatePlanTest",
    "org.radiance.glue.cameo.InstanceConfigurationUpdatePlanTest",
    "org.radiance.glue.cameo.ExternalInputResourcesTest",
    "org.radiance.glue.cameo.ViewCreationPlanTest",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _binary(root: Path, name: str) -> Path:
    for suffix in ("", ".exe"):
        candidate = root / "bin" / (name + suffix)
        if candidate.is_file():
            return candidate.resolve()
    raise ValueError(f"No {name} executable was found under {root / 'bin'}")


def find_jdk(explicit: Path | None) -> tuple[Path, Path, str]:
    if explicit is not None:
        javac = _binary(explicit, "javac")
        java = _binary(explicit, "java")
    elif os.environ.get("JAVA_HOME"):
        home = Path(os.environ["JAVA_HOME"])
        javac = _binary(home, "javac")
        java = _binary(home, "java")
    else:
        located = shutil.which("javac")
        if located is None:
            raise ValueError("A JDK 17 or newer is required; provide --jdk or JAVA_HOME")
        javac = Path(located).resolve()
        java = _binary(javac.parent.parent, "java")
    version = subprocess.check_output([str(javac), "-version"], text=True, stderr=subprocess.STDOUT).strip()
    match = re.search(r"\bjavac\s+(\d+)", version)
    if match is None or int(match.group(1)) < 17:
        raise ValueError(f"JDK 17 or newer is required; found {version}. Provide --jdk or JAVA_HOME.")
    return javac, java, version


def sdk_classpath(cameo_root: Path) -> tuple[list[Path], list[dict]]:
    """Check documented API class availability before compiling real SDK imports."""

    if not cameo_root.is_dir():
        raise ValueError(f"Cameo SDK root does not exist: {cameo_root}")
    jars = sorted((cameo_root / "lib").rglob("*.jar"))
    jars.extend(sorted((cameo_root / "plugins").rglob("*.jar")))
    jars = list(dict.fromkeys(path.resolve() for path in jars))
    if not jars:
        raise ValueError("Cameo lib/plugins contain no SDK jars; provide a complete 2026x Refresh1 SDK")
    required = set(REQUIRED_REFRESH1_CLASSES)
    found = {}
    for jar in jars:
        try:
            with zipfile.ZipFile(jar) as archive:
                present = required.intersection(archive.namelist())
                for name in sorted(present):
                    found[name] = {
                        "class": name,
                        "jar": str(jar),
                        "class_sha256": hashlib.sha256(archive.read(name)).hexdigest(),
                    }
                    required.remove(name)
        except zipfile.BadZipFile as error:
            raise ValueError(f"Invalid SDK jar: {jar}") from error
    if required:
        raise ValueError(
            "This SDK lacks the documented 2026x Refresh1 semantic API; older SDKs are unsupported. "
            "Missing: " + ", ".join(sorted(required))
        )
    jar_hashes = {path: sha256(Path(path)) for path in {entry["jar"] for entry in found.values()}}
    for entry in found.values():
        entry["jar_sha256"] = jar_hashes[entry["jar"]]
    return jars, [found[name] for name in REQUIRED_REFRESH1_CLASSES]


def _javac_argument(value: str) -> str:
    if any(character in value for character in ("\n", "\r", "\0")):
        raise ValueError("Compiler arguments must not contain control characters")
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def compile_java(javac: Path, sources: list[Path], destination: Path, classpath: list[Path],
                 run_root: Path, label: str) -> None:
    arguments = ["--release", "17", "-encoding", "UTF-8", "-d", str(destination)]
    if classpath:
        arguments.extend(["-classpath", os.pathsep.join(str(path) for path in classpath)])
    arguments.extend(str(path) for path in sources)
    argument_file = run_root / f"{label}.args"
    argument_file.write_text("\n".join(_javac_argument(value) for value in arguments) + "\n", encoding="utf-8")
    completed = subprocess.run([str(javac), "@" + str(argument_file)], capture_output=True, text=True, timeout=180)
    (run_root / f"{label}.log").write_text(completed.stdout + completed.stderr, encoding="utf-8")
    if completed.returncode:
        raise RuntimeError(f"Java {label} failed; see {run_root / (label + '.log')}")


def deterministic_jar(classes: Path, destination: Path) -> None:
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(classes.rglob("*.class")):
            info = zipfile.ZipInfo(path.relative_to(classes).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pure-tests", action="store_true", help="Compile/run framework-free tests without a Cameo SDK")
    parser.add_argument("--cameo-root", type=Path, help="Complete 2026x Refresh1 installation/SDK root")
    parser.add_argument("--jdk", type=Path, help="JDK 17+ home; otherwise JAVA_HOME/PATH is used")
    parser.add_argument("--output", type=Path, help="Build evidence directory; each invocation creates a fresh subdirectory")
    parser.add_argument("--distribution-output", type=Path,
                        help="SDK mode only: stable parent containing just the installable plugin folder")
    parser.add_argument("--write-power-request", type=Path,
                        help="Also emit the explicitly labeled SDK-independent Power snapshot fixture request")
    parser.add_argument("--write-core-request", type=Path,
                        help="Also emit a Core-only snapshot fixture request; no extension models are needed")
    args = parser.parse_args()
    if not args.pure_tests and args.cameo_root is None:
        parser.error("a full plugin build requires --cameo-root; use --pure-tests for SDK-independent tests")
    if args.pure_tests and args.distribution_output is not None:
        parser.error("--distribution-output requires a full SDK build")

    source_root = Path(__file__).resolve().parent
    output_root = (args.output or source_root.parents[2] / "output" / "cameo-glue-java").resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    run_root = Path(tempfile.mkdtemp(prefix="pure-" if args.pure_tests else "sdk-", dir=output_root))
    receipt = {
        "schema": "glue-cameo-plugin-build-v1",
        "mode": "pure-tests" if args.pure_tests else "sdk",
        "class_target_release": 17,
        "compile_status": "pending",
        "contract_test_status": "pending",
        "live_cameo_load_verified": False,
        "live_semantic_export_verified": False,
        "native_invocations": 0,
        "remote_jobs": 0,
        "vendor_libraries_bundled": False,
    }
    receipt_path = run_root / "build-receipt.json"
    try:
        javac, java, version = find_jdk(args.jdk)
        receipt["javac_version"] = version
        receipt["javac"] = str(javac)
        classpath = []
        if not args.pure_tests:
            classpath, contract = sdk_classpath(args.cameo_root.resolve())
            receipt["sdk_root"] = str(args.cameo_root.resolve())
            receipt["sdk_api_contract"] = contract
            receipt["sdk_classpath"] = [str(path) for path in classpath]
        sources = sorted((source_root / "src").rglob("*.java"))
        pure_sources = [path for path in sources if "sdk" not in path.relative_to(source_root / "src").parts]
        tests = [path for path in sorted((source_root / "test").rglob("*.java"))
                 if "sdk" not in path.relative_to(source_root / "test").parts]
        for name in TEST_CLASSES:
            expected = source_root / "test" / (name.replace(".", "/") + ".java")
            if expected not in tests:
                raise ValueError(f"Required SDK-independent test source is missing: {expected}")
        if not pure_sources or not tests:
            raise ValueError("Native-independent Java sources and contract tests are required")
        selected = pure_sources if args.pure_tests else sources
        classes = run_root / "classes"
        test_classes = run_root / "test-classes"
        classes.mkdir()
        test_classes.mkdir()
        compile_java(javac, selected, classes, classpath, run_root, "compile")
        receipt["compile_status"] = "passed"
        compile_java(javac, tests, test_classes, [classes], run_root, "test-compile")
        runtime_classpath = os.pathsep.join(map(str, [classes, test_classes]))
        test_results = []
        for name in TEST_CLASSES:
            result = subprocess.run([str(java), "-classpath", runtime_classpath, name],
                                    capture_output=True, text=True, timeout=60)
            log = run_root / (name.rsplit(".", 1)[1] + ".log")
            log.write_text(result.stdout + result.stderr, encoding="utf-8")
            if result.returncode:
                raise RuntimeError(f"Java contract test failed: {name}; see {log}")
            test_results.append({"class": name, "status": "passed", "output": result.stdout.strip()})
        receipt["contract_test_status"] = "passed"
        receipt["contract_tests"] = test_results
        for fixture, destination in (("core", args.write_core_request), ("power", args.write_power_request)):
            if destination is None:
                continue
            request_file = destination.resolve()
            request_file.parent.mkdir(parents=True, exist_ok=True)
            result = subprocess.run([
                str(java), "-classpath", runtime_classpath,
                "org.radiance.glue.cameo.SemanticRequestTest", "--write-" + fixture + "-request", str(request_file),
                "--bindings-directory", str(source_root.parent / "bindings"),
            ], capture_output=True, text=True, timeout=60)
            log = run_root / (fixture + "-request-fixture.log")
            log.write_text(result.stdout + result.stderr, encoding="utf-8")
            if result.returncode:
                raise RuntimeError(f"{fixture.title()} snapshot fixture request failed; see {log}")
            receipt[fixture + "_request_fixture"] = {
                "path": str(request_file), "sha256": sha256(request_file),
                "snapshot_source": "sdk-independent-resolved-snapshot-fixture", "live_cameo_verified": False,
            }
        receipt["source_files"] = [
            {"path": str(path.relative_to(source_root)), "sha256": sha256(path)}
            for path in [*selected, *tests, source_root / "plugin.xml", Path(__file__).resolve()]
        ]
        if not args.pure_tests:
            parent = args.distribution_output.resolve() if args.distribution_output else run_root
            distribution = parent / "org.radiance.glue.foundation"
            distribution.mkdir(parents=True, exist_ok=True)
            allowed = {"plugin.xml", "glue-foundation.jar"}
            if any(path.name not in allowed or not path.is_file() for path in distribution.iterdir()):
                raise ValueError("Distribution folder contains files not owned by this plugin build")
            shutil.copyfile(source_root / "plugin.xml", distribution / "plugin.xml")
            deterministic_jar(classes, distribution / "glue-foundation.jar")
            receipt["distribution"] = str(distribution)
            receipt["artifact_files"] = [
                {"path": str(path), "sha256": sha256(path)}
                for path in sorted(distribution.iterdir())
            ]
        receipt["status"] = "passed"
    except Exception as error:
        receipt["status"] = "failed"
        receipt["error"] = str(error)
        raise
    finally:
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "mode": receipt["mode"], "output": str(run_root),
                      "receipt": str(receipt_path), "distribution": receipt.get("distribution")}))


if __name__ == "__main__":
    main()
