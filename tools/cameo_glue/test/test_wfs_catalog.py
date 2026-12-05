"""WFS catalog completeness and native inheritance; not a live Cameo import."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = ROOT.parents[1]
sys.path.insert(0, str(ROOT/'python'))
from glue_cameo.audit import validate_manifest
from glue_cameo.structure import check_structure


EXPECTED = {
    'CalibratedImageReconstructor': ('Optics::PhaseReconstructor',
        {'calibrationFile', 'referencePlane', 'calibration', 'nominalIdentity',
         'contentIdentity', 'processingLatency_s', 'maxPending'}, {'sensor', 'basis'}),
    'CoherentImageReconstructor': ('Optics::PhaseReconstructor',
        {'calibrationFile', 'referencePlane', 'calibration', 'nominalIdentity',
         'contentIdentity', 'processingLatency_s', 'maxPending'}, {'sensor', 'basis', 'fftSolver'}),
    'ProjectedPhaseReconstructor': ('Optics::PhaseReconstructor',
        {'sourceBasisIdentity', 'projection', 'projectionIdentity'}, {'inputReconstructor', 'basis'}),
    'CalibrationResponseWriter': ('glue::OrderObject',
        {'filename', 'maximumAllowedMeanBiasAdu'}, {'detectorCore', 'exposure'}),
    'PhaseScreenWriter': ('glue::OrderObject',
        {'filename', 'firstColumn', 'firstRow', 'outputColumns', 'outputRows'}, {'realization'}),
    'RecordedFieldSequence': ('Optics::FieldSource', {'filenames', 'times_s'}, {'fftSolver'}),
}


class WfsCatalogTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT/'bindings/glue-optics.json').read_text())
        self.core = json.loads((ROOT/'bindings/glue-core.json').read_text())
        self.definitions = {entry['native_type']: entry for entry in
                            [*self.core['definitions'], *self.manifest['definitions']]}
        self.source = (ROOT/'library/GlueOptics.sysml').read_text()

    def test_all_registered_reconstruction_and_recording_types_have_real_bases_and_members(self):
        validate_manifest(self.manifest)
        for name, (base, inputs, references) in EXPECTED.items():
            with self.subTest(name=name):
                entry = self.definitions['Optics::'+name]
                self.assertTrue(entry['constructible'])
                self.assertEqual(entry['execution_role'], 'object')
                self.assertEqual(entry['source_contract']['public_bases'], [base])
                self.assertEqual(entry['semantic_bases'], [self.definitions[base]['sysml_type']])
                self.assertEqual(set(entry['inputs']), inputs)
                self.assertEqual(set(entry['references']), references)
                self.assertIn('part def '+name+' :> '+entry['semantic_bases'][0], self.source)
                header = REPOSITORY/entry['source_contract']['header']
                self.assertEqual(hashlib.sha256(header.read_bytes()).hexdigest(),
                                 entry['source_contract']['sha256'])

    def test_actual_camera_measurements_are_references_and_truth_is_not_a_feedback_input(self):
        for name in ('CalibratedImageReconstructor', 'CoherentImageReconstructor'):
            entry = self.definitions['Optics::'+name]
            self.assertEqual(entry['references']['sensor']['contract']['target_type'],
                             'Api::Optics::WavefrontSensor')
            self.assertEqual(entry['inputs']['calibrationFile']['resource_role'], 'calibration')
            self.assertNotIn('truth', entry['references'])
        recording = self.definitions['Optics::RecordedFieldSequence']
        self.assertEqual(recording['inputs']['filenames']['resource_role'], 'input-file')
        self.assertEqual(recording['inputs']['filenames']['contract']['container_kind'], 'sequence')

    def test_processing_controls_are_optional_and_have_native_types(self):
        for name in ('centroidWindowFractionX', 'centroidWindowFractionY',
                     'centroidWeightSigmaFractionX', 'centroidWeightSigmaFractionY'):
            control = self.definitions['Optics::ShackHartmannWfs']['inputs'][name]
            self.assertFalse(control['contract']['required'])
            self.assertEqual(control['contract']['value_kind'], 'number')
            self.assertIn('attribute '+name+' : Real [0..1]', self.source)
        self.assertEqual(self.definitions['Optics::WeightedLeastSquaresReconstructor']
                         ['inputs']['weightingPolicy']['contract']['value_kind'], 'string')
        self.assertEqual(self.definitions['Optics::WavefrontFrameWriter']
                         ['inputs']['recordSlopes']['contract']['value_kind'], 'boolean')

    @unittest.skipUnless(os.environ.get('GLUE_CAMEO_WFS_NATIVE_CATALOG'),
                         'Explicit current native WFS catalog not configured')
    def test_new_public_contracts_match_actual_native_constructor_metadata(self):
        catalog = json.loads(Path(os.environ['GLUE_CAMEO_WFS_NATIVE_CATALOG']).read_text())
        self.assertTrue(catalog['valid'])
        native = {entry['type_name']: entry for entry in catalog['models']}
        for name in EXPECTED:
            with self.subTest(name=name):
                entry = self.definitions['Optics::'+name]
                model = native['Optics::'+name]
                inputs = {item['path']: item for item in model['inputs']}
                references = {item['name']: item for item in model['references']}
                self.assertEqual(set(model['bases']), set(entry['source_contract']['public_bases']))
                for feature, binding in entry['inputs'].items():
                    for key, expected in binding['contract'].items():
                        self.assertEqual(inputs[binding['path']][key], expected, feature+'.'+key)
                for feature, binding in entry['references'].items():
                    for key, expected in binding['contract'].items():
                        self.assertEqual(references[binding['name']][key], expected, feature+'.'+key)

    @unittest.skipUnless(os.environ.get('GLUE_CAMEO_WFS_NATIVE_CATALOG'),
                         'Explicit current native WFS catalog not configured')
    def test_native_constructor_inventory_detects_omitted_component_definitions(self):
        catalog = json.loads(Path(os.environ['GLUE_CAMEO_WFS_NATIVE_CATALOG']).read_text())
        manifests = [json.loads((ROOT/'bindings'/(name+'.json')).read_text())
                     for name in ('glue-core', 'glue-optics', 'glue-models-api')]
        required = [row['type_name'] for row in catalog['models'] if row.get('is_constructible')]
        report = check_structure(manifests, catalog=catalog, required_native_types=required)
        self.assertTrue(report['valid'], report['issues'])
        incomplete = json.loads(json.dumps(manifests))
        omitted = 'Optics::CoherentImageReconstructor'
        incomplete[1]['definitions'] = [row for row in incomplete[1]['definitions']
                                        if row['native_type'] != omitted]
        report = check_structure(incomplete, catalog=catalog, required_native_types=required)
        self.assertFalse(report['valid'])
        self.assertTrue(any(row['code'] == 'required_native_type_unmapped'
                            and row['required_native_type'] == omitted for row in report['issues']))


if __name__ == '__main__':
    unittest.main()
