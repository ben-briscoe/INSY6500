"""Admit the scheduler-visible CUDA device without NVML or physical indexing.

The process must inherit its final CUDA_VISIBLE_DEVICES before CUDA initializes.
NVIDIA documents visibility/order in the CUDA environment-variable reference:
https://docs.nvidia.com/cuda/archive/11.4.4/cuda-c-programming-guide/index.html#env-vars
Driver calls follow https://docs.nvidia.com/cuda/cuda-driver-api/group__CUDA__DEVICE.html
"""
import ctypes
import os
import re
import uuid


def _mask(visibility):
    if not isinstance(visibility, str) or not re.fullmatch(r'(?:[0-9]+|GPU-[A-Fa-f0-9-]+)', visibility):
        raise ValueError('Scheduler must bind exactly one numeric GPU or full GPU UUID')
    if visibility.startswith('GPU-'):
        try:
            parsed = uuid.UUID(visibility[4:])
        except ValueError as error:
            raise ValueError('Scheduler GPU UUID must be complete') from error
        if str(parsed).lower() != visibility[4:].lower():
            raise ValueError('Scheduler GPU UUID must use its complete canonical form')
    if os.environ.get('CUDA_VISIBLE_DEVICES') != visibility:
        raise ValueError('CUDA_VISIBLE_DEVICES differs from the scheduler allocation')
    return visibility


def query_visible_device(visibility=None):
    """Query exactly one visible device; never select a physical GPU ordinal."""
    visibility = _mask(os.environ.get('CUDA_VISIBLE_DEVICES') if visibility is None else visibility)
    try:
        driver = ctypes.CDLL('libcuda.so.1')
    except OSError as error:
        raise RuntimeError('CUDA driver library could not be loaded') from error

    def call(name, types, *arguments):
        try:
            function = getattr(driver, name)
        except AttributeError as error:
            raise RuntimeError('CUDA driver API is missing '+name) from error
        function.argtypes, function.restype = types, ctypes.c_int
        result = function(*arguments)
        if result != 0:
            raise RuntimeError(name+' returned CUDA error '+str(result))

    call('cuInit', [ctypes.c_uint], 0)
    version, count, device = ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
    call('cuDriverGetVersion', [ctypes.POINTER(ctypes.c_int)], ctypes.byref(version))
    call('cuDeviceGetCount', [ctypes.POINTER(ctypes.c_int)], ctypes.byref(count))
    if count.value != 1:
        raise ValueError('Expected exactly one CUDA-visible GPU, found '+str(count.value))
    call('cuDeviceGet', [ctypes.POINTER(ctypes.c_int), ctypes.c_int], ctypes.byref(device), 0)
    name = ctypes.create_string_buffer(256)
    call('cuDeviceGetName', [ctypes.c_void_p, ctypes.c_int, ctypes.c_int], name, len(name), device)
    memory = ctypes.c_size_t()
    call('cuDeviceTotalMem_v2', [ctypes.POINTER(ctypes.c_size_t), ctypes.c_int], ctypes.byref(memory), device)
    raw_uuid = (ctypes.c_ubyte*16)()
    uuid_api = 'cuDeviceGetUuid_v2' if hasattr(driver, 'cuDeviceGetUuid_v2') else 'cuDeviceGetUuid'
    call(uuid_api, [ctypes.c_void_p, ctypes.c_int], ctypes.byref(raw_uuid), device)
    capability = []
    for attribute in (75, 76):  # CU_DEVICE_ATTRIBUTE_COMPUTE_CAPABILITY_MAJOR/MINOR
        value = ctypes.c_int()
        call('cuDeviceGetAttribute', [ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int],
             ctypes.byref(value), attribute, device)
        capability.append(value.value)
    actual_uuid = 'GPU-'+str(uuid.UUID(bytes=bytes(raw_uuid)))
    actual_name = name.value.decode('utf-8', errors='strict').strip()
    if not actual_name or memory.value <= 0 or not any(raw_uuid) or capability[0] <= 0 or capability[1] < 0:
        raise ValueError('CUDA driver returned incomplete device identity/capacity')
    if visibility.startswith('GPU-') and visibility.lower() != actual_uuid.lower():
        raise ValueError('CUDA-visible UUID differs from the scheduler GPU UUID')
    # Detect mutation during the query as well; never rewrite the supplied mask.
    _mask(visibility)
    return dict(index='0', uuid=actual_uuid, name=actual_name,
                memory_mb=memory.value//(1024**2), memory_bytes=memory.value,
                compute_capability=capability, cuda_driver_version=version.value,
                cuda_visible_devices=visibility, cuda_device_count=count.value)


def admit_visible_gpu(visibility, allowed_names, minimum_mb):
    """Return execution evidence only after device identity and capacity pass."""
    if (not isinstance(allowed_names, (list, tuple, set)) or not allowed_names or
            any(not isinstance(name, str) or not name.strip() for name in allowed_names)):
        raise ValueError('Explicit compatible GPU names are required')
    if type(minimum_mb) is not int or minimum_mb < 1:
        raise ValueError('Minimum GPU memory must be a positive integer MiB count')
    device = query_visible_device(visibility)
    if device['name'] not in allowed_names or device['memory_mb'] < minimum_mb:
        raise ValueError('Allocated CUDA device does not meet the approved name/memory requirements')
    return dict(scope='CUDA driver API visible device', requirements_met=True,
                minimum_reported_memory_mb=device['memory_mb'], matched_uuid=device['uuid'],
                reported_gpus=[device], cuda_driver_version=device['cuda_driver_version'],
                cuda_visible_devices=visibility, cuda_device_count=1,
                evidence='libcuda driver API; ordinal zero within the unchanged scheduler visibility mask')
