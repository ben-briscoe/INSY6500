"""Compile model-selected experiments through the public native Glue builder.

No optical field is evolved here. An explicit mapping binds fixed bench
hardware, operator calibration and software; unsupported hardware/modes fail
before files are staged or any job is submitted.
"""
from dataclasses import asdict, replace
from pathlib import Path
import hashlib
import json
import os

from .contracts import (atomic_json, canonical, identity, read_json, sealed, sha,
                        under_root, validate_campaign, validate_policy, verify_seal)
from .model_export import architecture_identity, export
from .sampling import mapping_identity_version,sample,study_design


PARAMETERS={'r0_m':'r0_path_m','profile_center':'profile_center_fraction',
            'profile_width':'profile_spread_fraction','wind_speed_m_s':'wind_speed_m_s',
            'controller_gain':'control_gain','command_delay_s':'command_delay_s'}


def verified_input(record):
    path=Path(record['path'])
    if path.is_symlink() or not path.is_file() or sha(path)!=record['sha256']:
        raise ValueError('A configured native mapping input is missing or changed: '+str(path))
    return path


def write_bytes_once(path,wire):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    if path.exists():
        if path.is_symlink() or path.read_bytes()!=wire:
            raise ValueError('Refusing changed prepared input: '+str(path))
        return
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb')as stream:stream.write(wire)


