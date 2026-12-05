"""Versioned, layout-independent scenario sampling from explicit study data."""
import itertools
import math
from pathlib import Path
import random
from statistics import NormalDist

from .contracts import identity, positive_int, read_json, safe_name, sha
from .layout import encode_value, load_layout, package_file

SEED_VERSION = 'semantic-layout-seeds-v1'
NATIVE_SEED_MAPPING_VERSION = 'declared-native-seed-width-v2'


def seed(master, domain, *labels):
    return int(identity(dict(version=SEED_VERSION, master=str(master), domain=domain, labels=labels))[:16], 16)


def native_seed(layout, target, semantic):
    bits = layout['targets'][target].get('native_seed_bits', 64)
    # Keep the physical stream generator unchanged; only encode the declared
    # native target's width. Both halves contribute to a 32-bit executor seed.
    return semantic if bits == 64 else (semantic ^ (semantic >> 32)) & 0xffffffff


def quantile(parameter, q):
    distribution = parameter.get('distribution', 'uniform')
    if distribution == 'choice':
        values = parameter['values']
        if not isinstance(values, list) or not values:
            raise ValueError('Choice parameter needs values')
        return values[min(len(values)-1, int(q*len(values)))]
    if distribution == 'normal':
        mean, std = parameter['mean'], parameter['stddev']
        if not math.isfinite(mean) or not math.isfinite(std) or std <= 0:
            raise ValueError('Normal parameter needs finite mean and positive standard deviation')
        lower, upper = parameter.get('minimum'), parameter.get('maximum')
        normal = NormalDist(mean, std)
        a = normal.cdf(lower) if lower is not None else 0.
        b = normal.cdf(upper) if upper is not None else 1.
        if not a < b:
            raise ValueError('Empty normal interval')
        return normal.inv_cdf(max(1e-15, min(1-1e-15, a+(b-a)*q)))
    low, high = parameter['minimum'], parameter['maximum']
    if type(low) not in (int, float) or type(high) not in (int, float) or not math.isfinite(low) or not math.isfinite(high) or low >= high:
        raise ValueError('Parameter requires finite increasing bounds')
    if distribution == 'uniform':
        return low+(high-low)*q
    if distribution == 'loguniform' and low > 0:
        return math.exp(math.log(low)+(math.log(high)-math.log(low))*q)
    raise ValueError('Unsupported parameter distribution')


def validate_definition(study):
    """Validate an editable definition before any files or jobs are touched."""
    if study.get('schema') != 'glue-study-v1':
        raise ValueError('Expected glue-study-v1')
    safe_name(study['study_id'], 'study ID')
    if not isinstance(study.get('model'), dict) or not isinstance(study.get('layouts'), list):
        raise ValueError('Study needs model and layout references')
    policy = study['sampling']
    if policy['method'] not in ('lhs', 'random', 'grid', 'explicit'):
        raise ValueError('Unsupported sampling method')
    if isinstance(policy['seed'], bool) or not str(policy['seed']).isdecimal() or not 0 <= int(policy['seed']) < 2**64:
        raise ValueError('Master seed must be uint64 decimal text or integer')
    positive_int(policy.get('replicates', 1), 'replicates')
    parameters = study.get('parameters', [])
    if not isinstance(parameters, list) or len({p['id'] for p in parameters}) != len(parameters):
        raise ValueError('Distinct parameter definitions required')
    for p in parameters:
        safe_name(p['id'], 'parameter ID')
        if p.get('scope') not in ('environment', 'system') or not isinstance(p.get('targets'), dict):
            raise ValueError('Parameter needs scope and explicit per-layout targets')
        if any(not isinstance(v, list) or any(not isinstance(x, str) for x in v) for v in p['targets'].values()):
            raise ValueError('Parameter targets must be lists of target IDs')
        reasons = p.get('not_applicable', {})
        if not isinstance(reasons, dict) or any(not isinstance(v, str) or not v.strip() for v in reasons.values()):
            raise ValueError('Not-applicable parameters need explicit per-layout reasons')
        quantile(p, .5)
    if policy['method'] in ('lhs', 'random'):
        positive_int(policy['samples'], 'sample count')
    elif policy['method'] == 'explicit' and not isinstance(policy.get('rows'), list):
        raise ValueError('Explicit sampling needs rows')
    return study


