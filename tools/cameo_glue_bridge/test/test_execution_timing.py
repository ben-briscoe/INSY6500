"""A declared timing class must reach both the native XML and scoring record."""
from copy import deepcopy
import unittest

from cameo_glue_bridge.contracts import atomic_json, read_json, sha
from cameo_glue_bridge.layout import materialize, package_file
from optics_experiments import cadence_preparation as cadence
from optics_experiments.execution_timing import scoring_window
from optics_experiments.runner import glue_xml_bytes
import test_cadence_preparation as fixture
import test_local_preparation as legacy


POLICY = dict(schema='glue-scoring-window-policy-v1', parameter='dm_command_rate_hz',
              evaluation_s=.32, closing_guard_ticks=2,
              classes=[dict(id='slow', value=100, warmup_s=1.4),
                       dict(id='middle', value=250, warmup_s=.6),
                       dict(id='fast', value=500, warmup_s=.8)])


class ExecutionTimingTest(unittest.TestCase):
    def test_missing_invalid_and_off_clock_classes_fail(self):
        for rate in (True, float('nan'), 300):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                scoring_window(POLICY, dict(dm_command_rate_hz=rate), optical_rate_hz=500,
                               system_start_s=0, maximum_stop_s=2.042)
        for change in ('duplicate', 'off-clock', 'negative', 'no-guard'):
            policy = deepcopy(POLICY)
            if change == 'duplicate':policy['classes'].append(policy['classes'][0])
            if change == 'off-clock':policy['classes'][1]['warmup_s'] = .6001
            if change == 'negative':policy['classes'][0]['warmup_s'] = -1
            if change == 'no-guard':policy['closing_guard_ticks'] = 0
            with self.subTest(change=change), self.assertRaises(ValueError):
                scoring_window(policy, dict(dm_command_rate_hz=100), optical_rate_hz=500,
                               system_start_s=0, maximum_stop_s=2.042)

    def test_template_horizon_cannot_silently_truncate_the_scoring_window(self):
        with self.assertRaisesRegex(ValueError, 'horizon'):
            scoring_window(POLICY, dict(dm_command_rate_hz=100), optical_rate_hz=500,
                           system_start_s=0, maximum_stop_s=1)


class TimingMaterializationTest(unittest.TestCase):
    def setUp(self):
        fixture.CadencePreparationTest.setUp(self)
        self.point['wind_speed_m_s'] = 0
        definition = read_json(self.study)
        next(p for p in definition['parameters'] if p['id'] == 'wind_speed_m_s')['values'] = [0]
        for case, path in self.layout_paths.items():
            layout = read_json(path)
            template = package_file(path.parent, layout['template']['path'])
            root, nodes = cadence.profile._native(template.read_bytes())
            system = nodes[self.configs[case]['base']['system']]
            system.find('inputs/tstop').text = '2.042'
            template.write_bytes(glue_xml_bytes(root))
            layout['template']['sha256'] = sha(template)
            config = deepcopy(self.configs[case])
            config['base']['template_sha256'] = sha(template)
            config['timing'] = dict(policy=deepcopy(POLICY), system_start_s=0,
                maximum_stop_s=2.042, stop_target=config['base']['system']+'.tstop')
            self.configs[case] = config
            config_path = path.parent/'cadence-map.json'
            atomic_json(config_path, config)
            layout['parameter_preparation'] = cadence.declaration(config,
                configuration_path=config_path.name, configuration_sha256=sha(config_path))
            atomic_json(path, layout)
        definition['layouts'] = [dict(path=str(path.relative_to(self.study.parent)), sha256=sha(path))
                                 for path in self.layout_paths.values()]
        atomic_json(self.study, definition)
        self.registry[0]['dependencies'].append(dict(path=str(legacy.SOURCE/'execution_timing.py'),
                                                    sha256=sha(legacy.SOURCE/'execution_timing.py')))

    def plan(self, **changes):
        return fixture.CadencePreparationTest.plan(self, **changes)

    def test_all_three_layouts_share_realized_stop_and_reported_scoring_interval(self):
        for rate, warmup, stop in ((100, 1.4, 1.724), (250, .6, .924), (500, .8, 1.124)):
            with self.subTest(rate=rate):
                plan = self.plan(dm_command_rate_hz=rate)
                windows = []
                for row in plan['rows']:
                    actual, _ = materialize(self.layout_paths[row['layout_id']], row)
                    system = next(n for n in actual.iter('simobj') if n.attrib['type'] == 'glue::System')
                    self.assertAlmostEqual(float(system.findtext('inputs/tstop')), stop)
                    window = row['parameter_preparation']['diagnostics']['scoring_window']
                    self.assertAlmostEqual(window['start_s'], warmup)
                    self.assertAlmostEqual(window['end_s'], stop-.004)
                    self.assertEqual(window['expected_primary_samples'], 161)
                    self.assertEqual(window['system_stop_s'], float(system.findtext('inputs/tstop')))
                    windows.append(window)
                    if row['layout_id'] == 'uncorrected':
                        self.assertEqual(row['parameter_preparation']['diagnostics']['execution_only_parameters'],
                                         ['dm_command_rate_hz'])
                self.assertTrue(all(w == windows[0] for w in windows))

    def test_public_configuration_factory_requires_complete_delayed_readout(self):
        from optics_experiments.approved_study import build_parameter_point
        path = self.layout_paths['mcao']
        _, provenance = build_parameter_point('mcao', self.base, partitions=(2, 2),
            calibrations=self.calibrations['mcao'], mechanics_only=True, duration=.00175)
        metadata = dict(self.fixed, timing_policy=deepcopy(POLICY))
        configured = cadence.configuration_from_layout(path, provenance, study_parameters=metadata)
        self.assertEqual(configured['timing']['stop_target'], configured['base']['system']+'.tstop')
        self.assertEqual(configured['timing']['minimum_closing_guard_ticks'], 2)
        metadata['timing_policy']['closing_guard_ticks'] = 1
        with self.assertRaisesRegex(ValueError, 'reconstruction latency'):
            cadence.configuration_from_layout(path, provenance, study_parameters=metadata)

    def test_changed_template_horizon_is_rejected(self):
        case = 'mcao'
        layout = read_json(self.layout_paths[case])
        template = package_file(self.layout_paths[case].parent, layout['template']['path'])
        root, nodes = cadence.profile._native(template.read_bytes())
        system = nodes[self.configs[case]['base']['system']]
        system.find('inputs/tstop').text = '.1'
        # Re-pin the base alone to exercise the explicit timing consistency guard.
        wire = glue_xml_bytes(root)
        config = deepcopy(self.configs[case])
        import hashlib
        config['base']['template_sha256'] = hashlib.sha256(wire).hexdigest()
        with self.assertRaisesRegex(ValueError, 'template timing'):
            cadence.prepare_parameters(layout=layout, configuration=config,
                row=dict(parameters=self.point, overrides={}),
                parameters=read_json(self.study)['parameters'], template_xml=wire)


if __name__ == '__main__':
    unittest.main()