def compile_campaign(definition,model_path,mapping,policy,output):
    """Produce complete XML, scientific metadata and transport requests.

    The mapping itself is trusted deployment configuration, never executable
    code supplied by a model. It currently supports the calibrated two-station
    bench and its no-correction/two-mirror modes. Proper single-beacon SCAO needs
    an explicitly validated physical adapter; it is not the old single mode.
    """
    validate_policy(policy);verify_seal(mapping)
    if mapping.get('schema')!='cameo-glue-native-mapping-v1':
        raise ValueError('Unsupported native model mapping')
    if export(model_path,definition['model']['element'])!=definition:
        raise ValueError('Study export does not equal the selected model literals')
    if architecture_identity(model_path,mapping.get('architecture_identity_version','sysml-ao-tokens-v1'))!=mapping['architecture_identity']:
        raise ValueError('Physical architecture changed outside this native adapter; update and validate the hardware mapping first')
    modes=definition['study']['correctionModes']
    supported=mapping.get('supported_modes',{})
    if any(mode not in supported for mode in modes):
        raise ValueError('Unsupported physical correction mode. Proper SCAO is not the legacy two-WFS single mode; no mode will be silently dropped')
    if any(supported[mode] not in ('none','two') for mode in modes):
        raise ValueError('This mapping supports only explicit none/two native configurations')
    maximum_trials=min(policy['max_jobs'],mapping['maximum_cases'])//len(modes)
    sampling_identity_version=mapping_identity_version(mapping)
    plan=sample(definition,model_path,maximum_trials=maximum_trials,identity_version=sampling_identity_version)
    for feature in definition['study']['parameterRanges']:
        bounds=mapping['parameter_bounds'].get(feature['parameterName'])
        if not bounds or not bounds[0]<=feature['minimum']<feature['maximum']<=bounds[1]:
            raise ValueError('Selected parameter bounds exceed this mapping: '+feature['parameterName'])
    baseline=verified_input(mapping['baseline_study']);source=verified_input(mapping['calibration_bundle'])
    from optics_experiments.study import Study
    from optics_experiments.calibration import load_bundle,calibration_request
    from optics_experiments.runner import glue_xml_bytes
    study=Study(read_json(baseline),base_directory=baseline.parent)
    from optics_experiments.campaign import implementation_hashes
    builder_implementation=dict(compiler_sha256=sha(__file__),public_sources=implementation_hashes(study.configuration))
    compiler_id=identity(builder_implementation)
    if study.backend!='cuda' or study.layout!='return-beacon':
        raise ValueError('The admitted adapter requires the CUDA return-beacon physical bench')
    study.software_identity=mapping['execution_software_identity']
    bundle=load_bundle(source)
    if not bundle.qualified or bundle.identity!=mapping['calibration_bundle']['identity']:
        raise ValueError('Native mapping calibration is not operational')
    request_key=bundle.data['request']
    design=study_design(definition,model_path,identity_version=sampling_identity_version)
    root=Path(output);root.mkdir(parents=True,exist_ok=True,mode=0o700)
    inputs=root/'inputs';inputs.mkdir(exist_ok=True,mode=0o700)
    write_bytes_once(inputs/'model.sysml',Path(model_path).read_bytes())
    write_bytes_once(inputs/'source-calibration.json',source.read_bytes())
    write_bytes_once(inputs/'baseline-study.json',baseline.read_bytes())
    atomic_json(inputs/'study-definition.json',definition,immutable=True)
    atomic_json(inputs/'sampled-design.json',plan,immutable=True)
    atomic_json(inputs/'mapping.json',mapping,immutable=True)
    atomic_json(inputs/'builder-implementation.json',builder_implementation,immutable=True)
    total_bytes=sum(p.stat().st_size for p in inputs.iterdir()if p.is_file()and p.name!='bundle-manifest.json')
    byte_cap=policy.get('max_input_bundle_bytes',2*1024**3)
    if total_bytes>byte_cap:raise ValueError('Common native inputs exceed the admitted staging byte cap')
    descriptors=[]
    for index,original in enumerate(design.trials()):
        trial=replace(original,geometry={'label':'Model-selected fixed optical bench'},
                      parameters={PARAMETERS[k]:v for k,v in original.parameters.items()})
        geometry,settings,*_=study.prescription(trial)
        expected=calibration_request(geometry=geometry,settings=settings,backend=study.backend,
            policy=study.policy,software_provenance=request_key['software_provenance'],
            validity_envelope=request_key['validity_envelope'],layout=study.layout)
        if expected['operator_identity']!=request_key['operator_identity']:
            raise ValueError('Requested optical/sensor hardware does not match the measured response calibration')
        conditions=study.conditions(trial)|asdict(study.window)
        calibration=bundle.as_bench_calibration(conditions=conditions)
        for mode in modes:
            logical=identity(dict(design=design.identity,trial=original.trial_id,mode=mode,
                                  mapping=mapping['identity'],compiler=compiler_id))
            stem=str(index).zfill(6)+'-'+mode
            xml_relative='configurations/'+stem+'.xml';job_relative='jobs/'+stem+'.json'
            wire=glue_xml_bytes(study.configuration(trial,supported[mode],calibration,study.window))
            job=sealed(dict(schema='cameo-glue-native-case-v1',logical_id=logical,mode=mode,native_mode=supported[mode],
                trial_index=index,model=definition['model'],source_trial=asdict(original),native_trial=asdict(trial),
                mapping_identity=mapping['identity'],source_bundle_identity=bundle.identity,
                compiler_identity=compiler_id,
                source_bundle_sha256=sha(source),execution_software_identity=study.software_identity,
                configuration=dict(relative_path=xml_relative,sha256=hashlib.sha256(wire).hexdigest()),
                conditions=conditions,scoring_window=asdict(study.window),
                qualification_status='New sampled case; native execution and archiving do not establish scientific qualification'))
            total_bytes+=len(wire)+len((canonical(job)+'\n').encode())
            if total_bytes>byte_cap:raise ValueError('Prepared native inputs would exceed the admitted staging byte cap')
            write_bytes_once(inputs/xml_relative,wire)
            atomic_json(inputs/job_relative,job,immutable=True)
            descriptors.append(dict(logical_id=logical,mode=mode,trial_index=index,
                xml_relative=xml_relative,job_relative=job_relative))
    files={p.relative_to(inputs).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p))
           for p in sorted(inputs.rglob('*'))if p.is_file()}
    manifest=sealed(dict(schema='cameo-glue-input-bundle-v1',model=definition['model'],
                         mapping_identity=mapping['identity'],files=files))
    atomic_json(inputs/'bundle-manifest.json',manifest,immutable=True)
    staged=under_root(Path(policy['request_root'])/manifest['identity'],policy['request_root'])
    jobs=[]
    for descriptor in descriptors:
        xml=descriptor['xml_relative'];metadata=descriptor['job_relative']
        request=dict(schema='mcao-native-worker-request-v1',run_id='cg-'+descriptor['logical_id'][:40],
            worker_sha256=policy['worker_sha256'],backend='cuda',cuda_visible_devices='slurm',
            xml=dict(path=str(staged/xml),sha256=files[xml]['sha256']),
            inputs=[dict(name='job.json',path=str(staged/metadata),sha256=files[metadata]['sha256']),
                    dict(name='source-calibration.json',path=str(staged/'source-calibration.json'),sha256=files['source-calibration.json']['sha256'])],
            release=mapping['release'],python=mapping['python'],
            caps=dict(timeout_s=mapping['native_timeout_s'],max_output_bytes=mapping['native_output_cap_bytes']),
            scratch_root=policy['scratch_root'],archive_root=policy['archive_root'],cleanup_verified_success=True)
        jobs.append(dict(logical_id=descriptor['logical_id'],mode=descriptor['mode'],trial_index=descriptor['trial_index'],
                         request=request,request_sha256=identity(request)))
    campaign=sealed(dict(schema='cameo-glue-campaign-v1',deployment_id=policy['identity'],model=definition['model'],
        input_bundle=dict(identity=manifest['identity'],manifest_sha256=sha(inputs/'bundle-manifest.json'),path=str(staged)),
        sampling_design_id=design.identity,mapping_identity=mapping['identity'],resources=mapping['resources'],jobs=jobs))
    validate_campaign(campaign,policy)
    atomic_json(root/'campaign.json',campaign,immutable=True)
    return dict(campaign=campaign,input_directory=str(inputs),bundle_manifest=manifest,
                physical_trials=plan['physical_trials'],native_mode_cases=plan['native_mode_cases'],
                native_invocations=0,submission_status='prepared-not-submitted')
