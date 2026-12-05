"""Declarative Glue layout packages; no bench names or optical calculations."""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import re
import shutil
from xml.etree import ElementTree as ET

from .contracts import digest, read_json, safe_name, sha

# Glue's final configuration serializes native real inputs to six significant
# decimal digits. Allow that rounding (at most 5e-6 relative) plus float32
# representation error. An absolute tolerance would hide errors in tiny
# physical inputs, so these checks deliberately keep abs_tol=0.
NATIVE_XML_REAL_RELATIVE_TOLERANCE = 5.1e-6


def package_file(directory, relative):
    """Resolve one declared regular file without escaping its package."""
    base = Path(directory).resolve()
    part = Path(relative)
    if not isinstance(relative, str) or not relative or part.is_absolute() or '..' in part.parts or '\\' in relative:
        raise ValueError('Package paths must be relative without parent traversal')
    target = base / part
    if target.is_symlink() or not target.is_file() or base not in target.resolve().parents:
        raise ValueError('Missing or redirected package file: ' + relative)
    return target


def parse_xml(wire):
    if len(wire) > 32 * 1024**2 or b'<!DOCTYPE' in wire.upper() or b'<!ENTITY' in wire.upper():
        raise ValueError('Unsupported or excessive Glue XML')
    body = re.sub(br'^\s*<\?xml[^>]*\?>', b'', wire, count=1)
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.fromstring(b'<RSIM>' + body + b'</RSIM>', parser=parser)
    if len(root) == 1 and root[0].tag == 'RSIM':
        root = root[0]
    for child in root:
        if child.tail and child.tail.strip():
            raise ValueError('Unexpected text outside Glue sections')
        child.tail = None
    return root


def xml_bytes(root):
    if root.tag != 'RSIM':
        raise ValueError('Expected Glue section container')
    return b'<?xml version="1.0" encoding="utf-8"?>\n' + b'\n'.join(ET.tostring(c, encoding='utf-8') for c in root) + b'\n'


def _input_creation(root, target):
    enabled = target.get('create_if_missing', False)
    if type(enabled) is not bool:
        raise ValueError('create_if_missing must be an explicit boolean')
    fields = ('owner_selector', 'owner_type', 'input_name')
    if not enabled:
        if any(key in target for key in fields):
            raise ValueError('Input creation metadata requires create_if_missing=true')
        return None
    owner_selector, owner_type, name = (target.get(key) for key in fields)
    named = r"\[@name=(?:'[^']+'|\"[^\"]+\")\]"
    anchored = r'\./(?:executor(?:'+named+r')?|simobj'+named+r')(?:/simobj'+named+r')*'
    if (not isinstance(owner_selector, str) or not re.fullmatch(anchored, owner_selector)
            or not isinstance(owner_type, str) or not owner_type.strip()
            or not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]*', name)
            or target.get('attribute') is not None
            or target.get('selector') != owner_selector+'/inputs/'+name):
        raise ValueError('Deferred inputs need an anchored owner, exact native type and direct input selector')
    owners = root.findall(owner_selector)
    if len(owners) != 1 or owners[0].get('type') != owner_type:
        raise ValueError('Deferred input owner must select exactly one existing object of the declared native type')
    if len(owners[0].findall('./inputs')) > 1:
        raise ValueError('Deferred input owner has duplicate inputs sections')
    return owners[0], name


def target_element(root, target, *, create=False):
    selector = target.get('selector')
    if not isinstance(selector, str) or not selector.startswith('./') or len(selector) > 2048:
        raise ValueError('An explicit relative ElementPath selector is required')
    creation = _input_creation(root, target)
    try:
        elements = root.findall(selector)
    except (SyntaxError, KeyError) as error:
        raise ValueError('Unsupported XML selector') from error
    if not elements and create and creation is not None:
        owner, name = creation
        inputs = owner.find('./inputs')
        if inputs is None:
            inputs = ET.Element('inputs')
            owner.insert(0, inputs)
        elements = [ET.SubElement(inputs, name)]
    if len(elements) != 1:
        raise ValueError('XML target must select exactly one existing element: ' + selector)
    attribute = target.get('attribute')
    if attribute is not None and (not isinstance(attribute, str) or not attribute or attribute not in elements[0].attrib):
        raise ValueError('Attribute target must already exist in the template')
    return elements[0]


