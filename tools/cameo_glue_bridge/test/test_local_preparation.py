"""Admitted local conversion must change actual native inputs, never just labels."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest
from xml.etree import ElementTree as ET

from cameo_glue_bridge.contracts import atomic_json, identity, read_json, sha
from cameo_glue_bridge.layout import export_layout, load_layout, materialize, target_element, verify_parameter_overrides
from cameo_glue_bridge.local_preparation import LocalPreparation
from cameo_glue_bridge.layout_campaign import prepare
from cameo_glue_bridge.layout_sampling import sample_study
from optics_experiments.approved_layout import package_inputs
from optics_experiments.approved_study import build_parameter_point
from optics_experiments.parameter_preparation import configuration_from_layout, declaration, PARAMETER_UNITS
from optics_experiments.return_bench import RETURN_GEOMETRY, RETURN_SETTINGS
from test_layout_pipeline import fixture

REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO/'src/python/optics_experiments'
spec = importlib.util.spec_from_file_location('approved_fixture', REPO/'src/glue/models/optics/test/test_approved_layout.py')
approved_fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(approved_fixture)


class LocalPreparationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.study, _, self.profile = fixture(self.root)
        self.base = dict(r0_path_m=.0024,profile_center_fraction=.62,profile_spread_fraction=.18,
                         wind_speed_m_s=.002,control_gain=.2,command_delay_s=.001)
        self.layout_paths = {}; self.calibrations = {}
        definition = read_json(self.study); definition['layouts'] = []
        for case in ('mcao','scao','uncorrected'):
            calibration = approved_fixture.mechanics_calibrations(case)
            xml,provenance = build_parameter_point(case,self.base,partitions=(2,2),calibrations=calibration,
                                                   mechanics_only=True,duration=.00175)
            native = package_inputs(xml,case)
            path = export_layout(xml,self.study.parent/case,layout_id=case,sysml_root='ArbitraryStudy::'+case,
                targets=native['targets'],assets=native['assets'],medium_seeds=native['medium_seeds'],
                detector_seeds=native['detector_seeds'],executor_seed_target=native['executor_seed_target'])
            layout = read_json(path);layout['targets']['executor.seed']['native_seed_bits']=32;atomic_json(path,layout)
            configuration = configuration_from_layout(path,provenance)
            cp=path.parent/'profile-map.json';atomic_json(cp,configuration)
            layout['parameter_preparation']=declaration(configuration,configuration_path=cp.name,configuration_sha256=sha(cp))
            atomic_json(path,layout);load_layout(path)
            self.layout_paths[case]=path;self.calibrations[case]=calibration
            definition['layouts'].append(dict(path=str(path.relative_to(self.study.parent)),sha256=sha(path)))
        bounds = dict(r0_path_m=(.0016,.0032),profile_center_fraction=(.55,.75),profile_spread_fraction=(.12,.25),
                      wind_speed_m_s=(.001,.004),control_gain=(.1,.3),command_delay_s=(.0005,.0015))
        definition['parameters']=[dict(id=key,unit=PARAMETER_UNITS[key],scope='system' if key in ('control_gain','command_delay_s') else 'environment',
             distribution='loguniform' if key in ('r0_path_m','wind_speed_m_s') else 'uniform',minimum=low,maximum=high,
             targets={case:[] for case in self.layout_paths},
             not_applicable={'uncorrected':'This layout has no corrective controller'} if key in ('control_gain','command_delay_s') else {})
             for key,(low,high) in bounds.items()]
        definition['sampling']=dict(method='lhs',seed='43',samples=3,replicates=2)
        atomic_json(self.study,definition)
        adapter=SOURCE/'parameter_preparation.py'
        self.registry=[dict(id='optics-profile-v1',source=dict(path=str(adapter),sha256=sha(adapter)),
            function='prepare_parameters',dependencies=[dict(path=str(SOURCE/name),sha256=sha(SOURCE/name))
                for name in ('approved_study.py','profiles.py')])]
        self.profile['local_preparers']=self.registry

    def plan(self):return sample_study(self.study,local_preparers=self.registry)

    def test_lhs_changes_real_inputs_matches_existing_builder_and_preserves_paired_seeds(self):
        plan=self.plan();self.assertEqual(plan['native_cases'],18)
        observed=[]
        for row in plan['rows']:
            case=row['layout_id'];layout=load_layout(self.layout_paths[case])
            actual,_=materialize(self.layout_paths[case],row)
            expected,_=build_parameter_point(case,row['parameters'],partitions=(2,2),
                calibrations=self.calibrations[case],mechanics_only=True,duration=.00175)
            seed_targets=set(row['seed_values'])
            def value(element,target):
                text=element.get(target['attribute']) if target.get('attribute') else element.text
                kind=target['value_type']
                if kind=='real':return float(text)
                if kind=='integer':return int(text)
                if kind in ('real_array','integer_array'):
                    parse=float if kind=='real_array' else int
                    return [] if text=='{}' else [parse(item) for item in text[1:-1].split(',')]
                return text
            for key,target in layout['targets'].items():
                if key not in seed_targets:
                    a=target_element(actual,target);b=target_element(expected,target)
                    self.assertEqual(value(a,target),value(b,target),key)
            self.assertAlmostEqual(row['parameter_preparation']['diagnostics']['reconstructed_path_r0_m'],row['parameters']['r0_path_m'])
            observed.append(row['overrides']['Medium0.r0'])
        self.assertGreater(len(set(observed)),1)
        for i in range(0,len(plan['rows']),3):
            rows=plan['rows'][i:i+3]
            self.assertEqual(len({identity(row['medium_seeds']) for row in rows}),1)
            self.assertEqual(len({row['scenario_id'] for row in rows}),1)

    def test_missing_or_changed_local_adapter_fails_without_staging(self):
        with self.assertRaisesRegex(ValueError,'not admitted'):sample_study(self.study)
        bad=deepcopy(self.registry);bad[0]['source']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'source is missing'):sample_study(self.study,local_preparers=bad)
        output=self.root/'not-prepared'
        profile=deepcopy(self.profile);profile.pop('local_preparers')
        with self.assertRaisesRegex(ValueError,'not admitted'):prepare(self.study,profile,output)
        self.assertFalse(output.exists())

    def test_config_cannot_drop_a_layer_or_redirect_to_calibration_or_seed(self):
        path=self.layout_paths['mcao'];layout=read_json(path);cp=path.parent/'profile-map.json'
        data=read_json(cp);data['layers'].pop()
        atomic_json(cp,data);layout['parameter_preparation']['configuration']['sha256']=sha(cp);atomic_json(path,layout)
        definition=read_json(self.study);definition['layouts'][0]['sha256']=sha(path);atomic_json(self.study,definition)
        with self.assertRaisesRegex(ValueError,'every physical realization'):self.plan()
        layout['parameter_preparation']['outputs'][0]='executor.seed';atomic_json(path,layout)
        with self.assertRaisesRegex(ValueError,'calibration, seed or execution'):load_layout(path)

    def test_undeclared_composite_sampling_is_rejected_and_outputs_are_only_rows(self):
        path=self.layout_paths['mcao'];layout=read_json(path);layout.pop('parameter_preparation');atomic_json(path,layout)
        definition=read_json(self.study);definition['layouts']=[dict(path=str(path.relative_to(self.study.parent)),sha256=sha(path))]
        with self.assertRaisesRegex(ValueError,'needs native targets'):sample_study(self.study,definition=definition)
        # Other layouts still exercise one shared template/resource bundle, not an XML per sample.
        definition=read_json(self.study);definition['layouts']=definition['layouts'][1:];atomic_json(self.study,definition)
        result=prepare(self.study,self.profile,self.root/'prepared')
        inputs=Path(result['input_directory'])
        self.assertEqual(len(list(inputs.rglob('*.xml'))),2)
        self.assertEqual(result['native_mode_cases'],12)
        self.assertTrue((inputs/'rows.jsonl').is_file())
        self.assertFalse(list(inputs.rglob('parameter_preparation.py')))

    def test_fast_advection_cannot_bypass_existing_builder_domain_guard(self):
        definition=read_json(self.study)
        point=dict(self.base,wind_speed_m_s=100.)
        definition['sampling']=dict(method='explicit',seed='43',replicates=1,rows=[point])
        with self.assertRaisesRegex(ValueError,'exhausts the shared phase'):
            sample_study(self.study,definition=definition,local_preparers=self.registry)
        with self.assertRaisesRegex(ValueError,'exhausts the shared phase'):
            build_parameter_point('mcao',point,partitions=(2,2),calibrations=self.calibrations['mcao'],
                                  mechanics_only=True,duration=.00175)

    def test_final_native_values_allow_float32_roundoff_but_not_small_value_scaling(self):
        row=self.plan()['rows'][0];layout=load_layout(self.layout_paths['mcao'])
        xml,_=materialize(self.layout_paths['mcao'],row)
        verify_parameter_overrides(layout,xml,row)
        key='Medium0.r0';element=target_element(xml,layout['targets'][key])
        rounded=struct.unpack('f',struct.pack('f',row['overrides'][key]))[0]
        element.text=str(rounded);verify_parameter_overrides(layout,xml,row)
        row['overrides'][key]=1e-30;element.text='1e-27'
        with self.assertRaisesRegex(ValueError,'parameter differs'):
            verify_parameter_overrides(layout,xml,row)

    def test_new_admitted_adapter_can_use_normal_python_dataclasses(self):
        path=self.layout_paths['mcao'];layout=load_layout(path)
        source=self.root/'different_adapter.py'
        source.write_text('from dataclasses import dataclass\n@dataclass\nclass Point:\n value: float\n'
            'def convert(**arguments):\n p=Point(arguments["row"]["parameters"]["weather"])\n'
            ' return {"overrides":{"Medium0.r0":p.value},"applied_parameters":["weather"]}\n')
        config=path.parent/'different-config.json';atomic_json(config,{})
        layout['parameter_preparation']=dict(adapter='different',parameters=['weather'],outputs=['Medium0.r0'],
            configuration=dict(path=config.name,sha256=sha(config)))
        registry=[dict(id='different',source=dict(path=str(source),sha256=sha(source)),function='convert')]
        engine=LocalPreparation(registry);admitted=engine.resolve(path,layout)
        row=dict(parameters=dict(weather=.003),overrides={},not_applied_parameters=['weather'],
            scenario_id='a'*64,layout_sha256=sha(path))
        result=engine.apply(admitted,layout,row,[])
        self.assertEqual(result['overrides']['Medium0.r0'],.003)
        self.assertFalse(result['not_applied_parameters'])


class FinalConfigurationSerializationTest(unittest.TestCase):
    def setUp(self):
        # Velocity is the actual first pilot's recorded final-XML rounding.
        self.expected=dict(velocity=.0030046561688778992,tiny=1.23456789e-30,
            values=[.0030046561688778992,1.23456789e-30],integer=7,label='native',enabled=True)
        self.xml=ET.fromstring('<RSIM><inputs><velocity>0.00300466</velocity><tiny>1.23457e-30</tiny>'
            '<values>{0.00300466,1.23457e-30}</values><integer>7</integer><label>native</label><enabled>1</enabled></inputs></RSIM>')
        kinds=dict(velocity='real',tiny='real',values='real_array',integer='integer',label='string',enabled='boolean')
        self.layout=dict(targets={key:dict(selector='./inputs/'+key,value_type=kind) for key,kind in kinds.items()})
        self.row=dict(overrides=self.expected)

    def test_actual_native_velocity_and_six_digit_tiny_values_are_accepted(self):
        verify_parameter_overrides(self.layout,self.xml,self.row)

    def test_tiny_scalars_and_arrays_have_no_absolute_error_floor(self):
        for key,text in (('tiny','0'),('tiny','1.23457e-27'),('values','{0.00300466,0}'),
                         ('values','{0.00300466,1.23457e-27}'),('velocity','0.00301')):
            with self.subTest(key=key,text=text):
                xml=deepcopy(self.xml);xml.find('./inputs/'+key).text=text
                with self.assertRaisesRegex(ValueError,'parameter differs'):
                    verify_parameter_overrides(self.layout,xml,self.row)

    def test_non_real_values_remain_exact(self):
        for key,text in (('integer','8'),('label','NATIVE'),('enabled','0')):
            with self.subTest(key=key):
                xml=deepcopy(self.xml);xml.find('./inputs/'+key).text=text
                with self.assertRaisesRegex(ValueError,'parameter differs'):
                    verify_parameter_overrides(self.layout,xml,self.row)


if __name__=='__main__':unittest.main()
