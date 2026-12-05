"""Inspector metadata refers to verified package files without exposing payloads."""
from pathlib import Path
import tempfile
import unittest

from cameo_glue_bridge.console import Console
from cameo_glue_bridge.contracts import atomic_json,read_json,sha
from test_layout_pipeline import fixture


class CatalogInspectorTest(unittest.TestCase):
    def test_verified_template_resources_targets_and_units_are_structured_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);study,definition,profile=fixture(root)
            layout_path=study.parent/definition['layouts'][0]['path'];layout=read_json(layout_path)
            asset_path=layout_path.parent/layout['assets'][0]['path'];asset=read_json(asset_path)
            asset.update(schema='unit-calibration-v1',unit_id='instrument-A',qualification='mechanics-only',
                private_calibration_values=[1,2,3])
            atomic_json(asset_path,asset);layout['assets'][0]['sha256']=sha(asset_path)
            atomic_json(layout_path,layout);definition['layouts'][0]['sha256']=sha(layout_path);atomic_json(study,definition)
            console=Console(profile,root/'console');console.operation('generic-load',dict(path=str(study)))
            entry=console.operation('catalog',{})['layouts'][0]
            self.assertTrue(entry['verified'])
            self.assertEqual(entry['template']['package_path'],'three-station-bench/template.xml')
            self.assertEqual(entry['template']['sha256'],layout['template']['sha256'])
            resource=entry['resources'][0]
            self.assertEqual(resource['package_path'],'three-station-bench/unit.json')
            self.assertEqual(resource['unit_id'],'instrument-A')
            self.assertEqual(resource['bindings'],[dict(target='bias',pointer='/bias')])
            self.assertEqual(resource['qualification'],'mechanics-only')
            self.assertNotIn('bias',resource);self.assertNotIn('private_calibration_values',resource)
            targets={v['id']:v for v in entry['targets']}
            self.assertEqual(targets['strength']['value_type'],'real')
            self.assertEqual(targets['strength']['unit'],'m')
            self.assertEqual(targets['strength']['selector'],layout['targets']['strength']['selector'])
            self.assertNotIn('unit',targets['bias'])


if __name__=='__main__':unittest.main()
