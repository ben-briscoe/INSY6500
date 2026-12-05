"""Campaign-menu packaging checks; compiler fixtures never load Cameo or SSH."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock
import zipfile


SCRIPT = Path(__file__).resolve().parents[1]/'java/build_plugin.py'
SPEC = importlib.util.spec_from_file_location('campaign_plugin_build', SCRIPT)
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class CampaignPluginBuildTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root/'java source'
        for directory in ('src', 'test'):
            (self.source/directory/'org/radiance/aostudy').mkdir(parents=True)
        for name in (*builder.PURE_SOURCES, 'AOStudyPlugin.java'):
            (self.source/'src/org/radiance/aostudy'/name).write_text('// packaging fixture\n')
        (self.source/'test/org/radiance/aostudy/BridgeLaunchTest.java').write_text('// packaging fixture\n')
        (self.source/'plugin.xml').write_text('<plugin id="org.radiance.aostudy"/>')
        self.jdk = self.root/'JDK'
        (self.jdk/'bin').mkdir(parents=True)
        for name in ('java', 'javac'):
            (self.jdk/'bin'/name).write_bytes(b'compiler fixture')
        self.cameo = self.root/'Cameo SDK'
        for name in ('lib/core-fixture.jar', 'plugins/menu/api.jar'):
            jar = self.cameo/name
            jar.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(jar, 'w') as archive:
                archive.writestr('vendor/fixture.class', b'not bundled')
        self.output, self.stable = self.root/'evidence', self.root/'distribution'
        self.compile_fails = False
        self.commands = []

    def run_command(self, args, **kwargs):
        self.commands.append(args)
        if Path(args[0]).name == 'javac':
            argument_file = Path(args[1][1:])
            if self.compile_fails:
                return subprocess.CompletedProcess(args, 1, '', 'compiler fixture failure')
            directory = argument_file.parent/('classes' if argument_file.stem == 'compile' else 'test-classes')
            target = directory/'org/radiance/aostudy/Fixture.class'
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'compiled plugin fixture')
            return subprocess.CompletedProcess(args, 0, '', '')
        return subprocess.CompletedProcess(args, 0, 'Passed fixture launch checks.', '')

    def build(self, **kwargs):
        with mock.patch.object(builder.subprocess, 'run', side_effect=self.run_command), \
                mock.patch.object(builder.subprocess, 'check_output', return_value='javac 21.0.9\n'):
            return builder.build(self.source, self.jdk, self.output, **kwargs)

    def test_repeated_build_preserves_evidence_and_updates_only_owned_distribution(self):
        sibling = self.stable/'org.radiance.glue.foundation'
        sibling.mkdir(parents=True)
        (sibling/'keep.jar').write_bytes(b'existing configuration plugin')
        first = self.build(cameo_root=self.cameo, distribution_output=self.stable)
        second = self.build(cameo_root=self.cameo, distribution_output=self.stable)
        self.assertNotEqual(first['output'], second['output'])
        self.assertEqual(first['jar_sha256'], second['jar_sha256'])
        self.assertTrue(Path(first['receipt']).is_file())
        self.assertTrue(Path(second['receipt']).is_file())
        distribution = self.stable/builder.PLUGIN_ID
        self.assertEqual({path.name for path in distribution.iterdir()}, {'plugin.xml', builder.JAR_NAME})
        self.assertEqual((sibling/'keep.jar').read_bytes(), b'existing configuration plugin')
        with zipfile.ZipFile(distribution/builder.JAR_NAME) as jar:
            self.assertEqual(jar.namelist(), ['org/radiance/aostudy/Fixture.class'])
        receipt = json.loads(Path(second['receipt']).read_text())
        self.assertFalse(receipt['vendor_libraries_bundled'])
        self.assertEqual(receipt['contract_test_status'], 'passed')
        self.assertIn(str((self.cameo/'plugins/menu/api.jar').resolve()), receipt['sdk_classpath'])
        runtime = next(args for args in reversed(self.commands) if Path(args[0]).name == 'java')
        self.assertEqual(runtime[2], os.pathsep.join([second['output']+'/classes', second['output']+'/test-classes']))

    def test_failed_compile_keeps_previous_installable_files_and_records_failure(self):
        self.build(cameo_root=self.cameo, distribution_output=self.stable)
        distribution = self.stable/builder.PLUGIN_ID
        before = {path.name: path.read_bytes() for path in distribution.iterdir()}
        self.compile_fails = True
        with self.assertRaisesRegex(RuntimeError, 'Java compile failed'):
            self.build(cameo_root=self.cameo, distribution_output=self.stable)
        self.assertEqual({path.name: path.read_bytes() for path in distribution.iterdir()}, before)
        receipts = [json.loads(path.read_text()) for path in self.output.glob('*/build-receipt.json')]
        self.assertEqual(sorted(row['status'] for row in receipts), ['failed', 'passed'])

    def test_unknown_distribution_file_is_rejected_without_overwriting_it(self):
        self.build(cameo_root=self.cameo, distribution_output=self.stable)
        extra = self.stable/builder.PLUGIN_ID/'unowned.jar'
        extra.write_bytes(b'leave this file alone')
        with self.assertRaisesRegex(ValueError, 'not owned'):
            self.build(cameo_root=self.cameo, distribution_output=self.stable)
        self.assertEqual(extra.read_bytes(), b'leave this file alone')

    def test_pure_launch_checks_require_no_sdk_and_publish_no_plugin(self):
        result = self.build(pure_tests=True)
        self.assertIsNone(result['distribution'])
        self.assertFalse((Path(result['output'])/builder.PLUGIN_ID).exists())
        args = (Path(result['output'])/'compile.args').read_text()
        self.assertNotIn('AOStudyPlugin.java', args)
        self.assertIn('BridgeLaunch.java', args)
        with self.assertRaisesRegex(ValueError, 'full SDK'):
            self.build(pure_tests=True, distribution_output=self.stable)


if __name__ == '__main__':
    unittest.main()