def encode_value(value, kind):
    if kind.endswith('_array'):
        if not isinstance(value, list):
            raise ValueError('Array target requires a JSON array')
        if kind == 'string_array' and any(not isinstance(v, (str, list))
                or isinstance(v, str) and any(c in v for c in ',{}[]()') for v in value):
            raise ValueError('String array values cannot contain native vector delimiters')
        return '{' + ','.join(encode_value(v, kind if isinstance(v, list) else kind[:-6]) for v in value) + '}'
    if kind == 'string':
        if not isinstance(value, str) or '\x00' in value:
            raise ValueError('String target requires text')
        return value
    if kind == 'boolean':
        if not isinstance(value, bool):
            raise ValueError('Boolean target requires true/false')
        return 'true' if value else 'false'
    if kind == 'integer':
        if isinstance(value, str) and re.fullmatch(r'-?[0-9]+', value):
            return str(int(value))
        if type(value) is not int:
            raise ValueError('Integer target requires an integer or decimal integer text')
        return str(value)
    if kind == 'real':
        if type(value) not in (float, int) or not math.isfinite(value):
            raise ValueError('Real target requires a finite number')
        return format(value, '.17g')
    raise ValueError('Unsupported target value_type: ' + str(kind))


def target_value(value, target):
    kind = target['value_type']
    required = target.get('require_nonempty', target.get('create_if_missing') is True and kind.endswith('_array'))
    if type(required) is not bool or required and kind != 'string' and not kind.endswith('_array'):
        raise ValueError('require_nonempty must be a boolean constraint on a string or array target')
    def empty(item):
        return isinstance(item, (str, list)) and (not item or isinstance(item, list) and any(empty(v) for v in item))

    if required and empty(value):
        raise ValueError('A required external input cannot be empty')
    return encode_value(value, kind)


def pointer(document, path):
    """RFC 6901 JSON pointer; values are data, never executable expressions."""
    if path == '':
        return document
    if not isinstance(path, str) or not path.startswith('/'):
        raise ValueError('Asset bindings require an explicit JSON pointer')
    result = document
    for token in path[1:].split('/'):
        if re.search(r'~(?![01])', token):
            raise ValueError('Invalid JSON pointer escape')
        key = token.replace('~1', '/').replace('~0', '~')
        try:
            if isinstance(result, list):
                if not re.fullmatch(r'0|[1-9][0-9]*', key):
                    raise ValueError('JSON pointer array indices must be canonical nonnegative integers')
                result = result[int(key)]
            else:
                result = result[key]
        except (KeyError, IndexError, ValueError, TypeError) as error:
            raise ValueError('Missing asset value: ' + path) from error
    return result


