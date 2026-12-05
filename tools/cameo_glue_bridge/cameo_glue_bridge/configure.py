"""Create a reviewable user/deployment profile from exact existing inputs."""
from pathlib import Path

from .contracts import atomic_json,read_json,sealed,sha,verify_seal,validate_policy


def layout_profile(base_profile, runtime, *, remote_module_root, remote_policy,
                   campaign_root, request_root, output):
    """Create a separate generic deployment/profile; never replace the legacy one."""
    from copy import deepcopy
    from .transport import validate_client
    base = validate_client(read_json(base_profile) if isinstance(base_profile, (str, Path)) else base_profile)
    runtime = read_json(runtime) if isinstance(runtime, (str, Path)) else deepcopy(runtime)
    profile = {k: deepcopy(v) for k,v in base.items() if k not in ('compiler', 'source_preparation', 'capabilities', 'layout_runtime')}
    policy = deepcopy(base['deployment']); policy.pop('identity')
    sources = Path(__file__).parent
    releases = [deepcopy(runtime['release'])]
    for pool in runtime.get('pools', []):
        if 'release' in pool and pool['release'] not in releases:
            releases.append(deepcopy(pool['release']))
    policy.update(campaign_root=campaign_root, request_root=request_root,
        worker_path=remote_module_root+'/cameo_glue_bridge/layout_worker.py',
        worker_sha256=sha(sources/'layout_worker.py'),
        bridge_sources={p.name:sha(p) for p in sorted(sources.glob('*.py'))},
        allowed_backends=['cpu','cuda'], approved_releases=releases, approved_python=[runtime['python']])
    policy = sealed(policy); validate_policy(policy)
    profile.update(remote_module_root=remote_module_root, remote_policy=remote_policy,
        deployment=policy, layout_runtime=runtime,
        capabilities=dict(generic_layouts=True, sampling_methods=['lhs','random','grid','explicit'],
            model_access='Explicit portable study/layout artifacts associated with the Cameo model',
            execution='Ordinary native Glue configurations, generated per allocated row'))
    validate_client(profile); atomic_json(output, profile, immutable=True)
    return profile


def profile_from_pilot(*,model,preparation,transport_template,host,user,control_path,
                       remote_module_root,remote_policy,campaign_root,request_root,
                       worker_path,output,remote_python='/usr/bin/python3',gpu_type='a30'):
    from .model_export import CANONICALIZATION_VERSION,architecture_identity,export
    model=Path(model).resolve();preparation=Path(preparation).resolve();base=preparation.parent
    prep=verify_seal(read_json(preparation));transport=read_json(transport_template)
    if transport['schema']!='mcao-native-worker-request-v1':raise ValueError('Expected an original native transport template')
    baseline=base/'candidate-study.json';calibration=base/'source-calibration.json'
    if sha(baseline)!=prep['manifests']['candidate']['sha256']or sha(calibration)!=prep['source_bundle']['sha256']:
        raise ValueError('Original pilot inputs changed')
    if transport['release']['closure_identity']!=prep['native_execution_prescription']['native_closure_identity']:
        raise ValueError('Native transport release differs from the admitted pilot')
    definition=export(model)
    policy=sealed(dict(schema='cameo-glue-deployment-v1',campaign_root=campaign_root,request_root=request_root,
        scratch_root=transport['scratch_root'],archive_root=transport['archive_root'],
        worker_path=worker_path,worker_sha256=transport['worker_sha256'],python_executable=remote_python,
        max_jobs=20000,max_array_tasks=1000,max_concurrent_jobs=2,max_cpus_per_task=4,
        max_memory_mb=96000,max_time_s=7200,max_output_bytes=500000000,
        max_input_bundle_bytes=2*1024**3,partitions=['all'],approved_nodes=['hel-node1'],
        approved_releases=[transport['release']],approved_python=[transport['python']],
        allowed_gpu_names=['A30'],gpu_scheduler_verified=False,
        bridge_sources={p.name:sha(p)for p in sorted(Path(__file__).parent.glob('*.py'))},
        readiness_note='GPU scheduling must be verified after administrator configuration; this flag does not claim it is configured.'))
    validate_policy(policy)
    resources=dict(partition='all',max_concurrent_jobs=2,cpus_per_task=1,memory_mb=48000,
        time_limit_s=2100,minimum_gpu_memory_mb=22000,gpu_type=gpu_type,nodes=['hel-node1'])
    mapping=sealed(dict(schema='cameo-glue-native-mapping-v1',architecture_identity=architecture_identity(model),
        architecture_identity_version=CANONICALIZATION_VERSION,
        baseline_study=dict(path=str(baseline),sha256=sha(baseline)),
        calibration_bundle=dict(path=str(calibration),sha256=sha(calibration),identity=prep['source_bundle']['identity']),
        execution_software_identity=prep['execution_software_identity'],supported_modes={'none':'none','mcao':'two'},
        maximum_cases=policy['max_jobs'],parameter_bounds={x['parameterName']:[x['minimum'],x['maximum']]
            for x in definition['study']['parameterRanges']},release=transport['release'],python=transport['python'],
        native_timeout_s=1800,native_output_cap_bytes=250000000,resources=resources,
        qualification_scope='Fixed calibrated candidate hardware; new sampled optical results require separate numerical/scientific review. Proper single-beacon SCAO is unsupported.'))
    profile=dict(schema='cameo-glue-client-v1',host=host,user=user,port=22,
        remote_python=remote_python,remote_module_root=remote_module_root,remote_policy=remote_policy,
        control_path=control_path,deployment=policy,compiler=mapping,
        ssh_algorithms=dict(KexAlgorithms='ecdh-sha2-nistp256',HostKeyAlgorithms='ecdsa-sha2-nistp256',Ciphers='aes256-gcm@openssh.com'),
        source_preparation=dict(identity=prep['identity'],sha256=sha(preparation)),
        capabilities=dict(model_extraction='Selected exported SysML text; literal study properties only',
            supported_modes=['none','mcao'],unsupported_modes={'scao':'Independent single-beacon/sensor/mirror baseline needs its own native adapter and evidence'}))
    from .transport import validate_client
    validate_client(profile);atomic_json(output,profile,immutable=True)
    return profile
