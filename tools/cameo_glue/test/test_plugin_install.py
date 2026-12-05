"""Bounded installer guard tests; no Windows elevation or real installation."""

import hashlib
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "java" / "install_plugin.py"
spec = importlib.util.spec_from_file_location("install_plugin", SCRIPT)
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class PluginInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "staged"
        self.source.mkdir()
        self.cameo = self.root / "Cameo"
        (self.cameo / "bin").mkdir(parents=True)
        (self.cameo / "bin" / "csm.exe").write_bytes(b"existing application")
        self.target = self.cameo / "plugins" / installer.PLUGIN_ID
        self.target.mkdir(parents=True)
        self.old, self.expected = {}, {}
        for name in installer.ARTIFACTS:
            self.old[name] = b"previous " + name.encode()
            payload = b"verified update " + name.encode()
            (self.source / name).write_bytes(payload)
            (self.target / name).write_bytes(self.old[name])
            self.expected[name] = hashlib.sha256(payload).hexdigest()
        self.process_reader = lambda: [(99, "python.exe", None), (100, "explorer.exe", None)]

    def assert_installed_unchanged(self):
        self.assertEqual({name: (self.target / name).read_bytes() for name in installer.ARTIFACTS}, self.old)

    def run_install(self):
        return installer.install(self.source, self.cameo, self.expected, process_reader=self.process_reader)

    def stage_campaign(self, *, installed=False, directory=True):
        self.campaign_source = self.root / "staged-campaign"
        self.campaign_source.mkdir()
        self.campaign_target = self.cameo / "plugins" / installer.CAMPAIGN_PLUGIN_ID
        if directory:
            self.campaign_target.mkdir()
        self.campaign_expected, self.campaign_old = {}, {}
        for name in installer.CAMPAIGN_ARTIFACTS:
            payload = b"verified campaign " + name.encode()
            (self.campaign_source / name).write_bytes(payload)
            self.campaign_expected[name] = hashlib.sha256(payload).hexdigest()
            if installed:
                old = b"old campaign " + name.encode()
                (self.campaign_target / name).write_bytes(old)
                self.campaign_old[name] = old

    def run_dual_install(self):
        return installer.install(self.source, self.cameo, self.expected,
            campaign_source=self.campaign_source, campaign_expected=self.campaign_expected,
            process_reader=self.process_reader)

    def test_read_only_check_does_not_change_files(self):
        destination, payloads = installer.prepare(self.source, self.cameo, self.expected,
                                                 process_reader=self.process_reader)
        self.assertEqual(destination, self.target)
        self.assertEqual(set(payloads), set(installer.ARTIFACTS))
        self.assert_installed_unchanged()

    def test_install_updates_only_the_two_allowlisted_existing_files(self):
        sibling = self.target / "keep-notes.txt"
        sibling.write_bytes(b"leave existing plugin extras alone")
        other_plugin = self.cameo / "plugins" / "another-plugin"
        other_plugin.mkdir()
        (other_plugin / "plugin.xml").write_bytes(b"other plugin")
        settings = self.cameo / "bin" / "csm.properties"
        settings.write_bytes(b"existing settings")
        self.assertEqual(self.run_install(), self.target)
        for name in installer.ARTIFACTS:
            self.assertEqual((self.target / name).read_bytes(), (self.source / name).read_bytes())
        self.assertEqual(sibling.read_bytes(), b"leave existing plugin extras alone")
        self.assertEqual((other_plugin / "plugin.xml").read_bytes(), b"other plugin")
        self.assertEqual(settings.read_bytes(), b"existing settings")

    def test_bad_hash_or_unknown_payload_stops_before_any_write(self):
        self.expected["plugin.xml"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.run_install()
        self.assert_installed_unchanged()
        (self.source / "extra.dll").write_bytes(b"not allowed")
        with self.assertRaisesRegex(ValueError, "contain only"):
            self.run_install()
        self.assert_installed_unchanged()

    def test_cameo_launchers_and_unidentified_java_processes_are_protected(self):
        for executable in ("csm.exe", "CSM64.EXE", "magicdraw.exe", "java.exe", "javaw.exe"):
            with self.subTest(executable=executable):
                self.process_reader = lambda: [(200, executable, None)]
                with self.assertRaisesRegex(RuntimeError, "Close Cameo"):
                    self.run_install()
                self.assert_installed_unchanged()

    def test_bundled_cameo_java_is_protected(self):
        self.process_reader = lambda: [(200, "javaw.exe", str(self.cameo / "jre" / "bin" / "javaw.exe"))]
        with self.assertRaisesRegex(RuntimeError, "Close Cameo"):
            self.run_install()
        self.assert_installed_unchanged()

    def test_known_unrelated_java_is_recorded_and_does_not_block_installation(self):
        image = str(self.root / "Cameo-unrelated-app" / "bin" / "java.exe")
        self.process_reader = lambda: [(200, "java.exe", image)]
        observed = []
        installer.prepare(self.source, self.cameo, self.expected,
                          process_reader=self.process_reader, other_java=observed)
        self.assertEqual(observed, [(200, "java.exe", image)])
        self.run_install()
        for name in installer.ARTIFACTS:
            self.assertEqual((self.target / name).read_bytes(), (self.source / name).read_bytes())

    def test_process_inspection_failure_stops_before_any_write(self):
        self.process_reader = mock.Mock(side_effect=OSError("Cannot inspect processes"))
        with self.assertRaisesRegex(OSError, "Cannot inspect"):
            self.run_install()
        self.assert_installed_unchanged()

    def test_oversized_payload_stops_before_any_write(self):
        with (self.source / "glue-foundation.jar").open("wb") as stream:
            stream.truncate(installer.MAX_ARTIFACT_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "bounded file size"):
            self.run_install()
        self.assert_installed_unchanged()

    @unittest.skipUnless(hasattr(os, "symlink"), "Requires local test symlinks")
    def test_redirected_artifact_is_rejected(self):
        victim = self.root / "unrelated.xml"
        victim.write_bytes(b"unrelated file")
        installed = self.target / "plugin.xml"
        installed.unlink()
        installed.symlink_to(victim)
        with self.assertRaisesRegex(ValueError, "Links and Windows reparse points"):
            self.run_install()
        self.assertEqual(victim.read_bytes(), b"unrelated file")
        self.assertEqual((self.target / "glue-foundation.jar").read_bytes(), self.old["glue-foundation.jar"])

    @unittest.skipUnless(hasattr(os, "link"), "Requires local test hard links")
    def test_destination_hard_link_cannot_modify_another_file(self):
        alias = self.root / "jar-alias"
        os.link(self.target / "glue-foundation.jar", alias)
        with self.assertRaisesRegex(ValueError, "hard-link"):
            self.run_install()
        self.assert_installed_unchanged()
        self.assertEqual(alias.read_bytes(), self.old["glue-foundation.jar"])

    def test_failed_second_write_restores_both_previous_artifacts(self):
        write = installer._write_existing
        failed = False

        def fail_once(path, payload):
            nonlocal failed
            if path.name == "plugin.xml" and not failed:
                failed = True
                raise OSError("Simulated disk write failure")
            return write(path, payload)

        with mock.patch.object(installer, "_write_existing", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "Simulated disk write failure"):
                self.run_install()
        self.assert_installed_unchanged()
        self.assertEqual({path.name for path in self.target.iterdir()}, set(installer.ARTIFACTS))

    def test_dual_read_only_preflight_checks_all_four_files_and_processes_once(self):
        self.stage_campaign()
        processes = mock.Mock(return_value=self.process_reader())
        bundles = installer.prepare_bundles(self.source, self.cameo, self.expected,
            campaign_source=self.campaign_source, campaign_expected=self.campaign_expected,
            process_reader=processes)
        self.assertEqual([destination for destination, _ in bundles], [self.target, self.campaign_target])
        self.assertEqual(sum(len(payloads) for _, payloads in bundles), 4)
        processes.assert_called_once()
        self.assert_installed_unchanged()
        self.assertEqual(list(self.campaign_target.iterdir()), [])

    def test_dual_install_creates_only_the_two_missing_campaign_files(self):
        self.stage_campaign()
        self.assertEqual(self.run_dual_install(), self.target)
        for target, source, names in ((self.target, self.source, installer.ARTIFACTS),
                (self.campaign_target, self.campaign_source, installer.CAMPAIGN_ARTIFACTS)):
            self.assertEqual({path.name for path in target.iterdir()}, set(names))
            for name in names:
                self.assertEqual((target / name).read_bytes(), (source / name).read_bytes())

    def test_missing_campaign_directory_is_not_created_by_read_only_check(self):
        self.stage_campaign(directory=False)
        installer.prepare_bundles(self.source, self.cameo, self.expected,
            campaign_source=self.campaign_source, campaign_expected=self.campaign_expected,
            process_reader=self.process_reader)
        self.assert_installed_unchanged()
        self.assertFalse(self.campaign_target.exists())

    def test_dual_install_can_create_only_the_allowlisted_campaign_directory(self):
        self.stage_campaign(directory=False)
        self.run_dual_install()
        self.assertEqual({path.name for path in self.campaign_target.iterdir()}, set(installer.CAMPAIGN_ARTIFACTS))
        for name in installer.CAMPAIGN_ARTIFACTS:
            self.assertEqual((self.campaign_target / name).read_bytes(), (self.campaign_source / name).read_bytes())
        self.assertEqual({path.name for path in (self.cameo / "plugins").iterdir()},
                         {installer.PLUGIN_ID, installer.CAMPAIGN_PLUGIN_ID})

    def test_dual_install_updates_existing_campaign_and_preserves_other_files(self):
        self.stage_campaign(installed=True)
        notes = self.campaign_target / "keep.txt"
        notes.write_bytes(b"existing extra file")
        self.run_dual_install()
        for name in installer.CAMPAIGN_ARTIFACTS:
            self.assertEqual((self.campaign_target / name).read_bytes(), (self.campaign_source / name).read_bytes())
        self.assertEqual(notes.read_bytes(), b"existing extra file")

    def test_campaign_bad_hash_or_unknown_source_payload_prevents_foundation_writes(self):
        self.stage_campaign()
        expected = dict(self.campaign_expected)
        self.campaign_expected["ao-study-plugin.jar"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(list(self.campaign_target.iterdir()), [])
        self.campaign_expected = expected
        (self.campaign_source / "unknown.dll").write_bytes(b"unapproved")
        with self.assertRaisesRegex(ValueError, "contain only"):
            self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(list(self.campaign_target.iterdir()), [])

    def test_campaign_incomplete_existing_installation_is_not_overwritten(self):
        self.stage_campaign()
        partial = self.campaign_target / "plugin.xml"
        partial.write_bytes(b"existing partial plugin")
        with self.assertRaisesRegex(ValueError, "must be empty or contain both"):
            self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(partial.read_bytes(), b"existing partial plugin")
        self.assertFalse((self.campaign_target / "ao-study-plugin.jar").exists())

    def test_campaign_options_are_all_or_nothing(self):
        self.stage_campaign()
        with self.assertRaisesRegex(ValueError, "supplied together"):
            installer.prepare_bundles(self.source, self.cameo, self.expected,
                campaign_source=self.campaign_source, process_reader=self.process_reader)
        self.assert_installed_unchanged()

    def test_dual_install_still_refuses_active_cameo(self):
        self.stage_campaign()
        self.process_reader = lambda: [(200, "csm.exe", None)]
        with self.assertRaisesRegex(RuntimeError, "Close Cameo"):
            self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(list(self.campaign_target.iterdir()), [])

    @unittest.skipUnless(hasattr(os, "link"), "Requires local test hard links")
    def test_existing_campaign_hard_links_are_rejected_before_any_writes(self):
        self.stage_campaign(installed=True)
        alias = self.root / "campaign-alias"
        os.link(self.campaign_target / "ao-study-plugin.jar", alias)
        with self.assertRaisesRegex(ValueError, "hard-link"):
            self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(alias.read_bytes(), self.campaign_old["ao-study-plugin.jar"])

    @unittest.skipUnless(hasattr(os, "symlink"), "Requires local test symlinks")
    def test_campaign_redirected_directory_is_rejected_before_any_writes(self):
        self.stage_campaign()
        redirected = self.root / "unrelated-empty"
        redirected.mkdir()
        self.campaign_target.rmdir()
        self.campaign_target.symlink_to(redirected, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Links and Windows reparse points"):
            self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(list(redirected.iterdir()), [])

    def test_campaign_failure_removes_new_files_and_restores_foundation(self):
        self.stage_campaign()
        write = installer._write_existing
        failed = False

        def fail_once(path, payload):
            nonlocal failed
            if path.parent == self.campaign_target and path.name == "plugin.xml" and not failed:
                failed = True
                raise OSError("Simulated campaign descriptor failure")
            return write(path, payload)

        with mock.patch.object(installer, "_write_existing", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "Simulated campaign descriptor failure"):
                self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(list(self.campaign_target.iterdir()), [])

    def test_campaign_failure_restores_all_four_preexisting_files(self):
        self.stage_campaign(installed=True)
        write = installer._write_existing
        failed = False

        def fail_once(path, payload):
            nonlocal failed
            if path.parent == self.campaign_target and path.name == "plugin.xml" and not failed:
                failed = True
                raise OSError("Simulated fourth-artifact failure")
            return write(path, payload)

        with mock.patch.object(installer, "_write_existing", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "Simulated fourth-artifact failure"):
                self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual({path.name: path.read_bytes() for path in self.campaign_target.iterdir()}, self.campaign_old)

    def test_failed_first_campaign_install_removes_its_created_directory(self):
        self.stage_campaign(directory=False)
        write = installer._write_existing

        def fail_descriptor(path, payload):
            if path.parent == self.campaign_target and path.name == "plugin.xml":
                raise OSError("Simulated new campaign failure")
            return write(path, payload)

        with mock.patch.object(installer, "_write_existing", side_effect=fail_descriptor):
            with self.assertRaisesRegex(OSError, "Simulated new campaign failure"):
                self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertFalse(self.campaign_target.exists())

    def test_racing_campaign_directory_and_its_files_are_not_removed(self):
        self.stage_campaign(directory=False)
        create = installer._create_campaign_directory

        def race(cameo_root):
            self.campaign_target.mkdir()
            (self.campaign_target / "foreign.txt").write_bytes(b"another process")
            return create(cameo_root)

        with mock.patch.object(installer, "_create_campaign_directory", side_effect=race):
            with self.assertRaises(FileExistsError):
                self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual((self.campaign_target / "foreign.txt").read_bytes(), b"another process")

    def test_rollback_keeps_foreign_files_added_to_its_new_campaign_directory(self):
        self.stage_campaign(directory=False)
        write = installer._write_existing

        def fail_descriptor(path, payload):
            if path.parent == self.campaign_target and path.name == "plugin.xml":
                (self.campaign_target / "foreign.txt").write_bytes(b"keep unrelated data")
                raise OSError("Simulated new campaign failure")
            return write(path, payload)

        with mock.patch.object(installer, "_write_existing", side_effect=fail_descriptor):
            with self.assertRaisesRegex(RuntimeError, "restoration also failed"):
                self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual({path.name for path in self.campaign_target.iterdir()}, {"foreign.txt"})
        self.assertEqual((self.campaign_target / "foreign.txt").read_bytes(), b"keep unrelated data")

    def test_racing_destination_is_not_deleted_during_rollback(self):
        self.stage_campaign()
        create = installer._create_artifact
        foreign = self.campaign_target / "ao-study-plugin.jar"

        def race(path):
            if path == foreign:
                path.write_bytes(b"created by another process")
            return create(path)

        with mock.patch.object(installer, "_create_artifact", side_effect=race):
            with self.assertRaises(FileExistsError):
                self.run_dual_install()
        self.assert_installed_unchanged()
        self.assertEqual(foreign.read_bytes(), b"created by another process")
        self.assertFalse((self.campaign_target / "plugin.xml").exists())

    def test_dual_cli_forwards_all_hashes_through_one_elevation(self):
        self.stage_campaign()
        arguments = ["--source", str(self.source), "--cameo-root", str(self.cameo),
            "--jar-sha256", self.expected["glue-foundation.jar"], "--xml-sha256", self.expected["plugin.xml"],
            "--campaign-source", str(self.campaign_source),
            "--campaign-jar-sha256", self.campaign_expected["ao-study-plugin.jar"],
            "--campaign-xml-sha256", self.campaign_expected["plugin.xml"], "--install"]
        bundles = [(self.target, {name: b"" for name in installer.ARTIFACTS}),
            (self.campaign_target, {name: b"" for name in installer.CAMPAIGN_ARTIFACTS})]
        with mock.patch.object(installer.os, "name", "nt"), \
                mock.patch.object(installer.sys, "version_info", (3, 12)), \
                mock.patch.object(installer, "Path", type(self.root)), \
                mock.patch.object(installer, "prepare_bundles", return_value=bundles) as prepare, \
                mock.patch.object(installer, "is_administrator", return_value=False), \
                mock.patch.object(installer, "elevate", return_value=0) as elevate:
            self.assertEqual(installer.main(arguments), 0)
        elevate.assert_called_once()
        forwarded = elevate.call_args.args[0]
        self.assertEqual(forwarded.count("--install"), 1)
        pairs = [value for value in forwarded if value != "--install"]
        self.assertEqual(len(pairs), len(arguments) - 1)
        self.assertEqual(dict(zip(pairs[::2], pairs[1::2])),
                         dict(zip(arguments[:-1:2], arguments[1:-1:2])))
        prepare.assert_called_once()
        self.assertEqual(prepare.call_args.kwargs["campaign_expected"], self.campaign_expected)


if __name__ == "__main__":
    unittest.main()
