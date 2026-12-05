"""Admitted local parameter adapters; workers never execute package code."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import sys

from .contracts import digest, identity, read_json, safe_name, sha
from .layout import encode_value, package_file


class LocalPreparation:
    """Resolve explicitly trusted code once, then convert ordinary sample rows.

    An editable study can select an adapter ID, but cannot supply executable
    paths. Those paths and every source checksum come from the local profile.
    Adapter output is restricted to the layout's declared native targets.
    """

    def __init__(self, registry=None):
        entries = registry or []
        if not isinstance(entries, list):
            raise ValueError('Local preparers must be an explicit allowlist')
        self.entries = {}
        self.loaded = {}
        for entry in entries:
            key = safe_name(entry['id'], 'local preparer ID')
            if key in self.entries:
                raise ValueError('Duplicate local preparer ID')
            self.entries[key] = entry

    def resolve(self, layout_path, layout):
        declaration = layout.get('parameter_preparation')
        if not declaration:
            return None
        adapter_id = declaration['adapter']
        if adapter_id not in self.entries:
            raise ValueError('Required local parameter adapter is not admitted: ' + adapter_id)
        entry = self.entries[adapter_id]
        source = entry['source']
        if Path(source['path']).suffix != '.py':
            raise ValueError('Local preparation entrypoint must be Python source')
        files = [source] + entry.get('dependencies', [])
        paths = set()
        for record in files:
            path = Path(record['path'])
            if (not path.is_absolute() or path.is_symlink() or not path.is_file()
                    or str(path.resolve()) in paths or sha(path) != digest(record['sha256'])):
                raise ValueError('Local preparer source is missing, redirected or changed')
            paths.add(str(path.resolve()))
        function_name = entry['function']
        if not isinstance(function_name, str) or not function_name.isidentifier() or function_name.startswith('_'):
            raise ValueError('Declare one public local preparation function')
        code_identity = identity(entry)
        if code_identity not in self.loaded:
            spec = importlib.util.spec_from_file_location('glue_local_preparer_' + code_identity, source['path'])
            if spec is None or spec.loader is None:
                raise ValueError('Local preparer is not a Python source file')
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            try:
                spec.loader.exec_module(module)
            except BaseException:
                if sys.modules.get(spec.name) is module:
                    del sys.modules[spec.name]
                raise
            function = getattr(module, function_name, None)
            if not callable(function):
                raise ValueError('Local preparation entrypoint is not callable')
            self.loaded[code_identity] = function
        configuration = declaration['configuration']
        path = package_file(Path(layout_path).parent, configuration['path'])
        if sha(path) != configuration['sha256']:
            raise ValueError('Local parameter configuration changed')
        return dict(function=self.loaded[code_identity], configuration=read_json(path),
                    identity=code_identity, configuration_sha256=configuration['sha256'],
                    adapter_id=adapter_id, template_xml=package_file(Path(layout_path).parent, layout['template']['path']).read_bytes())

    def apply(self, prepared, layout, row, parameters):
        if prepared is None:
            return row
        declaration = layout['parameter_preparation']
        argument = dict(layout=deepcopy(layout), configuration=deepcopy(prepared['configuration']),
                        row=deepcopy(row), parameters=deepcopy(parameters), template_xml=prepared['template_xml'])
        result = prepared['function'](**argument)
        if not isinstance(result, dict) or not isinstance(result.get('overrides'), dict):
            raise ValueError('Local adapter must return typed native overrides')
        values = result['overrides']
        if set(values) != set(declaration['outputs']):
            raise ValueError('Local adapter output differs from its complete declared target set')
        applied = result.get('applied_parameters')
        if (not isinstance(applied, list) or len(applied) != len(set(applied))
                or set(applied) != set(declaration['parameters'])):
            raise ValueError('Local adapter must account for every declared parameter')
        if set(values) & set(row['overrides']):
            raise ValueError('Direct/explicit values and local adapter overlap')
        for key, value in values.items():
            encode_value(value, layout['targets'][key]['value_type'])
        row['overrides'].update(values)
        row['not_applied_parameters'] = [key for key in row['not_applied_parameters'] if key not in applied]
        row['parameter_preparation'] = dict(adapter_id=prepared['adapter_id'],
            source_identity=prepared['identity'], configuration_sha256=prepared['configuration_sha256'],
            applied_parameters=sorted(applied), native_overrides_identity=identity(values),
            diagnostics=result.get('diagnostics', {}))
        row['case_id'] = identity(dict(scenario=row['scenario_id'], values=row['parameters'],
            overrides=row['overrides'], layout_sha256=row['layout_sha256'],
            parameter_preparation=row['parameter_preparation']))
        return row
