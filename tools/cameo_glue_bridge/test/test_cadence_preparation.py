"""Sample actual correction cadence without changing fixed sensing hardware."""
from copy import deepcopy
import unittest

from cameo_glue_bridge.contracts import atomic_json, read_json, sha
from cameo_glue_bridge.layout import load_layout, materialize, package_file
from cameo_glue_bridge.layout_sampling import sample_study
from optics_experiments import cadence_preparation as cadence
from optics_experiments import parameter_preparation as legacy_adapter
from optics_experiments.approved_study import build_parameter_point
from optics_experiments.runner import glue_xml_bytes
import test_local_preparation as legacy


class CadencePreparationTest(unittest.TestCase):
    def setUp(self):
        legacy.LocalPreparationTest.setUp(self)
        self.fixed = dict(wfs_frame_rate_hz=500, beacon_source_power_W=.2325e-6,
                          dm_actuators_across=3)
        self.configs = {}
        self.point = dict(self.base, command_delay_s=.002, outer_scale_m=.006,
                          inner_scale_m=.00012, dm_command_rate_hz=100, **self.fixed)
        definition = read_json(self.study)
        for case, path in self.layout_paths.items():
            layout = read_json(path)
            template = package_file(path.parent, layout['template']['path'])
            root, nodes = legacy_adapter._native(template.read_bytes())
            _, beacons = cadence._sensor_sources(nodes)
            for name, node in nodes.items():
                inputs = node.find('inputs')
                if inputs.find('rate') is not None:
                    inputs.find('rate').text = '500'
                if node.attrib['type'] == 'glue::System':
                    inputs.find('tstop').text = '.1'
                if node.attrib['type'] == 'Optics::PhysicalCamera':
                    inputs.find('frameRate').text = '500'
                    inputs.find('exposure').text = '.002'
                if node.attrib['type'] == 'Optics::IntegralMirrorController':
                    inputs.find('commandDelay_s').text = '.002'
                if name in beacons:
                    inputs.find('initPower').text = str(self.fixed['beacon_source_power_W'])
            template.write_bytes(glue_xml_bytes(root))
            layout['template']['sha256'] = sha(template)
            atomic_json(path, layout)
            _, provenance = build_parameter_point(case, self.base, partitions=(2, 2),
                calibrations=self.calibrations[case], mechanics_only=True, duration=.00175)
            config = cadence.configuration_from_layout(path, provenance, study_parameters=self.fixed)
            config['base']['profile_options'].update(peak_separation_fraction=0, bimodal_weight=0)
            self.configs[case] = config
            config_path = path.parent/'cadence-map.json'
            atomic_json(config_path, config)
            layout['parameter_preparation'] = cadence.declaration(config,
                configuration_path=config_path.name, configuration_sha256=sha(config_path))
            atomic_json(path, layout)
        definition['parameters'] = [dict(id=key, unit=cadence.TWELVE_PARAMETER_UNITS[key],
            scope='environment' if key in ('r0_path_m', 'profile_center_fraction',
                'profile_spread_fraction', 'wind_speed_m_s', 'outer_scale_m', 'inner_scale_m') else 'system',
            distribution='choice', values=[self.point[key]], targets={case: [] for case in self.layout_paths})
            for key in cadence.TWELVE_FEATURES]
        definition['sampling'] = dict(method='explicit', seed='43', replicates=1, rows=[self.point])
        definition['layouts'] = [dict(path=str(path.relative_to(self.study.parent)), sha256=sha(path))
                                 for path in self.layout_paths.values()]
        atomic_json(self.study, definition)
        self.registry[0].update(id='optics-cadence-v1',
            source=dict(path=str(legacy.SOURCE/'cadence_preparation.py'),
                        sha256=sha(legacy.SOURCE/'cadence_preparation.py')))
        self.registry[0]['dependencies'].append(dict(path=str(legacy.SOURCE/'parameter_preparation.py'),
            sha256=sha(legacy.SOURCE/'parameter_preparation.py')))

    def plan(self, **changes):
        definition = read_json(self.study)
        definition['sampling']['rows'] = [dict(self.point, **changes)]
        return sample_study(self.study, definition=definition, local_preparers=self.registry)

    def test_real_mapper_cadence_changes_with_fixed_controller_sensor_and_power(self):
        for rate in (100, 250, 500):
            with self.subTest(rate=rate):
                plan = self.plan(dm_command_rate_hz=rate)
                self.assertEqual(plan['native_cases'], 3)
                for row in plan['rows']:
                    actual, _ = materialize(self.layout_paths[row['layout_id']], row)
                    for node in actual.iter('simobj'):
                        kind = node.attrib['type']
                        if kind == 'Optics::LinearCommandMapper':
                            self.assertEqual(float(node.findtext('inputs/rate')), rate)
                        elif kind in ('Optics::IntegralMirrorController', 'Optics::FirstOrderMirrorSurface'):
                            self.assertEqual(float(node.findtext('inputs/rate')), 500)
                        elif kind == 'Optics::PhysicalCamera':
                            self.assertEqual(float(node.findtext('inputs/frameRate')), 500)
                            self.assertEqual(float(node.findtext('inputs/exposure')), .002)
                        elif kind == 'Optics::GaussianLaserSource':
                            expected = 1e-6 if node.get('name') == 'PrimarySource' else self.fixed['beacon_source_power_W']
                            self.assertEqual(float(node.findtext('inputs/initPower')), expected)
                        elif kind == 'Optics::VonKarmanPhaseScreen':
                            self.assertEqual(float(node.findtext('inputs/L0')), .006)
                            self.assertEqual(float(node.findtext('inputs/l0')), .00012)
                    self.assertEqual(len(row['not_applied_parameters']), 6 if row['layout_id'] == 'uncorrected' else 0)

    def test_sensor_power_or_grid_cannot_be_changed_by_row_labels(self):
        for key, value in [('beacon_source_power_W', .11625e-6), ('wfs_frame_rate_hz', 250),
                           ('dm_actuators_across', 5)]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'fixed calibration cell'):
                self.plan(**{key: value})

    def test_command_cadence_cannot_outpace_sensor_or_break_native_tick_alignment(self):
        for rate in (300, 1000):
            with self.subTest(rate=rate), self.assertRaisesRegex(ValueError, 'cadence'):
                self.plan(dm_command_rate_hz=rate)

    def test_tampered_native_sensor_power_cannot_match_metadata(self):
        path = self.layout_paths['mcao']; layout = load_layout(path)
        template = package_file(path.parent, layout['template']['path'])
        root, nodes = legacy_adapter._native(template.read_bytes())
        beacon = self.configs['mcao']['beacon_sources'][0]
        nodes[beacon].find('inputs/initPower').text = '.11625e-6'
        parameters = read_json(self.study)['parameters']
        with self.assertRaisesRegex(ValueError, 'fixed calibration-cell'):
            cadence.prepare_parameters(layout=layout, configuration=self.configs['mcao'],
                row=dict(parameters=self.point, overrides={}), parameters=parameters,
                template_xml=glue_xml_bytes(root))


if __name__ == '__main__':
    unittest.main()
