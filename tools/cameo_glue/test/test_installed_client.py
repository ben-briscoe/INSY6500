"""Relocated client checks; catalog fixtures are synthetic, not native proof."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("installed_client_check", ROOT / "check_installed.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


class InstalledClientTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "relocated client"
        self.output = Path(self.temporary.name) / "working directory"
        for name in CHECK.REQUIRED_ASSETS:
            destination = self.root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, destination)

    def test_assets_only_does_not_claim_native_or_live_proof(self):
        report = CHECK.check_installation(self.root, self.output)
        self.assertEqual(report["status"], "assets-only")
        self.assertTrue(report["assets_verified"])
        self.assertFalse(report["native_audit_verified"])
        self.assertFalse(report["live_cameo_verified"])
        self.assertEqual(report["instance_exports_verified"], 0)

    def test_core_only_package_has_no_domain_library_requirements(self):
        report = CHECK.check_installation(self.root, self.output)
        for domain in ("GlueOptics.sysml", "GlueModels.sysml", "AdaptiveOpticsStudy.sysml"):
            self.assertFalse((self.root / "library" / domain).exists())
        self.assertTrue(report["assets_verified"])
        self.assertEqual(report["assets"], list(CHECK.REQUIRED_ASSETS))

    def test_missing_or_source_linked_asset_is_rejected(self):
        asset = self.root / CHECK.REQUIRED_ASSETS[0]
        asset.unlink()
        with self.assertRaisesRegex(RuntimeError, "missing or points outside"):
            CHECK.check_installation(self.root, self.output)
        try:
            asset.symlink_to(ROOT / CHECK.REQUIRED_ASSETS[0])
        except OSError:
            return  # Native Windows configurations may disallow user symlinks.
        with self.assertRaisesRegex(RuntimeError, "missing or points outside"):
            CHECK.check_installation(self.root, self.output)

    def test_relocated_auditor_runs_without_source_or_pythonpath_imports(self):
        # Only the Core catalog subprocess is substituted. The installed audit
        # implementation really executes in a separate isolated Python process.
        catalog = json.loads((ROOT / "test/fixtures/native-catalog.json").read_text())
        catalog.update(valid=True, core_version="2026.11.1")
        core_cli = self.root / "synthetic-core-cli"
        core_cli.write_text("Synthetic test catalog only.\n")
        self.output.mkdir()
        (self.output / "json.py").write_text("raise RuntimeError('Working-directory import leaked')\n")
        original = CHECK._run

        def run(command, cwd):
            if command[0] == str(core_cli):
                self.assertEqual(command[1:], ["catalog"])
                return catalog
            self.assertIn("-I", command)
            self.assertEqual(Path(command[2]), self.root / "python/glue_cameo/audit.py")
            return original(command, cwd)

        with mock.patch.object(CHECK, "_run", side_effect=run), mock.patch.dict(
            os.environ, {"PYTHONPATH": str(self.output), "PYTHONHOME": str(self.output)}
        ):
            report = CHECK.check_installation(self.root, self.output, core_cli)
        self.assertEqual(report["status"], "passed")
        self.assertTrue(report["native_audit_verified"])
        audit = json.loads((self.output / "native-audit.json").read_text())
        self.assertTrue(audit["valid"], audit["issues"])
        self.assertTrue(audit["runtime_version_verified"])
        self.assertEqual(audit["instance_exports_verified"], 0)
        self.assertFalse(audit["semantic_snapshot_checked"])


if __name__ == "__main__":
    unittest.main()