def load_layout(path):
    path = Path(path).resolve()
    layout = read_json(path)
    if layout.get('schema') != 'glue-layout-v1':
        raise ValueError('Expected glue-layout-v1')
    safe_name(layout['layout_id'], 'layout ID')
    if not isinstance(layout.get('sysml_root'), str) or not layout['sysml_root'].strip():
        raise ValueError('Layout needs its explicit SysML root')
    template = package_file(path.parent, layout['template']['path'])
    if sha(template) != digest(layout['template']['sha256']):
        raise ValueError('Layout template checksum differs')
    root = parse_xml(template.read_bytes())
    targets = layout.get('targets', {})
    if not isinstance(targets, dict):
        raise ValueError('Targets must be an explicit dictionary')
    occupied = set()
    for key, target in targets.items():
        safe_name(key, 'target ID')
        element = target_element(root, target, create=True)
        location = (id(element), target.get('attribute'))
        if location in occupied:
            raise ValueError('Multiple target IDs address the same XML value')
        occupied.add(location)
        if target.get('value_type') not in ('real', 'integer', 'boolean', 'string', 'real_array', 'integer_array', 'string_array'):
            raise ValueError('Unsupported target type')
    bound = set()
    asset_ids = set()
    for asset in layout.get('assets', []):
        safe_name(asset['id'], 'asset ID')
        if asset['id'] in asset_ids:
            raise ValueError('Duplicate asset ID')
        asset_ids.add(asset['id'])
        file = package_file(path.parent, asset['path'])
        if sha(file) != digest(asset['sha256']):
            raise ValueError('Asset checksum differs: ' + asset['id'])
        if not isinstance(asset.get('version'), str) or not asset['version']:
            raise ValueError('Each immutable asset needs its version')
        for binding in asset.get('bindings', []):
            target = binding['target']
            if target not in targets or target in bound:
                raise ValueError('Missing or multiply assigned asset target')
            bound.add(target)
            if asset.get('kind', 'json') == 'json':
                target_value(pointer(read_json(file), binding['pointer']), targets[target])
            elif asset['kind'] != 'file' or targets[target]['value_type'] != 'string':
                raise ValueError('File assets must bind string paths')
    if any(target.get('create_if_missing') is True and key not in bound for key, target in targets.items()):
        raise ValueError('Every deferred input must have exactly one immutable asset binding')
    seed_targets = set()
    medium_keys = set()
    unit_keys = set()
    for group, fields, keys in [('medium_seeds', ('region_id', 'layer_id'), medium_keys),
                                ('detector_seeds', ('unit_id',), unit_keys)]:
        for item in layout.get(group, []):
            semantic = tuple(item[k] for k in fields)
            if not all(isinstance(v, str) and v for v in semantic) or semantic in keys:
                raise ValueError('Seed bindings need unique physical identities')
            keys.add(semantic)
            target = item['target']
            if target not in targets or targets[target]['value_type'] != 'integer' or target in bound | seed_targets:
                raise ValueError('Seed target is missing, duplicated or calibrated')
            seed_targets.add(target)
    if layout.get('executor_seed_target'):
        key = layout['executor_seed_target']
        if key not in targets or targets[key]['value_type'] != 'integer' or key in bound | seed_targets:
            raise ValueError('Invalid executor seed target')
        seed_targets.add(key)
    for key, target in targets.items():
        if 'native_seed_bits' in target and (key not in seed_targets or
                type(target['native_seed_bits']) is not int or target['native_seed_bits'] not in (32, 64)):
            raise ValueError('Native seed widths must be 32/64 on declared named seed targets')
    declarations = layout.get('execution_backends', {})
    if not isinstance(declarations, dict) or set(declarations) - {'cpu', 'cuda'}:
        raise ValueError('Compute variants must explicitly name cpu/cuda')
    for backend, declaration in declarations.items():
        overrides = declaration.get('overrides')
        if not isinstance(overrides, dict) or not overrides:
            raise ValueError('Each compute variant needs explicit native execution target overrides')
        for key, value in overrides.items():
            if (key not in targets or targets[key].get('execution_only') is not True or
                    key in bound | seed_targets):
                raise ValueError('Compute variants may override only declared execution-only targets')
            encode_value(value, targets[key]['value_type'])
        libraries = declaration.get('libraries', [])
        if not isinstance(libraries, list) or len(libraries) != len(set(libraries)):
            raise ValueError('Compute variant libraries must be distinct explicit plugin names')
        for library in libraries:
            safe_name(library, 'execution plugin library')
        if libraries and len(root.findall('./libraries')) != 1:
            raise ValueError('Compute libraries require exactly one existing native libraries section')
        if backend == 'cuda':
            from .contracts import positive_int
            positive_int(declaration['minimum_gpu_memory_mb'], 'layout minimum GPU memory')
            names = declaration.get('allowed_gpu_names')
            if not isinstance(names, list) or not names or any(not isinstance(n, str) or not n.strip() for n in names):
                raise ValueError('CUDA layout variant needs explicit compatible GPU names')
    if set(declarations) == {'cpu', 'cuda'} and set(declarations['cpu']['overrides']) != set(declarations['cuda']['overrides']):
        raise ValueError('CPU and CUDA variants must resolve the same execution target set')
    preparation = layout.get('parameter_preparation')
    if preparation is not None:
        if not isinstance(preparation, dict):
            raise ValueError('Parameter preparation must be an explicit declaration')
        safe_name(preparation['adapter'], 'local parameter adapter ID')
        configuration = preparation['configuration']
        file = package_file(path.parent, configuration['path'])
        if sha(file) != digest(configuration['sha256']):
            raise ValueError('Parameter preparation configuration checksum differs')
        read_json(file)
        for group in ('parameters', 'outputs'):
            members = preparation[group]
            if not isinstance(members, list) or not members or len(members) != len(set(members)):
                raise ValueError('Local parameter preparation needs distinct ' + group)
            for key in members:
                safe_name(key, 'parameter preparation ' + group)
        protected = bound | seed_targets | {key for key, target in targets.items() if target.get('execution_only')}
        if not set(preparation['outputs']) <= targets.keys() or set(preparation['outputs']) & protected:
            raise ValueError('Local preparation outputs may not select calibration, seed or execution targets')
    final = layout.get('final_configuration', {}).get('glob')
    if not isinstance(final, str) or not final or Path(final).is_absolute() or '..' in Path(final).parts:
        raise ValueError('Declare the Glue-produced final configuration output glob')
    return layout


