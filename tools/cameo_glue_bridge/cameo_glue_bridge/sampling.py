"""Map model-defined numeric ranges to the existing public Glue study sampler."""
import math
from pathlib import Path

from .contracts import budget_preview, identity, positive_int, sha


UNITS={'r0_m':'m','profile_center':'1','profile_width':'1','wind_speed_m_s':'m/s',
       'controller_gain':'1','command_delay_s':'s'}
TARGETS={'r0_m':'atmosphere.friedParameter','profile_center':'atmosphere.profileCenterFraction',
         'profile_width':'atmosphere.profileWidthFraction','wind_speed_m_s':'atmosphere.advectionSpeed',
         'controller_gain':'controller.gain','command_delay_s':'controller.commandDelay'}
LEGACY_IDENTITY_VERSION='model-source-v1'
SEMANTIC_IDENTITY_VERSION='ao-study-semantics-v1'


def mapping_identity_version(mapping):
    """A presentation-tolerant mapping must opt into stable physical seeding."""
    from .model_export import PRESENTATION_CANONICALIZATION_VERSION
    version=mapping.get('sampling_identity_version',LEGACY_IDENTITY_VERSION)
    presentation=mapping.get('architecture_identity_version')==PRESENTATION_CANONICALIZATION_VERSION
    if presentation!=(version==SEMANTIC_IDENTITY_VERSION):
        raise ValueError('Presentation architecture and semantic sampling must be enabled together')
    if version not in (LEGACY_IDENTITY_VERSION,SEMANTIC_IDENTITY_VERSION):
        raise ValueError('Unsupported sampling identity version')
    return version


def study_design(definition, model_path,*,identity_version=LEGACY_IDENTITY_VERSION):
    """No SysML regex evaluator: accepts an explicitly exported model record.

    Live Cameo extraction is a separate adapter. A JSON companion is never
    represented as proof that an installed Cameo model was queried.
    """
    from optics_experiments.design import BlockedDesign, Feature
    if definition.get('schema')!='cameo-ao-study-definition-v1': raise ValueError('Unsupported model study export')
    if sha(model_path)!=definition['model']['source_sha256']: raise ValueError('Model snapshot changed since study export')
    study=definition['study']
    if study['samplingMethod']!='scrambled_sobol': raise ValueError('Only the declared scrambled Sobol sampler is supported')
    count=positive_int(study['sampleCount'],'sampleCount',2**20)
    if count & (count-1): raise ValueError('Scrambled Sobol sampleCount must be a power of two')
    if type(study['samplingSeed']) is not int or study['samplingSeed']<0: raise ValueError('Nonnegative integer sampling seed required')
    replicates=positive_int(study['realizationsPerSample'],'realizationsPerSample',10000)
    modes=study['correctionModes']
    if not modes or len(set(modes))!=len(modes) or set(modes)-{'none','scao','mcao'}:
        raise ValueError('Distinct none/scao/mcao mode names are required')
    features=[]
    for item in study['parameterRanges']:
        name=item['parameterName']
        if name not in UNITS or item['unit']!=UNITS[name]: raise ValueError('Unknown physical parameter or incorrect SI unit: '+name)
        if item.get('targetPath')!=TARGETS[name]: raise ValueError('Unsupported physical target mapping: '+name)
        features.append(Feature(name,item['unit'],item['minimum'],item['maximum'],item['scale']))
    if len(features)!=len(UNITS) or {x.name for x in features}!=set(UNITS):
        raise ValueError('The current bench adapter requires all six declared physical parameters exactly once')
    # The sampler, seed derivation and pairing rules are existing public code;
    # Cameo chooses values, while native Glue still owns all optical evolution.
    geometry=dict(model_element=definition['model']['element'],model_source_sha256=definition['model']['source_sha256'])
    if identity_version==SEMANTIC_IDENTITY_VERSION:
        from .model_export import architecture_identity,PRESENTATION_CANONICALIZATION_VERSION
        # Source bytes remain independently verified above and recorded in the
        # exported definition. Their spelling must not reseed physical trials.
        # Mode selection and output metrics are deliberately not RNG labels.
        geometry=dict(model_element=definition['model']['element'],
            architecture_identity=architecture_identity(model_path,PRESENTATION_CANONICALIZATION_VERSION),
            architecture_identity_version=PRESENTATION_CANONICALIZATION_VERSION,
            sampling_identity_version=identity_version,
            study_identity=identity({key:study[key]for key in ('samplingMethod','samplingSeed','sampleCount',
                'realizationsPerSample','modelSchemaVersion','parameterRanges')}))
    elif identity_version!=LEGACY_IDENTITY_VERSION:
        raise ValueError('Unsupported sampling identity version')
    design=BlockedDesign(features,{'model-bench':geometry},master_seed=study['samplingSeed'],
        power=count.bit_length()-1,replicates=replicates,purpose='pilot')
    return design


def sample(definition, model_path,*,maximum_trials=100000,identity_version=LEGACY_IDENTITY_VERSION):
    design=study_design(definition,model_path,identity_version=identity_version); modes=definition['study']['correctionModes']
    positive_int(maximum_trials,'maximum_trials')
    if design.manifest['paired_trial_count']>maximum_trials:
        raise ValueError('Selected sampling plan exceeds the admitted local trial count; review the campaign budget before increasing it')
    trials=[]
    for trial in design.trials():
        trials.append(dict(trial_id=trial.trial_id,setting_index=trial.setting_index,
                           realization_index=trial.replicate_index,parameters=trial.parameters,
                           realization_seed=trial.realization_seed,
                           mode_cases=[dict(mode=m,logical_id=identity(dict(trial_id=trial.trial_id,mode=m))) for m in modes]))
    result=dict(schema='cameo-glue-sampled-design-v1',model=definition['model'],design=design.manifest,
                design_id=design.identity,trials=trials,physical_trials=len(trials),native_mode_cases=len(trials)*len(modes),
                dispatch_status='Design only: requires an explicitly verified native configuration/calibration mapping. scao is not an alias for the legacy two-WFS single mode.')
    if identity_version!=LEGACY_IDENTITY_VERSION:result['sampling_identity_version']=identity_version
    return result
