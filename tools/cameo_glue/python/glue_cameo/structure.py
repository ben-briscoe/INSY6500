"""Check declared class/reference closure without a native inheritance registry.

The caller supplies reviewed public-base observations from its selected headers
or a C++ frontend. This module does not parse C++, infer private implementation
details, initialize models, or establish concrete simulation correctness. With
no independent observations it checks declared contracts only and says so.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

from .audit import _catalog, resolve_definition_bindings, validate_manifest


def check_structure(manifests: Sequence[Mapping[str, Any]], *,
                    public_bases: Mapping[str, Sequence[str]] | None = None,
                    catalog: Mapping[str, Any] | None = None,
                    aliases: Mapping[str, str] | None = None,
                    ignored_native_bases: Mapping[str, str] | None = None,
                    required_native_types: Sequence[str] = (),
                    reference_fixtures: Sequence[Mapping[str, str]] = ()) -> dict[str, Any]:
    """Verify direct specializations and explicitly requested provider wiring.

    Native names are fully qualified. Apart from a leading ``::``, aliases must
    be supplied explicitly; namespace lookup is never guessed. A reference's API
    must be mapped, but an abstract library need not supply a concrete provider.
    Qualification fixtures name the concrete providers required by a composition.
    ``required_native_types`` can be taken from the native catalog for the
    libraries being qualified; it detects types omitted from the mapping itself.
    """
    issues, definitions, natives = [], {}, {}

    def native_name(name):
        if not isinstance(name, str) or not name.strip():
            raise ValueError('Native type names must be nonempty strings.')
        return name.strip().removeprefix('::')

    alias_map = {native_name(key): native_name(value) for key, value in (aliases or {}).items()}
    ignored = {native_name(key): reason for key, reason in (ignored_native_bases or {}).items()}
    if any(not isinstance(reason, str) or not reason.strip() for reason in ignored.values()):
        raise ValueError('Ignored native bases require explicit reasons.')

    def canonical(name):
        name, visited = native_name(name), set()
        while name in alias_map:
            if name in visited:
                raise ValueError('Cyclic native type alias: '+name)
            visited.add(name); name = alias_map[name]
        return name

    # Validate even unused aliases so a bad spelling cannot hide in a contract.
    for name in alias_map:
        canonical(name)
    observations = None
    if public_bases is not None:
        observations = {}
        for name, bases in public_bases.items():
            if not isinstance(bases, (list, tuple)):
                raise ValueError('Public-base observations must contain ordered arrays.')
            observations[canonical(name)] = [canonical(base) for base in bases]

    def issue(code, definition=None, **details):
        issues.append(dict(code=code, sysml_type=(definition or {}).get('sysml_type'),
                           native_type=(definition or {}).get('native_type'), **details))

    for manifest in manifests:
        validate_manifest(manifest)
        for definition in manifest['definitions']:
            name = definition['sysml_type']
            if name in definitions:
                raise ValueError('Duplicate semantic type: '+name)
            definitions[name] = definition
            if definition['native_type']:
                native = canonical(definition['native_type'])
                if native in natives:
                    raise ValueError('Duplicate native type: '+native)
                natives[native] = definition

    schemas = {} if catalog is None else {
        canonical(row['type_name']): row for row in _catalog(catalog)['models']}
    required = [canonical(name) for name in required_native_types]
    for native in required:
        if native not in natives:
            issue('required_native_type_unmapped', required_native_type=native)
    edges = {}
    source_checked = 0
    for name, definition in definitions.items():
        edges[name] = []
        for base in definition.get('semantic_bases', []):
            if base not in definitions:
                # Display-only standard SysML interfaces have no C++ contract.
                if definition['role'] != 'display-interface':
                    issue('semantic_base_unmapped', definition, base=base)
            else:
                edges[name].append(base)

        native = definition['native_type']
        if not native:
            continue
        native = canonical(native)
        source = definition.get('source_contract')
        if source is not None and not isinstance(source['public_bases'], list):
            raise ValueError('Declared public bases must be an ordered array: '+native)
        declared = None if source is None else [canonical(base) for base in source['public_bases']]
        expected = observations.get(native) if observations is not None else declared
        if observations is not None:
            if expected is None:
                issue('public_base_observation_missing', definition)
            else:
                source_checked += 1
                if declared is not None and declared != expected:
                    issue('declared_public_bases_changed', definition, expected=expected, actual=declared)
        if expected is not None:
            for base in expected:
                if base not in natives and base not in ignored:
                    issue('native_base_unmapped', definition, base=base)
            actual = [canonical(definitions[base]['native_type']) for base in edges[name]
                      if definitions[base]['native_type']]
            expected = [base for base in expected if base not in ignored]
            if actual != expected:
                issue('direct_inheritance_mismatch', definition, expected=expected, actual=actual)

    def ancestors(name, visiting=()):
        if name in visiting:
            raise ValueError('Cyclic semantic inheritance: '+' -> '.join((*visiting, name)))
        if name in ancestry:
            return ancestry[name]
        found = {name}
        for base in edges[name]:
            found.update(ancestors(base, (*visiting, name)))
        ancestry[name] = found
        return found

    ancestry = {}
    for name in definitions:
        try:
            ancestry[name] = ancestors(name)
        except ValueError as error:
            issue('inheritance_cycle', definitions[name], message=str(error))

    def reference_targets(definition):
        rows = schemas.get(canonical(definition['native_type']), {}).get('references', [])
        observed = {row['path']: row.get('target_type') for row in rows}
        mapped = resolve_definition_bindings(definition, definitions, 'references')
        targets = {}
        for binding in mapped.values():
            reference = binding['name']
            declared_target = binding.get('contract', {}).get('target_type')
            target = observed.get(reference, declared_target)
            if target:
                target = canonical(target)
                targets[reference] = target
                if target not in natives:
                    issue('reference_target_unmapped', definition, reference=reference, target=target)
                if declared_target and canonical(declared_target) != target:
                    issue('reference_target_changed', definition, reference=reference,
                          expected=canonical(declared_target), actual=target)
        return targets

    targets = {}
    for native, definition in natives.items():
        if definition['sysml_type'] in ancestry:
            targets[native] = reference_targets(definition)

    for fixture in reference_fixtures:
        if set(fixture) != {'owner', 'reference', 'provider'}:
            raise ValueError('A reference fixture needs owner, reference and provider native names.')
        owner, provider = canonical(fixture['owner']), canonical(fixture['provider'])
        definition, concrete = natives.get(owner), natives.get(provider)
        reference = fixture['reference']
        if definition is None:
            issue('fixture_owner_unmapped', owner=owner, reference=reference)
        if concrete is None:
            issue('fixture_provider_unmapped', definition, reference=reference, provider=provider)
            continue
        if concrete['role'] != 'model' or concrete.get('constructible') is False:
            issue('fixture_provider_not_concrete', concrete, reference=reference)
        if catalog is not None and not schemas.get(provider, {}).get('is_constructible'):
            issue('fixture_provider_not_constructible', concrete, reference=reference)
        target = targets.get(owner, {}).get(reference)
        if target is None:
            issue('fixture_reference_target_unobserved', definition, reference=reference)
        elif target in natives and natives[target]['sysml_type'] not in ancestry.get(concrete['sysml_type'], set()):
            issue('fixture_provider_incompatible', definition, reference=reference,
                  provider=provider, target=target)

    inheritance_errors = {'semantic_base_unmapped', 'native_base_unmapped', 'direct_inheritance_mismatch',
                          'declared_public_bases_changed', 'public_base_observation_missing', 'inheritance_cycle'}
    independent = (observations is not None and source_checked == len(natives)
                   and not any(row['code'] in inheritance_errors for row in issues))
    return dict(schema='glue-cameo-structure-check-v1', valid=not issues, issues=issues,
                definitions_checked=len(definitions), native_definitions_checked=len(natives),
                independent_public_bases_verified=independent,
                public_base_observations_checked=source_checked,
                ignored_native_bases=ignored, required_native_types_checked=len(required),
                reference_fixtures_checked=len(reference_fixtures),
                native_initialization_performed=False, instance_exports_verified=0)