def materialize(layout_path, row, *, asset_root=None, backend=None):
    """Instantiate one ordinary XML in an allocated worker; no field evolution."""
    layout_path = Path(layout_path)
    layout = load_layout(layout_path)
    if row['layout_id'] != layout['layout_id'] or row['layout_sha256'] != sha(layout_path):
        raise ValueError('Sample row belongs to another pinned layout')
    root = parse_xml(package_file(layout_path.parent, layout['template']['path']).read_bytes())
    assigned = set()

    def apply(key, value):
        if key not in layout['targets'] or key in assigned:
            raise ValueError('Unknown or multiply assigned XML target: ' + key)
        target = layout['targets'][key]
        element = target_element(root, target, create=True)
        wire = target_value(value, target)
        if target.get('attribute'):
            element.set(target['attribute'], wire)
        else:
            element.text = wire
        assigned.add(key)

    for asset in layout.get('assets', []):
        file = package_file(asset_root or layout_path.parent, asset['path'])
        document = read_json(file) if asset.get('kind', 'json') == 'json' else None
        for binding in asset.get('bindings', []):
            apply(binding['target'], pointer(document, binding['pointer']) if document is not None else str(file.resolve()))
    execution_keys = {key for declaration in layout.get('execution_backends', {}).values()
                      for key in declaration['overrides']}
    if execution_keys & (set(row.get('overrides', {})) | set(row.get('seed_values', {}))):
        raise ValueError('Scientific rows and seeds cannot select execution backend targets')
    for key, value in row.get('overrides', {}).items():
        apply(key, value)
    for key, value in row.get('seed_values', {}).items():
        bits = layout['targets'][key].get('native_seed_bits', 64)
        if not 0 <= int(value) < 2**bits:
            raise ValueError('Named seed exceeds the declared native integer width')
        apply(key, value)
    if backend is not None and layout.get('execution_backends'):
        if backend not in layout['execution_backends']:
            raise ValueError('Requested compute variant is not declared by this layout')
        for key, value in layout['execution_backends'][backend]['overrides'].items():
            apply(key, value)
        libraries = layout['execution_backends'][backend].get('libraries', [])
        if libraries:
            section = root.find('./libraries')
            existing = {element.text for element in section.findall('./library')}
            for library in libraries:
                if library not in existing:
                    ET.SubElement(section, 'library').text = library
    verify_named_seeds(layout, root, row)
    verify_asset_bindings(layout, root, layout_path, asset_root=asset_root, native_rounding=False)
    return root, xml_bytes(root)


def _decode_input(wire, kind):
    text = '' if wire is None else str(wire)
    if kind.endswith('_array'):
        text = text.strip()
        if not (text.startswith('{') and text.endswith('}')):
            raise ValueError('Native array input has invalid syntax')
        body = text[1:-1]
        if not body.strip():
            return []
        tokens, depth, start = [], 0, 0
        for at, char in enumerate(body):
            depth += (char == '{') - (char == '}')
            if depth < 0:
                raise ValueError('Native array input has invalid nesting')
            if char == ',' and depth == 0:
                tokens.append(body[start:at].strip()); start = at+1
        if depth:
            raise ValueError('Native array input has invalid nesting')
        tokens.append(body[start:].strip())
        if any(not token for token in tokens):
            raise ValueError('Native array input has an empty value')
        return [_decode_input(token, kind if token.startswith('{') else kind[:-6]) for token in tokens]
    if kind == 'real':
        try:
            value = Decimal(text.strip())
        except InvalidOperation as error:
            raise ValueError('Native real input has invalid syntax') from error
        if not value.is_finite():
            raise ValueError('Native real input is nonfinite')
        return value
    if kind == 'integer':
        if not re.fullmatch(r'-?[0-9]+', text.strip()):
            raise ValueError('Native integer input has invalid syntax')
        return int(text)
    if kind == 'boolean':
        if text.strip().lower() not in ('0', '1', 'false', 'true'):
            raise ValueError('Native boolean input has invalid syntax')
        return text.strip().lower() in ('1', 'true')
    if kind == 'string':
        return text
    raise ValueError('Unsupported native input type')


