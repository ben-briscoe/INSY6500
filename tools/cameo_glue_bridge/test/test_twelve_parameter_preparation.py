"""Twelve physical inputs must map to native values or a pinned calibration cell."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from cameo_glue_bridge.contracts import atomic_json, read_json, sha
from cameo_glue_bridge.layout import load_layout, materialize
from cameo_glue_bridge.layout_sampling import sample_study
from optics_experiments.approved_layout import package_inputs
from optics_experiments.approved_study import build_parameter_point
from optics_experiments.parameter_preparation import (configuration_from_layout, declaration,
    prepare_parameters, TWELVE_FEATURES, TWELVE_PARAMETER_UNITS)
from optics_experiments.return_bench import RETURN_GEOMETRY, RETURN_SETTINGS
import test_local_preparation as legacy


class TwelveParameterPreparationTest(unittest.TestCase):
    def setUp(self):
        legacy.LocalPreparationTest.setUp(self)
        self.fixed=dict(wfs_frame_rate_hz=1000,nominal_wfs_photons_per_exposure=5e8,dm_actuators_across=3)
        self.upgrade()

    def upgrade(self):
        from cameo_glue_bridge.layout import export_layout
        definition=read_json(self.study)
        for case,path in self.layout_paths.items():
            xml,provenance=build_parameter_point(case,self.base,partitions=(2,2),
                calibrations=self.calibrations[case],mechanics_only=True,duration=.00175)
            # The existing fixture's own verified template and target package.
            config=configuration_from_layout(path,provenance,study_parameters=self.fixed)
            config['profile_options'].update(peak_separation_fraction=0,bimodal_weight=0)
            cp=path.parent/'profile-map.json';atomic_json(cp,config)
            layout=read_json(path);layout['parameter_preparation']=declaration(config,
                configuration_path=cp.name,configuration_sha256=sha(cp));atomic_json(path,layout)
        point=dict(self.base,outer_scale_m=.006,inner_scale_m=.00012,
                   dm_command_rate_hz=1000,**self.fixed)
        definition['parameters']=[dict(id=key,unit=TWELVE_PARAMETER_UNITS[key],scope='environment' if key in
            ('r0_path_m','profile_center_fraction','profile_spread_fraction','wind_speed_m_s','inner_scale_m','outer_scale_m') else 'system',
            distribution='choice',values=[point[key]],targets={case:[] for case in self.layout_paths},
            not_applicable={'uncorrected':'No sensing or correction hardware'} if key in
            ('control_gain','command_delay_s','wfs_frame_rate_hz','dm_command_rate_hz','nominal_wfs_photons_per_exposure','dm_actuators_across') else {})
            for key in TWELVE_FEATURES]
        definition['sampling']=dict(method='explicit',seed='43',replicates=1,rows=[point])
        definition['layouts']=[dict(path=str(path.relative_to(self.study.parent)),sha256=sha(path))
                               for path in self.layout_paths.values()]
        atomic_json(self.study,definition)

    def plan(self,point=None):
        definition=read_json(self.study)
        if point is not None:definition['sampling']['rows']=[point]
        return sample_study(self.study,definition=definition,local_preparers=self.registry)

    def point(self):return dict(read_json(self.study)['sampling']['rows'][0])

    def test_all_native_screens_and_control_clocks_change_without_sensor_resource_or_seed_changes(self):
        plans=[self.plan(dict(self.point(),dm_command_rate_hz=rate)) for rate in (1000,4000)]
        for plan in plans:
            self.assertEqual(plan['native_cases'],3)
            for row in plan['rows']:
                actual,_=materialize(self.layout_paths[row['layout_id']],row)
                objects={n.attrib['name']:n for n in actual.findall('.//simobj')}
                for node in objects.values():
                    kind=node.attrib['type']
                    if kind=='Optics::VonKarmanPhaseScreen':
                        self.assertEqual(float(node.findtext('inputs/L0')),.006)
                        self.assertEqual(float(node.findtext('inputs/l0')),.00012)
                    if kind in ('Optics::IntegralMirrorController','Optics::LinearCommandMapper'):
                        self.assertEqual(float(node.findtext('inputs/rate')),row['parameters']['dm_command_rate_hz'])
                    if kind=='Optics::PhysicalCamera':
                        self.assertEqual(float(node.findtext('inputs/frameRate')),1000)
                        self.assertEqual(float(node.findtext('inputs/exposure')),.0005)
                self.assertEqual(row['parameter_preparation']['diagnostics']['fixed_calibration_cell'],self.fixed)
                self.assertAlmostEqual(row['parameter_preparation']['diagnostics']['reconstructed_path_r0_m'],.0024)
                if row['layout_id']=='uncorrected':
                    self.assertEqual(len(row['not_applied_parameters']),6)
                else:self.assertFalse(row['not_applied_parameters'])
        self.assertEqual([r['medium_seeds'] for r in plans[0]['rows']],
                         [r['medium_seeds'] for r in plans[1]['rows']])

    def test_sensor_and_actuator_choices_cannot_relabel_an_existing_calibration_cell(self):
        for key,value in [('wfs_frame_rate_hz',2000),('nominal_wfs_photons_per_exposure',3.125e7),('dm_actuators_across',5)]:
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError,'fixed calibration cell'):
                    self.plan(dict(self.point(),**{key:value}))
        with self.assertRaisesRegex(ValueError,'fixed calibration cell'):
            self.plan(dict(self.point(),dm_actuators_across=3.0))

    def test_command_delay_uses_surface_acceptance_clock_without_changing_requested_native_delay(self):
        for requested, expected in ((.0011, .00125), (.00125, .00125), (.0029, .003)):
            for row in self.plan(dict(self.point(),command_delay_s=requested))['rows']:
                diagnostics=row['parameter_preparation']['diagnostics']
                if row['layout_id']=='uncorrected':
                    self.assertEqual(diagnostics['effective_command_delays_s'],{})
                    continue
                self.assertTrue(all(value==expected for value in diagnostics['effective_command_delays_s'].values()))
                self.assertTrue(all(clock['rate_hz']==4000 for clocks in diagnostics['surface_clock_map'].values() for clock in clocks))
                actual,_=materialize(self.layout_paths[row['layout_id']],row)
                for node in actual.findall('.//simobj'):
                    if node.attrib['type']=='Optics::IntegralMirrorController':
                        self.assertEqual(float(node.findtext('inputs/commandDelay_s')),requested)
                        self.assertEqual(float(node.findtext('inputs/rate')),1000)
                    elif node.attrib['type']=='Optics::FirstOrderMirrorSurface':
                        self.assertEqual(float(node.findtext('inputs/rate')),4000)

    def test_mapped_surface_clock_cannot_be_omitted_or_misreported(self):
        path=self.layout_paths['mcao'];layout=read_json(path);cp=path.parent/'profile-map.json';original=read_json(cp)
        for mutate in (lambda c:c['controllers'][0].pop('surfaces'),
                       lambda c:c['controllers'][0]['surfaces'][0].update(rate_hz=1000)):
            config=deepcopy(original);mutate(config);atomic_json(cp,config)
            layout['parameter_preparation']['configuration']['sha256']=sha(cp);atomic_json(path,layout)
            definition=read_json(self.study)
            for item in definition['layouts']:
                if item['path']==str(path.relative_to(self.study.parent)):item['sha256']=sha(path)
            atomic_json(self.study,definition)
            with self.assertRaisesRegex(ValueError,'mirror-surface acceptance clocks'):self.plan()

    def test_invalid_scales_clock_or_noncausal_delay_are_rejected(self):
        for values,message in [({'inner_scale_m':0},'Inner and outer'),
                               ({'inner_scale_m':.006},'Inner and outer'),
                               ({'outer_scale_m':float('inf')},'finite|JSON compliant'),
                               ({'dm_command_rate_hz':3000},'optical-clock divisor'),
                               ({'dm_command_rate_hz':1000,'command_delay_s':.0005},'causal delay')]:
            with self.subTest(values=values):
                with self.assertRaisesRegex(ValueError,message):self.plan(dict(self.point(),**values))

    def test_map_cannot_omit_a_clock_or_change_a_fixed_native_setting(self):
        case='mcao';path=self.layout_paths[case];layout=read_json(path);cp=path.parent/'profile-map.json';original=read_json(cp)
        for mutate,message in [(lambda c:c['clocks'].pop(),'every mapper'),
                               (lambda c:c['fixed_native'].pop(),'every native'),
                               (lambda c:c['fixed_native'][0].update(value=123),'setting changed')]:
            config=deepcopy(original);mutate(config);atomic_json(cp,config)
            layout['parameter_preparation']['configuration']['sha256']=sha(cp);atomic_json(path,layout)
            definition=read_json(self.study)
            for item in definition['layouts']:
                if item['path']==str(path.relative_to(self.study.parent)):item['sha256']=sha(path)
            atomic_json(self.study,definition)
            with self.assertRaisesRegex(ValueError,message):self.plan()

    def test_nominal_photon_witness_uses_pupil_energy_not_electron_count(self):
        path=self.layout_paths['mcao'];_,provenance=build_parameter_point('mcao',self.base,partitions=(2,2),
            calibrations=self.calibrations['mcao'],mechanics_only=True,duration=.00175)
        metadata=dict(self.fixed,nominal_photon_evidence={'NF':dict(pupil_power_W=1e-6,exposure_s=.0005,wavelength_nm=1070)})
        with self.assertRaisesRegex(ValueError,'photon evidence differs'):
            configuration_from_layout(path,provenance,study_parameters=metadata)

    def test_far_center_tail_and_maximum_wind_fit_the_admitted_32_layer_domain(self):
        from cameo_glue_bridge.layout import export_layout
        geometry=replace(RETURN_GEOMETRY,grid_size=1280,grid_pitch_m=4e-6)
        settings=replace(RETURN_SETTINGS,basis=replace(RETURN_SETTINGS.basis,influence_columns=5,influence_rows=5),
            turbulence=replace(RETURN_SETTINGS.turbulence,domain_columns=2000,domain_rows=2000,
                view_first_column=360,view_first_row=360))
        calibrations=legacy.approved_fixture.mechanics_calibrations('scao',geometry,settings)
        options=dict(peak_separation_fraction=0,bimodal_weight=0)
        xml,provenance=build_parameter_point('scao',self.base,geometry=geometry,settings=settings,
            partitions=(16,16),profile_options=options,calibrations=calibrations,mechanics_only=True,duration=.08025)
        native=package_inputs(xml,'scao');path=export_layout(xml,self.root/'endpoints',layout_id='scao',
            sysml_root='Study::scao',targets=native['targets'],assets=native['assets'],
            medium_seeds=native['medium_seeds'],detector_seeds=native['detector_seeds'],
            executor_seed_target=native['executor_seed_target'])
        config=configuration_from_layout(path,provenance,study_parameters=dict(self.fixed,dm_actuators_across=5))
        layout=load_layout(path);wire=(path.parent/layout['template']['path']).read_bytes()
        parameters=read_json(self.study)['parameters']
        for center in (.55,.98):
            for spread in (.06,.20):
                point=dict(self.point(),profile_center_fraction=center,profile_spread_fraction=spread,
                           r0_path_m=.0004,wind_speed_m_s=.016,dm_actuators_across=5)
                result=prepare_parameters(layout=layout,configuration=config,row=dict(parameters=point,overrides={}),
                    parameters=parameters,template_xml=wire)
                self.assertEqual(result['diagnostics']['native_realizations'],32)
                self.assertAlmostEqual(result['diagnostics']['reconstructed_path_r0_m'],.0004)
        with self.assertRaisesRegex(ValueError,'exhausts the shared phase'):
            prepare_parameters(layout=layout,configuration=config,
                row=dict(parameters=dict(point,wind_speed_m_s=.02),overrides={}),parameters=parameters,template_xml=wire)


if __name__=='__main__':unittest.main()
