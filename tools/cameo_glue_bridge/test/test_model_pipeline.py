"""Actual source-bound configuration preparation and streaming contract tests."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import json
import os
import signal
import tarfile
import tempfile
import unittest

from cameo_glue_bridge.compiler import compile_campaign
from cameo_glue_bridge.contracts import identity,read_json,sealed,sha
from cameo_glue_bridge.launcher import load_model
from cameo_glue_bridge.launcher import launch,health
from cameo_glue_bridge.console import Console
from cameo_glue_bridge.model_export import CANONICALIZATION_VERSION,PRESENTATION_CANONICALIZATION_VERSION,architecture_identity,architecture_tokens,export,numeric_token,without_comments
from cameo_glue_bridge.sampling import LEGACY_IDENTITY_VERSION,SEMANTIC_IDENTITY_VERSION,mapping_identity_version,sample
from cameo_glue_bridge.staging import stage
from test_bridge import fixture


REPO=Path(__file__).resolve().parents[3]
LEG=Path(__file__).resolve().parent/'fixtures'
MODEL=LEG/'sysml/AdaptiveOptics.sysml'
PRIOR=Path(os.environ.get('AO_STUDY_LEGACY_CALIBRATION_FIXTURE',str(REPO/'output/legacy-calibration-fixture')))
PROOF='AOStudy::AOExperiments::toolingProofStudy'


class PresentationArchitectureTest(unittest.TestCase):
    """Presentation is separate from the mapped physical prescription."""
    BASE='package AOStudy { part bench { attribute diameter = 2.0; } }'
    VIEW="view 'Interconnection View' : DS_Views::SymbolicViews::iv { expose bench::**; }"

    def tokens(self,text):
        return architecture_tokens(without_comments(text),PRESENTATION_CANONICALIZATION_VERSION)

    def test_profile_requires_explicit_matching_normalization_and_sampling_versions(self):
        self.assertEqual(mapping_identity_version({}),LEGACY_IDENTITY_VERSION)
        self.assertEqual(mapping_identity_version(dict(architecture_identity_version=PRESENTATION_CANONICALIZATION_VERSION,
            sampling_identity_version=SEMANTIC_IDENTITY_VERSION)),SEMANTIC_IDENTITY_VERSION)
        for mapping in (dict(architecture_identity_version=PRESENTATION_CANONICALIZATION_VERSION),
                        dict(architecture_identity_version=CANONICALIZATION_VERSION,sampling_identity_version=SEMANTIC_IDENTITY_VERSION),
                        dict(sampling_identity_version='unknown')):
            with self.subTest(mapping=mapping),self.assertRaises(ValueError):mapping_identity_version(mapping)

    def test_documented_cameo_view_preserves_only_v3_physical_identity(self):
        changed=self.BASE[:-1]+self.VIEW+'}'
        self.assertNotEqual(architecture_tokens(self.BASE,CANONICALIZATION_VERSION),architecture_tokens(changed,CANONICALIZATION_VERSION))
        self.assertEqual(self.tokens(self.BASE),self.tokens(changed))
        self.assertNotEqual(self.tokens(self.BASE),self.tokens(changed.replace('diameter = 2.0','diameter = 2.1')))

    def test_view_definition_import_exposition_and_rendering_are_presentation(self):
        addition="""
        package AOPresentation {
            private import DS_Views::SymbolicViews::*;
            view def 'Optical layout' :> DS_Views::SymbolicViews::iv {
                render Views::asInterconnectionDiagram;
            }
            view 'Inspect // near' : 'Optical layout' {
                doc /* braces { } and part declarations in documentation */
                private import AOStudy::bench;
                expose AOStudy::bench::**;
                rendering asDiagram ::> Views::asInterconnectionDiagram;
                filter @SysML::Systems::PartUsage;
                view detail : DS_Views::SymbolicViews::gv;
            }
        }
        """
        self.assertEqual(self.tokens(self.BASE),self.tokens(self.BASE+addition))

    def test_unknown_and_physical_view_members_fail_explicitly(self):
        for member in ('part hiddenMirror : DeformableMirror;',
                       'attribute actuatorColumns = 12;',
                       'bind testbed = otherBench;',
                       'connect source.output to receiver.input;',
                       'render customRenderer { part hidden : Lens; }',
                       'mystery presentationData;'):
            model=self.BASE+" view unsafe : DS_Views::SymbolicViews::iv { "+member+' }'
            with self.subTest(member=member),self.assertRaises(ValueError):self.tokens(model)

    def test_physics_beside_views_and_nonpresentation_imports_are_retained(self):
        additions=[
            'package AOPresentation { '+self.VIEW+' part extraMirror : DeformableMirror; }',
            'private import OtherPhysics::*; '+self.VIEW,
            self.VIEW+' bind testbed = otherBench;',
        ]
        for addition in additions:
            with self.subTest(addition=addition):self.assertNotEqual(self.tokens(self.BASE),self.tokens(self.BASE+addition))

    def test_unterminated_and_unsupported_view_syntax_is_rejected(self):
        for addition in ('view incomplete { expose bench;',
                         "view 'layout' { expose bench::* { part hidden; } }",
                         "view 'layout' = primarySource;", "view 'layout' { render ; }"):
            with self.subTest(addition=addition),self.assertRaises(ValueError):self.tokens(self.BASE+addition)

    def test_semantic_sampling_retains_points_and_seeds_but_records_raw_sources(self):
        original=sample(export(MODEL,PROOF),MODEL,identity_version=SEMANTIC_IDENTITY_VERSION)
        variants=[MODEL.read_text()+'\n// Presentation note only\n',
                  MODEL.read_text().replace('0.0005','5.0E-4'),
                  MODEL.read_text()+"\npackage AOPresentation { "+self.VIEW.replace('bench::**','AOStudy::AOBench::pilotBench::**')+' }',
                  (LEG/'sysml/cameo-export-v1.sysml').read_text()]
        with tempfile.TemporaryDirectory()as directory:
            raw_hashes={original['model']['source_sha256']}
            for index,text in enumerate(variants):
                path=Path(directory)/(str(index)+'.sysml');path.write_text(text)
                result=sample(export(path,PROOF),path,identity_version=SEMANTIC_IDENTITY_VERSION)
                self.assertEqual(original['design_id'],result['design_id'])
                self.assertEqual(original['trials'],result['trials'])
                raw_hashes.add(result['model']['source_sha256'])
            self.assertEqual(len(raw_hashes),1+len(variants))
            # Legacy/default behavior is deliberately unchanged, even where a
            # presentation-only byte edit gives different realization seeds.
            changed=Path(directory)/'comment.sysml';changed.write_text(variants[0])
            legacy=sample(export(MODEL,PROOF),MODEL)
            explicit=sample(export(MODEL,PROOF),MODEL,identity_version=LEGACY_IDENTITY_VERSION)
            self.assertEqual(legacy,explicit)
            self.assertNotEqual(legacy['design_id'],sample(export(changed,PROOF),changed)['design_id'])

    def test_semantic_sampling_changes_for_real_parameter_or_seed_edits(self):
        original=sample(export(MODEL,PROOF),MODEL,identity_version=SEMANTIC_IDENTITY_VERSION)
        edits=[('minimum = 0.0016','minimum = 0.0017'),('samplingSeed = 20261108','samplingSeed = 20261109')]
        with tempfile.TemporaryDirectory()as directory:
            for old,new in edits:
                path=Path(directory)/'changed.sysml';path.write_text(MODEL.read_text().replace(old,new))
                self.assertNotEqual(path.read_text(),MODEL.read_text())
                result=sample(export(path,PROOF),path,identity_version=SEMANTIC_IDENTITY_VERSION)
                self.assertNotEqual(original['design_id'],result['design_id'])
                self.assertNotEqual(original['trials'][0]['realization_seed'],result['trials'][0]['realization_seed'])
                self.assertNotEqual(original['trials'][0]['parameters'],result['trials'][0]['parameters'])


def mapping(policy):
    preparation=read_json(PRIOR/'preparation.json')
    return sealed(dict(schema='cameo-glue-native-mapping-v1',architecture_identity=architecture_identity(MODEL),
        architecture_identity_version=CANONICALIZATION_VERSION,
        baseline_study=dict(path=str(PRIOR/'candidate-study.json'),sha256=sha(PRIOR/'candidate-study.json')),
        calibration_bundle=dict(path=str(PRIOR/'source-calibration.json'),sha256=sha(PRIOR/'source-calibration.json'),identity=preparation['source_bundle']['identity']),
        execution_software_identity=preparation['execution_software_identity'],
        supported_modes={'none':'none','mcao':'two'},maximum_cases=10000,
        parameter_bounds={x['parameterName']:[x['minimum'],x['maximum']]for x in export(MODEL)['study']['parameterRanges']},
        release=policy['approved_releases'][0],python=policy['approved_python'][0],
        native_timeout_s=600,native_output_cap_bytes=100000000,
        resources=dict(partition='all',max_concurrent_jobs=2,cpus_per_task=2,memory_mb=16000,time_limit_s=900,minimum_gpu_memory_mb=22000,gpu_type=None)))


@unittest.skipUnless((PRIOR/'preparation.json').is_file(), 'Historical calibrated prototype fixture is external; generic layout pipeline tests remain active')
class ModelPipelineTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.policy,self.campaign,self.profile=fixture(self.root)
        self.mapping=mapping(self.policy)

    def tearDown(self):self.temp.cleanup()

    def test_exact_numeric_spelling_and_standard_alias_are_equivalent(self):
        a='package AOStudy { private import ISQ::*; attribute exposure : TimeValue = 0.0005[s]; }'
        b='package AOStudy { private import ISQ::*; attribute exposure : DurationValue = 5.0E-4 [s]; }'
        self.assertEqual(architecture_tokens(a,CANONICALIZATION_VERSION),architecture_tokens(b,CANONICALIZATION_VERSION))
        # Decimal canonicalization must not round through the ambient Decimal
        # context or a float, even for values longer than its usual precision.
        self.assertEqual(numeric_token('123456789012345678901234567890.00'),numeric_token('1.2345678901234567890123456789E29'))
        self.assertNotEqual(numeric_token('0.0005'),numeric_token('0.00050000000000000000000000001'))
        a='package AOExperiments { private import AOBench::*; bind testbed = AOBench::pilotBench; }'
        b='package AOExperiments { private import AOBench::*; bind testbed = pilotBench; }'
        self.assertEqual(architecture_tokens(a,CANONICALIZATION_VERSION),architecture_tokens(b,CANONICALIZATION_VERSION))

    def test_custom_type_member_and_string_alias_names_are_preserved(self):
        pairs=[('attribute exposure : TimeValue;','attribute exposure : DurationValue;'),
               ('private import ISQ::*; attribute exposure : Custom::TimeValue;','private import ISQ::*; attribute exposure : Custom::DurationValue;'),
               ('private import ISQ::*; attribute TimeValue : Real;','private import ISQ::*; attribute DurationValue : Real;'),
               ('private import ISQ::*; attribute def TimeValue; attribute exposure : TimeValue;',
                'private import ISQ::*; attribute def TimeValue; attribute exposure : DurationValue;'),
               ('package StandardScope { private import ISQ::*; } package CustomScope { attribute exposure : TimeValue; }',
                'package StandardScope { private import ISQ::*; } package CustomScope { attribute exposure : DurationValue; }'),
               ('attribute note = "TimeValue";','attribute note = "DurationValue";')]
        for a,b in pairs:
            self.assertNotEqual(architecture_tokens(a,CANONICALIZATION_VERSION),architecture_tokens(b,CANONICALIZATION_VERSION))

    def test_actual_model_generates_native_xml_not_manual_campaign(self):
        definition=export(MODEL,PROOF)
        result=compile_campaign(definition,MODEL,self.mapping,self.policy,self.root/'prepared')
        self.assertEqual(result['physical_trials'],1);self.assertEqual(result['native_mode_cases'],2)
        self.assertEqual({j['mode']for j in result['campaign']['jobs']},{'none','mcao'})
        self.assertEqual(result['native_invocations'],0)
        directory=Path(result['input_directory'])
        for job in result['campaign']['jobs']:
            local=directory/'configurations'/('000000-'+job['mode']+'.xml')
            self.assertEqual(sha(local),job['request']['xml']['sha256'])
            self.assertIn('Optics::FresnelFFTPropagation',local.read_text())
            self.assertIn('Optics::VonKarmanPhaseScreen',local.read_text())
        other=compile_campaign(definition,MODEL,self.mapping,self.policy,self.root/'prepared-again')
        self.assertEqual(result['campaign']['identity'],other['campaign']['identity'])

    def test_proper_scao_is_not_silently_mapped_or_dropped(self):
        with self.assertRaisesRegex(ValueError,'Proper SCAO'):
            compile_campaign(export(MODEL),MODEL,self.mapping,self.policy,self.root/'unsupported')

    def test_presentation_only_addition_generates_identical_native_optics(self):
        changed=self.root/'with-view.sysml'
        changed.write_text(MODEL.read_text()+"\npackage AOPresentation { view 'Bench layout' : DS_Views::SymbolicViews::iv { expose AOStudy::AOBench::pilotBench::**; } }\n")
        mapping_v3={k:v for k,v in self.mapping.items()if k!='identity'}
        mapping_v3.update(architecture_identity_version=PRESENTATION_CANONICALIZATION_VERSION,
                          architecture_identity=architecture_identity(MODEL,PRESENTATION_CANONICALIZATION_VERSION),
                          sampling_identity_version=SEMANTIC_IDENTITY_VERSION)
        mapping_v3=sealed(mapping_v3)
        original=compile_campaign(export(MODEL,PROOF),MODEL,mapping_v3,self.policy,self.root/'without-view')
        viewed=compile_campaign(export(changed,PROOF),changed,mapping_v3,self.policy,self.root/'with-view')
        self.assertEqual([j['request']['xml']['sha256']for j in original['campaign']['jobs']],
                         [j['request']['xml']['sha256']for j in viewed['campaign']['jobs']])
        self.assertNotEqual(original['campaign']['model']['source_sha256'],viewed['campaign']['model']['source_sha256'])
        state=self.root/'console-v3';state.mkdir(mode=0o700);load_model(state,changed,PROOF)
        profile=deepcopy(self.profile);profile['compiler']=mapping_v3
        preview=Console(profile,state,client=object()).operation('sample-current',{})
        self.assertEqual(preview['design_id'],viewed['campaign']['sampling_design_id'])
        self.assertEqual(preview['trials'],read_json(Path(viewed['input_directory'])/'sampled-design.json')['trials'])
        changed.write_text(changed.read_text().replace('attribute actuatorColumns : Integer','attribute actuatorColumns : Real',1))
        with self.assertRaisesRegex(ValueError,'Physical architecture changed'):
            compile_campaign(export(changed,PROOF),changed,mapping_v3,self.policy,self.root/'changed-hardware-with-view')

    def test_unmapped_hardware_edit_rejected(self):
        changed=self.root/'changed.sysml';changed.write_text(MODEL.read_text().replace('actuatorColumns = 4','actuatorColumns = 5',1))
        # If the physical source uses another spelling, still perform an
        # unambiguously physical type change rather than a study-literal edit.
        if changed.read_bytes()==MODEL.read_bytes():changed.write_text(MODEL.read_text().replace('attribute actuatorColumns : Integer','attribute actuatorColumns : Real',1))
        with self.assertRaisesRegex(ValueError,'Physical architecture changed'):
            compile_campaign(export(changed,PROOF),changed,self.mapping,self.policy,self.root/'changed-output')

    def test_study_cannot_redirect_the_physical_adapter(self):
        for old,new in [('bind testbed = AOBench::pilotBench;','bind testbed = AOBench::scaoBench;'),
                        ('"atmosphere.friedParameter"','"otherAtmosphere.friedParameter"'),
                        (':>> unit = "m";',':>> unit = "cm";')]:
            changed=self.root/'changed-target.sysml';changed.write_text(MODEL.read_text().replace(old,new))
            self.assertNotEqual(MODEL.read_text(),changed.read_text())
            self.assertNotEqual(architecture_identity(MODEL),architecture_identity(changed))

    def test_remote_staging_verifies_and_reuses_exact_input_bundle(self):
        result=compile_campaign(export(MODEL,PROOF),MODEL,self.mapping,self.policy,self.root/'prepared')
        directory=Path(result['input_directory'])
        wire=BytesIO()
        with tarfile.open(fileobj=wire,mode='w')as tar:
            tar.add(directory/'bundle-manifest.json',arcname='bundle-manifest.json')
            for name in sorted(result['bundle_manifest']['files']):tar.add(directory/name,arcname=name)
        receipt=stage(self.policy,BytesIO(wire.getvalue()));again=stage(self.policy,BytesIO(wire.getvalue()))
        self.assertTrue(receipt['verified']);self.assertFalse(receipt['reused']);self.assertTrue(again['reused'])
        manifest=result['bundle_manifest'];self.assertEqual(receipt['bundle_identity'],manifest['identity'])
        staged=Path(receipt['path']);first=next(iter(manifest['files']));(staged/first).write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError,'Previously staged input changed'):stage(self.policy,BytesIO(wire.getvalue()))

    def test_selected_model_snapshot_loaded_with_explicit_element(self):
        state=self.root/'console';state.mkdir(mode=0o700)
        definition=load_model(state,MODEL,PROOF)
        self.assertEqual(definition['model']['element'],PROOF)
        self.assertEqual(definition['study']['correctionModes'],['none','mcao'])

    def test_console_builds_and_stages_from_selected_model(self):
        from cameo_glue_bridge.contracts import atomic_json
        profile=deepcopy(self.profile);profile['compiler']=self.mapping
        state=self.root/'console';state.mkdir(mode=0o700);load_model(state,MODEL,PROOF)
        policy=self.policy
        class Client:
            def stage_bundle(self,directory):
                directory=Path(directory);manifest=read_json(directory/'bundle-manifest.json');wire=BytesIO()
                with tarfile.open(fileobj=wire,mode='w')as tar:
                    tar.add(directory/'bundle-manifest.json',arcname='bundle-manifest.json')
                    for name in sorted(manifest['files']):tar.add(directory/name,arcname=name)
                return stage(policy,BytesIO(wire.getvalue()))
        result=Console(profile,state,client=Client()).operation('prepare-current',{})
        self.assertEqual(result['native_mode_cases'],2);self.assertTrue(result['stage_receipt']['verified'])
        self.assertEqual(result['campaign']['model']['element'],PROOF)
        self.assertEqual(result['submission_status'],'prepared-not-submitted')

    def test_launcher_exit_and_reopen_reuse_same_independent_console(self):
        from cameo_glue_bridge.contracts import atomic_json
        profile_path=self.root/'client.json';atomic_json(profile_path,self.profile)
        state=self.root/'detached-console';session=state/'session.json';props=state/'session.properties'
        first=launch(profile_path,state,session,props,model=MODEL,element=PROOF)
        record=read_json(session)
        try:
            self.assertTrue(health(record,identity(self.profile)))
            again=launch(profile_path,state,session,props)
            self.assertEqual(first['url'],again['url']);self.assertEqual(again['status'],'existing-console')
            self.assertIn('token=',props.read_text())
            self.assertNotIn(record['token'],json.dumps(first))
        finally:
            stat=Path('/proc',str(record['pid']),'stat')
            if stat.exists()and stat.read_text().rsplit(')',1)[1].split()[19]==record['process_start_ticks']:
                os.kill(record['pid'],signal.SIGTERM)


if __name__=='__main__':unittest.main()
