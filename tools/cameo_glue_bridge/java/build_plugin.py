#!/usr/bin/env python3
"""Compile the standalone Cameo campaign menu or its SDK-independent tests.

No vendor library is copied into the distribution. Native Glue builds continue
to use the repository buildit workflow; this helper builds only this Java plugin.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile


PLUGIN_ID = 'org.radiance.aostudy'
JAR_NAME = 'ao-study-plugin.jar'
TEST_CLASS = 'org.radiance.aostudy.BridgeLaunchTest'
PURE_SOURCES = ('BridgeLaunch.java', 'BridgeSettings.java')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def binary(jdk, name):
    for suffix in ('', '.exe'):
        path = jdk/'bin'/(name+suffix)
        if path.is_file():
            return path.resolve()
    raise ValueError('No '+name+' executable was found under '+str(jdk/'bin'))


def compiler_argument(value):
    if any(character in value for character in ('\n', '\r', '\0')):
        raise ValueError('Compiler arguments must not contain control characters')
    return '"'+value.replace('\\', '\\\\').replace('"', '\\"')+'"'


def compile_java(javac, sources, destination, classpath, run_root, label):
    arguments = ['--release', '17', '-encoding', 'UTF-8', '-d', str(destination)]
    if classpath:
        arguments += ['-classpath', os.pathsep.join(map(str, classpath))]
    arguments += list(map(str, sources))
    argument_file = run_root/(label+'.args')
    argument_file.write_text('\n'.join(compiler_argument(value) for value in arguments)+'\n', encoding='utf-8')
    result = subprocess.run([str(javac), '@'+str(argument_file)], capture_output=True, text=True, timeout=180)
    (run_root/(label+'.log')).write_text(result.stdout+result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError('Java '+label+' failed; see '+str(run_root/(label+'.log')))


def publish_distribution(source_root, classes, parent):
    distribution = parent/PLUGIN_ID
    distribution.mkdir(parents=True, exist_ok=True)
    allowed = {'plugin.xml', JAR_NAME}
    if any(path.name not in allowed or not path.is_file() or path.is_symlink()
           for path in distribution.iterdir()):
        raise ValueError('Distribution folder contains files not owned by this plugin build')
    shutil.copyfile(source_root/'plugin.xml', distribution/'plugin.xml')
    with zipfile.ZipFile(distribution/JAR_NAME, 'w', compression=zipfile.ZIP_DEFLATED) as jar:
        for path in sorted(classes.rglob('*.class')):
            info = zipfile.ZipInfo(path.relative_to(classes).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            jar.writestr(info, path.read_bytes())
    return distribution


def build(source_root, jdk, output, *, cameo_root=None, distribution_output=None, pure_tests=False):
    if pure_tests and distribution_output is not None:
        raise ValueError('--distribution-output requires a full SDK build')
    if not pure_tests and cameo_root is None:
        raise ValueError('A full plugin build requires --cameo-root; use --pure-tests for SDK-independent tests')
    sources = sorted((source_root/'src').rglob('*.java'))
    tests = sorted((source_root/'test').rglob('*.java'))
    if pure_tests:
        sources = [source_root/'src/org/radiance/aostudy'/name for name in PURE_SOURCES]
    if not sources or not tests or any(not path.is_file() for path in sources):
        raise ValueError('Plugin sources and focused contract tests are required')
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    run_root = Path(tempfile.mkdtemp(prefix='pure-' if pure_tests else 'sdk-', dir=output))
    receipt_path = run_root/'build-receipt.json'
    receipt = dict(schema='cameo-ao-menu-plugin-build-v1', plugin=PLUGIN_ID,
        mode='pure-tests' if pure_tests else 'sdk', class_target_release=17,
        compile_status='pending', contract_test_status='pending', vendor_libraries_bundled=False,
        live_cameo_load_verified=False,
        v2_model_access='Explicit Cameo SysML textual export; no private or unverified v2 metamodel API',
        native_invocations=0, remote_jobs=0)
    distribution = None
    try:
        javac, java = binary(jdk, 'javac'), binary(jdk, 'java')
        receipt['javac_version'] = subprocess.check_output([str(javac), '-version'], text=True,
                                                           stderr=subprocess.STDOUT).strip()
        classpath = []
        if not pure_tests:
            cameo_root = cameo_root.resolve()
            classpath = sorted((cameo_root/'lib').rglob('*.jar'))+sorted((cameo_root/'plugins').rglob('*.jar'))
            classpath = list(dict.fromkeys(path.resolve() for path in classpath))
            if not classpath:
                raise ValueError('Cameo lib/plugins contain no SDK jars')
            receipt['sdk_root'] = str(cameo_root)
            receipt['sdk_classpath'] = list(map(str, classpath))
            receipt['vendor_core_libraries'] = [dict(path=str(path), sha256=sha(path))
                                                for path in sorted((cameo_root/'lib').glob('core-*.jar'))]
        classes, test_classes = run_root/'classes', run_root/'test-classes'
        classes.mkdir(); test_classes.mkdir()
        compile_java(javac, sources, classes, classpath, run_root, 'compile')
        receipt['compile_status'] = 'passed'
        compile_java(javac, tests, test_classes, [classes], run_root, 'test-compile')
        checked = subprocess.run([str(java), '-classpath', os.pathsep.join(map(str, [classes, test_classes])),
                                  TEST_CLASS], capture_output=True, text=True, timeout=60)
        (run_root/'test.log').write_text(checked.stdout+checked.stderr, encoding='utf-8')
        if checked.returncode:
            raise RuntimeError('Java contract tests failed; see '+str(run_root/'test.log'))
        receipt['contract_test_status'] = 'passed'
        receipt['contract_checks'] = checked.stdout.strip()
        receipt['source_files'] = [dict(path=str(path), sha256=sha(path))
                                   for path in [*sources, *tests, source_root/'plugin.xml', Path(__file__)]]
        if not pure_tests:
            parent = distribution_output.resolve() if distribution_output else run_root
            distribution = publish_distribution(source_root, classes, parent)
            receipt['distribution'] = str(distribution)
            receipt['artifact_files'] = [dict(path=str(path), sha256=sha(path))
                                         for path in sorted(distribution.iterdir())]
        receipt['status'] = 'passed'
    except Exception as error:
        receipt['status'] = 'failed'
        receipt['error'] = str(error)
        raise
    finally:
        receipt_path.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    return dict(status='built-and-contract-tested', mode=receipt['mode'], output=str(run_root),
                distribution=str(distribution) if distribution else None, receipt=str(receipt_path),
                jar_sha256=sha(distribution/JAR_NAME) if distribution else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pure-tests', action='store_true', help='Run launch/session checks without a Cameo SDK')
    parser.add_argument('--cameo-root', type=Path)
    parser.add_argument('--jdk', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path,
                        help='Evidence parent; every invocation creates a fresh subdirectory')
    parser.add_argument('--distribution-output', type=Path,
                        help='Full SDK mode: stable parent containing the installable plugin folder')
    args = parser.parse_args()
    result = build(Path(__file__).resolve().parent, args.jdk, args.output,
                   cameo_root=args.cameo_root, distribution_output=args.distribution_output,
                   pure_tests=args.pure_tests)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