def _element_value(element, kind, attribute=None):
    if attribute is not None:
        return _decode_input(element.get(attribute), kind)
    if len(element):
        if not kind.endswith('_array') or [child.tag for child in element] != ['_'+str(i) for i in range(len(element))]:
            raise ValueError('Native input collection has invalid shape or ordering')
        return [_element_value(child, kind if len(child) or (child.text or '').strip().startswith('{') else kind[:-6])
                for child in element]
    return _decode_input(element.text, kind)


def _same_input(actual, expected, *, native_rounding):
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(
            _same_input(a, b, native_rounding=native_rounding) for a, b in zip(actual, expected))
    if isinstance(expected, Decimal):
        if not isinstance(actual, Decimal):
            return False
        if not native_rounding or expected == 0:
            return actual == expected
        # Half one six-significant-digit writer place; no absolute floor at zero.
        quantum = Decimal(10) ** (expected.copy_abs().adjusted()-5)
        return abs(actual-expected) <= quantum*Decimal('0.50000001')
    return type(actual) is type(expected) and actual == expected


def verify_asset_bindings(layout, configuration, layout_path, *, asset_root=None, native_rounding=True):
    """Require every immutable asset value in materialized and native-final XML."""
    for asset in layout.get('assets', []):
        file = package_file(asset_root or Path(layout_path).parent, asset['path'])
        if sha(file) != digest(asset['sha256']):
            raise ValueError('Asset checksum differs: ' + asset['id'])
        document = read_json(file) if asset.get('kind', 'json') == 'json' else None
        for binding in asset.get('bindings', []):
            target = layout['targets'][binding['target']]
            value = pointer(document, binding['pointer']) if document is not None else str(file.resolve())
            expected = _decode_input(target_value(value, target), target['value_type'])
            element = target_element(configuration, target)
            actual = _element_value(element, target['value_type'], target.get('attribute'))
            if not _same_input(actual, expected, native_rounding=native_rounding):
                raise ValueError('Native configuration asset value differs: ' + binding['target'])


def verify_execution_backend(layout, configuration, backend):
    declaration = layout.get('execution_backends', {}).get(backend)
    if declaration is None:
        raise ValueError('Final native configuration has no declared compute variant')
    for key, value in declaration['overrides'].items():
        target = layout['targets'][key]
        element = target_element(configuration, target)
        actual = element.get(target['attribute']) if target.get('attribute') else element.text
        expected = encode_value(value, target['value_type'])
        if target['value_type'] == 'boolean':
            actual = {'1': 'true', '0': 'false'}.get((actual or '').strip().lower(), (actual or '').strip().lower())
        if actual != expected:
            raise ValueError('Glue-produced final configuration compute variant differs: ' + key)
    actual_libraries = {element.text for element in configuration.findall('./libraries/library')}
    if not set(declaration.get('libraries', [])) <= actual_libraries:
        raise ValueError('Glue-produced final configuration omits a selected execution plugin')


def verify_named_seeds(layout, configuration, row):
    named = {item['target'] for group in ('medium_seeds', 'detector_seeds') for item in layout.get(group, [])}
    if layout.get('executor_seed_target'):
        named.add(layout['executor_seed_target'])
    if set(row.get('seed_values', {})) != named:
        raise ValueError('Sample row does not contain exactly the declared named seeds')
    for key, value in row['seed_values'].items():
        target = layout['targets'][key]; element = target_element(configuration, target)
        actual = element.get(target['attribute']) if target.get('attribute') else element.text
        if (actual or '').strip() != encode_value(value, target['value_type']):
            raise ValueError('Glue-produced final configuration named seed differs: ' + key)