def sample_study(study_path, *, maximum_cases=100000, definition=None, local_preparers=None):
    path = Path(study_path).resolve()
    study = validate_definition(read_json(path) if definition is None else definition)
    directory = path.parent
    model = study['model']
    model_path = package_file(directory, model['path'])
    if sha(model_path) != model['source_sha256'] or not isinstance(model.get('element'), str):
        raise ValueError('Study SysML snapshot differs')
    layouts = []
    for artifact in study.get('artifacts', []):
        if sha(package_file(directory, artifact['path'])) != artifact['sha256']:
            raise ValueError('Declared study provenance artifact differs')
    for reference in study['layouts']:
        lp = package_file(directory, reference['path'])
        if sha(lp) != reference['sha256']:
            raise ValueError('Study layout manifest differs')
        layouts.append((lp, load_layout(lp)))
    if not layouts or len({v['layout_id'] for _, v in layouts}) != len(layouts):
        raise ValueError('Select distinct layout packages')
    from .local_preparation import LocalPreparation
    preparation = LocalPreparation(local_preparers)
    admitted = {layout['layout_id']: preparation.resolve(lp, layout) for lp, layout in layouts}
    policy = study['sampling']
    master = policy['seed']
    if isinstance(master, bool) or not str(master).isdecimal() or not 0 <= int(master) < 2**64:
        raise ValueError('Master seed must be uint64 decimal text or integer')
    replicates = positive_int(policy.get('replicates', 1), 'replicates')
    parameters = sorted(study.get('parameters', []), key=lambda p: p['id'])
    if len({p['id'] for p in parameters}) != len(parameters):
        raise ValueError('Duplicate parameter IDs')
    for parameter in parameters:
        safe_name(parameter['id'], 'parameter ID')
        if parameter.get('scope') not in ('environment', 'system'):
            raise ValueError('Parameter scope is environment or system')
        for _, layout in layouts:
            if layout['layout_id'] not in parameter['targets']:
                raise ValueError('Declare targets, or explicit [] for not applicable, for every selected layout')
            for target in parameter.get('targets', {}).get(layout['layout_id'], []):
                if target not in layout['targets']:
                    raise ValueError('Unknown parameter target')
                if parameter.get('unit') != layout['targets'][target].get('unit'):
                    raise ValueError('Parameter/target units differ')
                protected = {binding['target'] for asset in layout.get('assets', []) for binding in asset.get('bindings', [])}
                protected |= {v['target'] for name in ('medium_seeds', 'detector_seeds') for v in layout.get(name, [])}
                protected |= {key for key, value in layout['targets'].items() if value.get('execution_only')}
                if layout.get('executor_seed_target'): protected.add(layout['executor_seed_target'])
                if target in protected:
                    raise ValueError('Sampled parameters cannot overwrite calibration or named seed targets')
            adapted = layout.get('parameter_preparation', {}).get('parameters', [])
            if parameter['id'] in adapted and parameter['targets'][layout['layout_id']]:
                raise ValueError('An adapted parameter cannot also assign direct native targets')
            if (policy['method'] != 'explicit' and not parameter['targets'][layout['layout_id']]
                    and parameter['id'] not in adapted
                    and not parameter.get('not_applicable', {}).get(layout['layout_id'])):
                raise ValueError('Sampled parameter needs native targets, admitted preparation, or an explicit not-applicable reason: ' + parameter['id'])
    parameter_ids = {p['id'] for p in parameters}
    for _, layout in layouts:
        if not set(layout.get('parameter_preparation', {}).get('parameters', [])) <= parameter_ids:
            raise ValueError('Local adapter declares an unknown study parameter')
    method = policy['method']
    explicit_overrides = {}
    override_provenance = {}
    if method == 'explicit':
        source_rows = policy['rows']
        settings = [row.get('parameters', row) for row in source_rows]
        explicit_overrides = {i: row.get('overrides', {}) for i, row in enumerate(source_rows) if 'parameters' in row}
        override_provenance = {i: row.get('override_provenance', dict(status='unverified-explicit-values',
            note='Reported parameter values are not a verified derivation of native overrides.'))
            for i, row in enumerate(source_rows) if 'parameters' in row and row.get('overrides')}
        if not isinstance(settings, list) or any(set(row) != {p['id'] for p in parameters} for row in settings):
            raise ValueError('Explicit rows must name every declared parameter exactly once')
    elif method == 'grid':
        levels = []
        for p in parameters:
            if p.get('distribution') == 'choice':
                levels.append(p['values'])
            else:
                count = positive_int(p.get('levels', 2), 'grid levels')
                levels.append([quantile(p, (i/(count-1) if count > 1 else .5)) for i in range(count)])
        count = math.prod(len(v) for v in levels)
        if count*replicates*len(layouts) > maximum_cases:
            raise ValueError('Grid exceeds case budget')
        settings = [dict(zip([p['id'] for p in parameters], values)) for values in itertools.product(*levels)]
    elif method in ('lhs', 'random'):
        count = positive_int(policy['samples'], 'sample count', maximum_cases)
        settings = [{} for _ in range(count)]
        for p in parameters:
            rng = random.Random(seed(master, 'parameter', p['id']))
            order = list(range(count))
            if method == 'lhs':
                # Explicit Fisher-Yates using only Random.random's stable API.
                for i in range(count-1, 0, -1):
                    j = int(rng.random()*(i+1)); order[i], order[j] = order[j], order[i]
            for i in range(count):
                q = (order[i]+rng.random())/count if method == 'lhs' else rng.random()
                settings[i][p['id']] = quantile(p, q)
    else:
        raise ValueError('Sampling method must be lhs, random, grid or explicit')
    if not settings or len(settings)*replicates*len(layouts) > maximum_cases:
        raise ValueError('Study exceeds case budget')
    rows = []
    for setting_index, values in enumerate(settings):
        environment = {p['id']: values[p['id']] for p in parameters if p['scope'] == 'environment'}
        environment_id = identity(environment)
        for replicate in range(replicates):
            scenario = identity(dict(master=str(master), environment=environment_id, replicate=replicate))
            for lp, layout in layouts:
                overrides = {}
                for p in parameters:
                    for target in p.get('targets', {}).get(layout['layout_id'], []):
                        if target in overrides:
                            raise ValueError('Parameters assign the same native target')
                        encode_value(values[p['id']], layout['targets'][target]['value_type'])
                        overrides[target] = values[p['id']]
                native = explicit_overrides.get(setting_index, {})
                if native and layout['layout_id'] not in native:
                    raise ValueError('Explicit native rows must declare every selected layout, including {} when not applicable')
                protected = {binding['target'] for asset in layout.get('assets', []) for binding in asset.get('bindings', [])}
                protected |= {v['target'] for name in ('medium_seeds', 'detector_seeds') for v in layout.get(name, [])}
                protected |= {key for key, value in layout['targets'].items() if value.get('execution_only')}
                if layout.get('executor_seed_target'): protected.add(layout['executor_seed_target'])
                for target, value in native.get(layout['layout_id'], {}).items():
                    if target not in layout['targets'] or target in overrides or target in protected:
                        raise ValueError('Invalid or multiply assigned explicit native target')
                    encode_value(value, layout['targets'][target]['value_type'])
                    overrides[target] = value
                seeds, semantic_seeds = {}, {}
                medium = []
                for item in layout.get('medium_seeds', []):
                    value = seed(master, 'medium', scenario, item['region_id'], item['layer_id'])
                    semantic_seeds[item['target']] = str(value)
                    seeds[item['target']] = str(native_seed(layout, item['target'], value))
                    medium.append(dict(region_id=item['region_id'], layer_id=item['layer_id'], seed=seeds[item['target']]))
                detectors = []
                for item in layout.get('detector_seeds', []):
                    value = seed(master, 'detector', scenario, item['unit_id'])
                    semantic_seeds[item['target']] = str(value)
                    seeds[item['target']] = str(native_seed(layout, item['target'], value))
                    detectors.append(dict(unit_id=item['unit_id'], seed=seeds[item['target']]))
                if layout.get('executor_seed_target'):
                    target = layout['executor_seed_target']; value = seed(master, 'executor', scenario)
                    semantic_seeds[target] = str(value)
                    seeds[target] = str(native_seed(layout, target, value))
                case_id = identity(dict(scenario=scenario, values=values, overrides=overrides, layout_sha256=sha(lp)))
                row = dict(case_id=case_id, layout_id=layout['layout_id'], layout_sha256=sha(lp),
                    scenario_id=scenario, environment_id=environment_id, replicate=replicate,
                    setting_index=setting_index, parameters=values, environment=environment,
                    overrides=overrides, seed_values=seeds, medium_seeds=medium, detector_seeds=detectors,
                    semantic_seed_values=semantic_seeds, native_seed_mapping_version=NATIVE_SEED_MAPPING_VERSION,
                    not_applied_parameters=[p['id'] for p in parameters if not p['targets'][layout['layout_id']]],
                    explicit_override_provenance=override_provenance.get(setting_index))
                rows.append(preparation.apply(admitted[layout['layout_id']], layout, row, parameters))
    return dict(schema='glue-sampled-rows-v1', seed_version=SEED_VERSION,
                native_seed_mapping_version=NATIVE_SEED_MAPPING_VERSION, sampling=policy,
                model=dict(element=model['element'], source_sha256=sha(model_path)),
                layouts=[dict(layout_id=v['layout_id'], path=str(p), sha256=sha(p)) for p,v in layouts],
                physical_scenarios=len({row['scenario_id'] for row in rows}),
                sampled_settings=len(settings), native_cases=len(rows), rows=rows)
