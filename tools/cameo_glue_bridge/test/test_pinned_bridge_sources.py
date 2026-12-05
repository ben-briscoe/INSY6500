"""Client-only updates may package an unchanged verified worker closure."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from cameo_glue_bridge.console import Console
from cameo_glue_bridge.contracts import identity, sealed, sha, validate_campaign
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.worker_sources import validate_profile_campaign
from test_layout_pipeline import fixture


class PinnedBridgeSourcesTest(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name)
        self.study,_,self.profile=fixture(self.root)
        import cameo_glue_bridge.layout_campaign as campaign_module
        self.module=campaign_module
        self.source_root=Path(campaign_module.__file__).parent
        self.frozen=self.root/'frozen';self.frozen.mkdir()
        for name in self.profile['deployment']['bridge_sources']:
            shutil.copyfile(self.source_root/name,self.frozen/name)

    def test_new_client_can_package_only_the_exact_existing_worker_sources(self):
        original=deepcopy(self.profile['deployment'])
        self.profile['bridge_source_root']=str(self.frozen)
        newer=self.root/'new-client';newer.mkdir()
        (newer/'layout_campaign.py').write_text('# Different local client version\n')
        with patch.object(self.module,'__file__',str(newer/'layout_campaign.py')):
            result=prepare(self.study,self.profile,self.root/'prepared')
        self.assertEqual(self.profile['deployment'],original)
        self.assertEqual(result['campaign']['bridge_identity'],identity(original['bridge_sources']))
        inputs=Path(result['input_directory'])
        for name in original['bridge_sources']:
            self.assertEqual((inputs/'bridge-source'/name).read_bytes(),(self.frozen/name).read_bytes())
        self.assertEqual(json.loads((inputs/'bridge-source-closure.json').read_text()),original['bridge_sources'])
        self.assertEqual(result['native_invocations'],0)
        self.assertEqual(result['submission_status'],'prepared-not-submitted')

    def test_selected_directory_cannot_adopt_changed_or_missing_worker_bytes(self):
        self.profile['bridge_source_root']=str(self.frozen)
        target=self.frozen/'contracts.py'
        target.write_text('# Changed worker source\n')
        with self.assertRaisesRegex(ValueError,'differs from the deployed closure'):
            prepare(self.study,self.profile,self.root/'changed')
        target.unlink()
        with self.assertRaisesRegex(ValueError,'differs from the deployed closure'):
            prepare(self.study,self.profile,self.root/'missing')

    def test_default_client_directory_is_still_subject_to_existing_checksum_checks(self):
        prepare(self.study,self.profile,self.root/'default')
        with patch.object(self.module,'__file__',str(self.root/'absent-client/layout_campaign.py')):
            with self.assertRaisesRegex(ValueError,'differs from the deployed closure'):
                prepare(self.study,self.profile,self.root/'no-override')

    def test_override_rejects_relative_missing_and_symlink_directories(self):
        link=self.root/'linked';link.symlink_to(self.frozen,target_is_directory=True)
        for value in ('relative/path',str(self.root/'missing'),str(link),42):
            with self.subTest(value=value):
                profile=dict(self.profile,bridge_source_root=value)
                with self.assertRaisesRegex(ValueError,'absolute local bridge source directory'):
                    prepare(self.study,profile,self.root/('invalid-'+str(len(str(value)))))

    def test_prepare_review_and_register_use_selected_release_without_weakening_current_worker(self):
        # A released worker may predate the current generic native runner.
        # Its own validator remains authoritative for that exact pinned release.
        source=self.frozen/'layout_campaign.py'
        source.write_text(source.read_text().replace(
            "'layout_sampling.py', 'layout_campaign.py', 'layout_worker.py', 'native_runner.py'",
            "'layout_sampling.py', 'layout_campaign.py', 'layout_worker.py'"))
        (self.frozen/'native_runner.py').unlink()
        policy=deepcopy(self.profile['deployment']);policy.pop('identity')
        policy['bridge_sources']={path.name:sha(path) for path in self.frozen.glob('*.py')}
        self.profile['deployment']=sealed(policy)
        self.profile['bridge_source_root']=str(self.frozen)
        calls=[]

        class OfflineClient:
            def stage_bundle(self,directory):
                calls.append(('stage',str(directory)))
                return dict(status='offline-test')

            def invoke(self,operation,**payload):
                calls.append((operation,payload))
                return dict(status='offline-test')

        console=Console(self.profile,self.root/'console',client=OfflineClient())
        prepared=console.operation('generic-prepare',dict(path=str(self.study)))
        campaign=prepared['campaign']
        self.assertEqual(prepared['stage_receipt']['status'],'offline-test')
        reviewed=console.operation('preview',dict(campaign=campaign))
        self.assertEqual(reviewed['native_cases'],16)
        registered=console.operation('register',dict(campaign=campaign))
        self.assertEqual(registered['status'],'offline-test')
        self.assertEqual([operation for operation,_ in calls],['stage','register'])
        self.assertEqual(calls[1][1]['campaign'],campaign)
        with self.assertRaisesRegex(ValueError,'complete pinned bridge source closure'):
            validate_campaign(campaign,self.profile['deployment'])
        altered=deepcopy(campaign);altered['jobs'][0]['request']['backend']='cuda'
        with self.assertRaisesRegex(ValueError,'identity|seal'):
            validate_profile_campaign(altered,self.profile)


if __name__=='__main__':unittest.main()