def verify_parameter_overrides(layout, configuration, row, *, relative_tolerance=NATIVE_XML_REAL_RELATIVE_TOLERANCE):
    """Check native inputs within their XML precision, with no absolute floor."""
    if not math.isfinite(relative_tolerance) or not 0 <= relative_tolerance <= NATIVE_XML_REAL_RELATIVE_TOLERANCE:
        raise ValueError('Native parameter tolerance must be a small finite relative value')

    def decode(wire, kind):
        text = '' if wire is None else str(wire)
        if kind.endswith('_array'):
            text = text.strip()
            if not (text.startswith('{') and text.endswith('}')):
                raise ValueError('Native array parameter has invalid syntax')
            return [] if not text[1:-1].strip() else [decode(token.strip(), kind[:-6]) for token in text[1:-1].split(',')]
        if kind == 'real':
            value = float(text)
            if not math.isfinite(value):
                raise ValueError('Native real parameter is nonfinite')
            return value
        if kind == 'integer':
            if not re.fullmatch(r'-?[0-9]+', text.strip()):
                raise ValueError('Native integer parameter has invalid syntax')
            return int(text)
        if kind == 'boolean':
            if text.strip().lower() not in ('0', '1', 'false', 'true'):
                raise ValueError('Native boolean parameter has invalid syntax')
            return text.strip().lower() in ('1', 'true')
        if kind == 'string':
            return text
        raise ValueError('Unsupported native parameter type')

    def same(actual, expected, kind):
        if kind.endswith('_array'):
            return len(actual) == len(expected) and all(same(a, b, kind[:-6]) for a, b in zip(actual, expected))
        return math.isclose(actual, expected, rel_tol=relative_tolerance, abs_tol=0.) if kind == 'real' else actual == expected

    for key, value in row.get('overrides', {}).items():
        if key not in layout['targets']:
            raise ValueError('Unknown sampled native target: ' + key)
        target = layout['targets'][key]
        element = target_element(configuration, target)
        wire = element.get(target['attribute']) if target.get('attribute') else element.text
        kind = target['value_type']
        if not same(decode(wire, kind), decode(encode_value(value, kind), kind), kind):
            raise ValueError('Glue-produced final configuration parameter differs: ' + key)


def export_layout(configuration, directory, *, layout_id, sysml_root, targets, assets=(),
                  medium_seeds=(), detector_seeds=(), executor_seed_target=None,
                  final_configuration_glob='*.xml', qualification=None, execution_backends=None):
    """Package caller-built native XML and real per-unit data without bench logic.

    Each asset supplies a package-relative path plus either JSON ``data`` or an
    existing ``source`` file. Missing calibration/nominal payloads are not invented.
    """
    from .contracts import atomic_json
    directory = Path(directory)
    if directory.exists():
        raise ValueError('Choose a new immutable layout package directory')
    safe_name(layout_id, 'layout ID')
    directory.mkdir(parents=True, mode=0o700)
    (directory/'template.xml').write_bytes(xml_bytes(configuration))
    records = []
    for original in assets:
        record = deepcopy(original)
        if 'payload' in record:
            if 'data' in record:
                raise ValueError('Asset has two JSON payloads')
            record['data'] = record.pop('payload')
        relative = Path(record['path'])
        if relative.is_absolute() or '..' in relative.parts or '\\' in record['path']:
            raise ValueError('Asset destination must stay within the layout package')
        target = directory/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise ValueError('Duplicate package asset path')
        if 'data' in record:
            if 'source' in record:
                raise ValueError('Asset has two payload sources')
            atomic_json(target, record.pop('data'), immutable=True)
        else:
            source = Path(record.pop('source'))
            if source.is_symlink() or not source.is_file():
                raise ValueError('Asset source is missing')
            shutil.copyfile(source, target)
        record['sha256'] = sha(target)
        records.append(record)
    layout = dict(schema='glue-layout-v1', layout_id=layout_id, sysml_root=sysml_root,
                  template=dict(path='template.xml', sha256=sha(directory/'template.xml')),
                  targets=targets, assets=records, medium_seeds=list(medium_seeds),
                  detector_seeds=list(detector_seeds), final_configuration=dict(glob=final_configuration_glob),
                  qualification=qualification or dict(status='unspecified', note='Execution does not establish optical qualification'))
    if executor_seed_target is not None:
        layout['executor_seed_target'] = executor_seed_target
    if execution_backends is not None:
        layout['execution_backends'] = deepcopy(execution_backends)
    atomic_json(directory/'layout.json', layout, immutable=True)
    load_layout(directory/'layout.json')
    return directory/'layout.json'
