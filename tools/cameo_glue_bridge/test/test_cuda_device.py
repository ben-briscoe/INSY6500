"""Driver-API admission without hardware, NVML, or physical ordinal guesses."""
import ctypes
import os
import unittest
from unittest.mock import patch
import uuid

from cameo_glue_bridge.cuda_device import admit_visible_gpu, query_visible_device


class Function:
    def __init__(self, action): self.action = action
    def __call__(self, *arguments): return self.action(*arguments)


class Driver:
    def __init__(self, *, count=1, name='NVIDIA A30', memory=24*1024**3, uuid_v2=True):
        self.uuid = uuid.UUID('de60e523-0165-171b-a5a0-ba9efc51a7ab')
        self.ordinals = []
        def integer(pointer, value):
            ctypes.cast(pointer, ctypes.POINTER(ctypes.c_int))[0] = value
            return 0
        def get_device(pointer, ordinal):
            self.ordinals.append(ordinal)
            return integer(pointer, 42)  # A handle, deliberately not physical index 0/1.
        def total(pointer, device):
            assert device.value == 42
            ctypes.cast(pointer, ctypes.POINTER(ctypes.c_size_t))[0] = memory
            return 0
        def device_name(buffer, maximum, device):
            assert device.value == 42
            buffer.value = name.encode()
            return 0
        def device_uuid(pointer, device):
            assert device.value == 42
            ctypes.memmove(pointer, self.uuid.bytes, 16)
            return 0
        self.cuInit = Function(lambda flags: 0)
        self.cuDriverGetVersion = Function(lambda pointer: integer(pointer, 12040))
        self.cuDeviceGetCount = Function(lambda pointer: integer(pointer, count))
        self.cuDeviceGet = Function(get_device)
        self.cuDeviceGetName = Function(device_name)
        self.cuDeviceTotalMem_v2 = Function(total)
        self.cuDeviceGetAttribute = Function(lambda pointer, attribute, device: integer(pointer, 8 if attribute==75 else 0))
        self.cuDeviceGetUuid = Function(device_uuid)
        if uuid_v2: self.cuDeviceGetUuid_v2 = Function(device_uuid)


class CudaDeviceTest(unittest.TestCase):
    def call(self, driver, visibility='1', names=None, minimum=22000):
        with patch.dict(os.environ, CUDA_VISIBLE_DEVICES=visibility), \
                patch('cameo_glue_bridge.cuda_device.ctypes.CDLL', return_value=driver) as loader:
            result = admit_visible_gpu(visibility, names or ['NVIDIA A30'], minimum)
            loader.assert_called_once_with('libcuda.so.1')
            return result

    def test_numeric_mask_reports_actual_visible_uuid_and_never_selects_physical_index(self):
        driver = Driver()
        result = self.call(driver)
        self.assertEqual(driver.ordinals, [0])
        self.assertEqual(result['matched_uuid'], 'GPU-'+str(driver.uuid))
        self.assertEqual(result['reported_gpus'][0]['memory_mb'], 24576)
        self.assertEqual(result['reported_gpus'][0]['compute_capability'], [8, 0])
        self.assertEqual(result['cuda_driver_version'], 12040)
        self.assertTrue(result['requirements_met'])

    def test_complete_uuid_mask_must_match_actual_visible_uuid(self):
        driver = Driver()
        self.call(driver, 'GPU-'+str(driver.uuid))
        with self.assertRaisesRegex(ValueError, 'UUID differs'):
            self.call(driver, 'GPU-29c1636f-5c69-d688-95fe-19ce43f13eb0')

    def test_old_driver_uuid_entrypoint_and_small_gpu_capacity(self):
        driver = Driver(name='Quadro M6000', memory=12791382016, uuid_v2=False)
        result = self.call(driver, names=['Quadro M6000'], minimum=4000)
        self.assertEqual(result['reported_gpus'][0]['name'], 'Quadro M6000')
        with self.assertRaisesRegex(ValueError, 'name/memory'):
            self.call(driver, names=['Quadro M6000'], minimum=22000)

    def test_visibility_requires_one_device_and_unchanged_environment(self):
        for mask in ('', '0,1', '-1', 'MIG-GPU-a/b', 'GPU-de60', ' 0'):
            with self.subTest(mask=mask), self.assertRaises(ValueError):
                self.call(Driver(), mask)
        with patch.dict(os.environ, CUDA_VISIBLE_DEVICES='0'), self.assertRaisesRegex(ValueError, 'differs'):
            admit_visible_gpu('1', ['NVIDIA A30'], 1)
        for count in (0, 2):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, 'exactly one'):
                self.call(Driver(count=count))

    def test_driver_errors_never_fall_back_to_nvml_or_success(self):
        driver = Driver(); driver.cuInit = Function(lambda flags: 35)
        with self.assertRaisesRegex(RuntimeError, 'cuInit returned CUDA error 35'):
            self.call(driver)
        with patch.dict(os.environ, CUDA_VISIBLE_DEVICES='0'), \
                patch('cameo_glue_bridge.cuda_device.ctypes.CDLL', side_effect=OSError('missing driver')), \
                self.assertRaisesRegex(RuntimeError, 'driver library'):
            query_visible_device('0')

    def test_environment_mutation_during_query_is_rejected(self):
        driver = Driver()
        def mutated(pointer, attribute, device):
            ctypes.cast(pointer, ctypes.POINTER(ctypes.c_int))[0] = 8 if attribute==75 else 0
            os.environ['CUDA_VISIBLE_DEVICES'] = '0'
            return 0
        driver.cuDeviceGetAttribute = Function(mutated)
        with self.assertRaisesRegex(ValueError, 'differs'):
            self.call(driver, '1')

    def test_name_and_minimum_memory_requirements_are_strict(self):
        with self.assertRaisesRegex(ValueError, 'name/memory'):
            self.call(Driver(name='Unapproved GPU'))
        for minimum in (0, -1, True, 1.5):
            with self.subTest(minimum=minimum), self.assertRaises(ValueError):
                self.call(Driver(), minimum=minimum)


if __name__ == '__main__':
    unittest.main()
