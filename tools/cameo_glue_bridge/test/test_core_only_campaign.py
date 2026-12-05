"""Core-only campaign proofs, with all domain Python packages unavailable."""
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import tempfile
import textwrap
import unittest

from cameo_glue_bridge.contracts import atomic_json, identity, read_json, sealed, sha
from cameo_glue_bridge.layout import parse_xml
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_worker import run, verify_archive
from cameo_glue_bridge.native_runner import GlueRunner


PACKAGE = Path(__file__).resolve().parents[1]/'cameo_glue_bridge'


def fixture(directory, native_cli=None):
    root = Path(directory)
    for name in ('package', 'requests', 'scratch', 'archive', 'catalog', 'socket',
                 'release/models', 'release/bin', 'python'):
        (root/name).mkdir(parents=True, mode=0o700)
    package = root/'package'
    (package/'model.sysml').write_text('package CoreStudy { part run : GlueCore::Executor; }\n')
    (package/'template.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<libraries></libraries>
<executor name="CoreStudy">
  <inputs><seed>43</seed><clevel>ERROR</clevel></inputs>
  <simobj name="ClockedSystem" type="glue::System">
    <inputs><rate units="Hz">100</rate><tstop units="s">0.01</tstop></inputs>
    <simobj name="ClockedObject" type="glue::OrderObject"/>
  </simobj>
</executor>
''')
    layout = dict(schema='glue-layout-v1', layout_id='core-only', sysml_root='CoreStudy::run',
        template=dict(path='template.xml', sha256=sha(package/'template.xml')),
        targets={'stop': dict(selector="./executor/simobj[@name='ClockedSystem']/inputs/tstop",
                              value_type='real', unit='s'),
                 'seed': dict(selector='./executor/inputs/seed', value_type='integer', native_seed_bits=32)},
        executor_seed_target='seed', final_configuration=dict(glob='*.xml'))
    atomic_json(package/'layout.json', layout)
    study = dict(schema='glue-study-v1', study_id='core-only',
        model=dict(path='model.sysml', source_sha256=sha(package/'model.sysml'), element='CoreStudy::run'),
        layouts=[dict(path='layout.json', sha256=sha(package/'layout.json'))],
        sampling=dict(method='grid', seed='43', replicates=1),
        parameters=[dict(id='duration', scope='system', unit='s', distribution='choice',
                         values=[.01, .02], targets={'core-only': ['stop']})])
    atomic_json(package/'study.json', study)
    executable = root/'release/bin/gluecli'
    if native_cli:
        # The tests declare the external Core installation explicitly. Product
        # deployments use package_native_runtime's pinned complete closure.
        executable.write_text('#!/bin/sh\nexec '+shlex.quote(str(Path(native_cli).resolve()))+' "$@"\n')
        executable.chmod(0o700)
    else:
        executable.write_text('#!/bin/sh\nexit 0\n'); executable.chmod(0o700)
    manifest = dict(closure_identity='a'*64, launcher_sha256=sha(executable), files=[])
    atomic_json(root/'release/native-bundle.json', manifest)
    (root/'release/SHA256SUMS').write_text(sha(executable)+'  bin/gluecli\n')
    atomic_json(root/'python/manifest.json', dict(files={}))
    native = dict(path=str(root/'release'), closure_identity='a'*64,
                  manifest_sha256=sha(root/'release/native-bundle.json'),
                  checksums_sha256=sha(root/'release/SHA256SUMS'))
    python = dict(path=str(root/'python'), manifest_sha256=sha(root/'python/manifest.json'))
    worker = PACKAGE/'layout_worker.py'
    policy = sealed(dict(schema='cameo-glue-deployment-v1',
        campaign_root=str(root/'catalog'), request_root=str(root/'requests'),
        scratch_root=str(root/'scratch'), archive_root=str(root/'archive'),
        worker_path=str(worker), worker_sha256=sha(worker), python_executable=sys.executable,
        max_jobs=100, max_array_tasks=100, max_concurrent_jobs=2, max_cpus_per_task=2,
        max_memory_mb=2000, max_time_s=3600, max_output_bytes=1000000,
        partitions=['all'], allowed_gpu_names=[], allowed_backends=['cpu'],
        approved_releases=[native], approved_python=[python],
        bridge_sources={path.name: sha(path) for path in PACKAGE.glob('*.py')}))
    profile = dict(schema='cameo-glue-client-v1', host='cluster.test', user='test-user', port=22,
        control_path=str(root/'socket/control'), remote_python=sys.executable,
        remote_module_root='/remote/bridge', remote_policy='/remote/policy.json', deployment=policy,
        layout_runtime=dict(backend='cpu', release=native, python=python,
            resources=dict(partition='all', max_concurrent_jobs=2, cpus_per_task=1,
                           memory_mb=1000, time_limit_s=300, gpus_per_task=0),
            caps=dict(timeout_s=10, max_output_bytes=1000000)))
    return package/'study.json', profile


class CoreOnlyCampaignTests(unittest.TestCase):
    def test_core_only_distribution_imports_prepares_and_opens_catalog_without_domain_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            study, profile = fixture(root)
            # Exercise the actual distribution boundary, not merely lazy import
            # success while undeclared adapters are still beside the package.
            isolated = root/'isolated'
            target = isolated/'cameo_glue_bridge'
            shutil.copytree(PACKAGE, target,
                ignore=shutil.ignore_patterns('__pycache__', 'compiler.py', 'model_export.py', 'sampling.py'))
            policy = dict(profile['deployment']); policy.pop('identity')
            policy['worker_path'] = str(target/'layout_worker.py')
            policy['worker_sha256'] = sha(target/'layout_worker.py')
            policy['bridge_sources'] = {path.name: sha(path) for path in target.glob('*.py')}
            profile['deployment'] = sealed(policy)
            atomic_json(root/'profile.json', profile)
            script = textwrap.dedent('''\
                import importlib.abc,json,pathlib,sys
                class NoDomainPackages(importlib.abc.MetaPathFinder):
                    def find_spec(self, fullname, path=None, target=None):
                        if fullname.split('.')[0] in {'optics_experiments','numpy','scipy','glue_models'}:
                            raise AssertionError('Domain import attempted: '+fullname)
                sys.meta_path.insert(0,NoDomainPackages())
                from cameo_glue_bridge import __main__,configure,launcher
                from cameo_glue_bridge.console import Console
                from cameo_glue_bridge.contracts import read_json
                from cameo_glue_bridge.layout_campaign import prepare
                from cameo_glue_bridge.native_runner import GlueRunner
                root=pathlib.Path(sys.argv[1]);profile=read_json(root/'profile.json')
                study=root/'package/study.json'
                result=prepare(study,profile,root/'prepared')
                assert result['native_mode_cases']==2
                console=Console(profile,root/'console')
                console.operation('generic-load',{'path':str(study)})
                assert console.operation('catalog',{})['layouts'][0]['layout_id']=='core-only'
                assert 'optics_experiments' not in sys.modules
                print(json.dumps({'cases':result['native_mode_cases'],'native_invocations':result['native_invocations']}))
                ''')
            environment = dict(os.environ, PYTHONPATH=str(isolated), PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run([sys.executable, '-c', script, str(root)],
                                    env=environment, text=True, capture_output=True, check=True)
            self.assertEqual(json.loads(result.stdout), dict(cases=2, native_invocations=0))
            help_result = subprocess.run([sys.executable, '-m', 'cameo_glue_bridge', '--help'],
                                         env=environment, text=True, capture_output=True, check=True)
            self.assertIn('prepare-layout-study', help_result.stdout)
            self.assertNotIn('export-study', help_result.stdout)
            self.assertNotIn('configure-profile,', help_result.stdout)

    @unittest.skipUnless(os.environ.get('GLUE_CAMEO_TEST_CORE_CLI'), 'Explicit Core-only native CLI not configured')
    def test_generic_worker_executes_core_without_optional_runner_payload_and_archives_result(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            study, profile = fixture(root, os.environ['GLUE_CAMEO_TEST_CORE_CLI'])
            prepared = prepare(study, profile, root/'prepared')
            shutil.copytree(prepared['input_directory'], prepared['campaign']['input_bundle']['path'])
            request = prepared['campaign']['jobs'][0]['request']
            # No injected runner and no optics_experiments source payload: this
            # exercises the production worker's generic native runner choice.
            self.assertEqual(read_json(root/'python/manifest.json')['files'], {})
            result = run(request, profile['deployment'])
            receipt = verify_archive(result['archive'], identity(request))
            self.assertEqual(receipt['execution_status'], 'complete',
                             read_json(Path(result['archive'])/'outcome.json'))
            final = Path(result['archive'])/receipt['final_configuration']['path']
            self.assertEqual(parse_xml(final.read_bytes()).find('./executor').get('name'), 'CoreStudy')
            self.assertFalse(list((root/'scratch').iterdir()))

    @unittest.skipUnless(os.environ.get('GLUE_CAMEO_TEST_CORE_CLI'), 'Explicit Core-only native CLI not configured')
    def test_actual_core_native_run_writes_final_configuration_and_resumes_with_no_domain_libraries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            study, profile = fixture(root)
            from cameo_glue_bridge.layout_sampling import sample_study
            from cameo_glue_bridge.layout import materialize
            plan = sample_study(study)
            configuration, _ = materialize(study.parent/'layout.json', plan['rows'][0])
            runner = GlueRunner(os.environ['GLUE_CAMEO_TEST_CORE_CLI'], root/'release/models',
                                provenance=dict(test='Core only'), timeout_s=10)
            result = runner.run(configuration, root/'native', replay_key='core-only')
            self.assertEqual(result.execution_status, 'complete',
                             (Path(result.directory)/'runner.log').read_text())
            finals = [p for p in Path(result.directory).glob('*.xml') if p.name != 'bench.xml']
            self.assertEqual(len(finals), 1)
            final = parse_xml(finals[0].read_bytes())
            self.assertEqual(final.find('./executor').get('name'), 'CoreStudy')
            self.assertTrue(runner.run(configuration, root/'native', replay_key='core-only').resumed)
            finals[0].write_text('tampered')
            with self.assertRaisesRegex(ValueError, 'missing or changed'):
                runner.run(configuration, root/'native', replay_key='core-only')


if __name__ == '__main__':
    unittest.main()
