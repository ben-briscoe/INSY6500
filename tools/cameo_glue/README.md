# Cameo / Glue configuration foundation

This external integration describes Glue components in SysML v2 and checks their
contracts against Core's native catalog. Glue Core owns configuration construction,
validation, and native XML export. These tools do not implement another composer,
XML writer, optical solver, or SysML text parser.

`library/GlueCore.sysml` contains the small reusable framework library.
`bindings/glue-core.json` pins its native contracts to Core 2026.11.1;
`bindings/schema.json` defines the versioned binding format. `PowerVerification.sysml`
and `glue-models-power-example.json` form a small non-optical test instance using
the existing Models `Power` library. They are not additional AO experiment layouts.

`GlueCore` is a separate reusable Cameo library project. Consumer projects use
that saved project and specialize its imported types. Keep the Power verification
example in a separate client project; it is not part of the GlueCore library.

The dependency direction is Core foundation, general Models components, domain
Optics components, then study compositions. Core connects Cameo to native Glue;
Models supplies common capabilities such as platforms and motion; Optics supplies
the optical component library maintained by the domain team. A new project
composes imported components and supplies its study parameters and assets for
early lifecycle trade analysis through the same generic plugins.

Keep the reusable catalogs in local Cameo projects with this dependency direction:
`GlueCore -> GlueModels -> GlueOptics -> Adaptive Optics Study`. Their package
names remain `GlueCore`, `gluemodels`, `glueoptics`, and `AdaptiveOpticsStudy`, respectively.
`GlueModels` contains the Models dependency subset used by Optics; `GlueOptics`
contains the domain catalog. `AdaptiveOpticsStudy` contains the layouts, study definitions,
views, and assets. A new optics project uses the saved component libraries and
owns its own compositions rather than importing the MCAO study.

Create and reopen these projects through **File -> Local Repository** and attach
dependencies through **File -> Use Project -> Use Local Project**. Use matching
saved dependency versions throughout the graph. **Save Project As** writes a
portable `.mdszip` copy; normal editing and dependency selection use the existing
local repository entry. The source catalogs describe this separation; finishing
the native migration and checking its exports are separate qualification steps.

## Independent Core client

Both Cameo plugins and the generic campaign console can be built and installed
without configuring the Optics product or installing Models. Their source remains
in this repository pending review of its eventual home. Core owns native
configuration generation; consumers supply additional native libraries, their
Cameo definitions/bindings, and portable study/layout resources.

The standalone build needs CMake 3.22+, Python 3 and an installed Core configuration
CLI. A JDK 17+ enables the Java mapping tests. Compiling the installable plugin JARs
also requires the real Cameo Refresh1 SDK; normal client use does not require the
SDK. For example, from the repository root:

```bash
cmake -S tools/cameo_glue -B build/cameo-core-only \
  -DGLUE_CAMEO_CORE_ROOT=/path/to/core \
  -DCMAKE_INSTALL_PREFIX=/path/to/client-install
cmake --build build/cameo-core-only
ctest --test-dir build/cameo-core-only --output-on-failure
cmake --install build/cameo-core-only
```

Add `-DGLUE_CAMEO_BUILD_PLUGINS=ON` and
`-DGLUE_CAMEO_SDK_ROOT="/path/to/Cameo Systems Modeler"` to compile both plugins.
The standalone option names are independent of the existing product-build
`GLUE_OPTICS_BUILD_CAMEO_PLUGIN` and `GLUE_OPTICS_CAMEO_ROOT` options.

The standalone install provides `glue-campaign`, `glue-cameo-audit` and
`glue-cameo-python` in `bin`, with the framework catalog and client modules under
`share/glue-cameo`. Configure the plugin with Core's `glue-config` executable and
the installed client Python wrapper. Additional component libraries and binding
manifests are explicit configuration; no Optics paths or library names are needed
for Core-only use. A consumer wrapper may supply its native dependency environment
when its libraries need one.

Campaigns use externally supplied portable study definitions, native XML templates,
parameter bindings, runtime/deployment profiles and resources. The generic
worker launches native Glue instances; it contains no optical simulator. The older
AO text-export/compiler adapter is optional and excluded from the generic install.
It remains available in the full Optics product for existing explicit workflows.

Core-only qualification applies to the current generic client and worker source.
The existing study deployment can explicitly select a frozen older worker through
`bridge_source_root`; that release retains its Optics Python runner dependency.
Updating the local client does not replace the worker deployed on the cluster.
The selected runtime and deployment profile must describe the release actually
being used.

The standalone checks include a Core-only semantic mapping, XML round trip and
native execution, plus a relocated installation check. They do not establish live
Cameo import or physics accuracy. The broader product checks below retain domain
catalog and optional Power-library coverage.

## Mapping rules

- One owned concrete part usage creates one native object. `ref part` identifies
  an existing object; it never creates another copy. Stable semantic usage IDs
  become request IDs; a reference collection retains its element order.
- `Executor.systems` owns systems. `System` and `Subsystem` own objects through
  `ObjectContainer.objects`. The mixin is an unregistered native composition
  contract and is never constructed by the factory. The semantic mapper walks
  effective owned composite parts, including arbitrarily named hardware parts;
  `objects` is not the sole permitted child feature name. Empty inherited slots
  are skipped. Unmapped owned parts are errors rather than silently dropped.
- Raw APIs are classified explicitly by the mapping, separately from constructible models; no native API registration is required. Structural
  assemblies can group components without becoming a new physical/native model;
  the manifest must declare their grouping policy explicitly.
- Attribute bindings carry canonical native input paths. The initial library uses
  `ScalarValues` numeric attributes and explicit IO-unit bindings, such as Hz, s,
  J, V, and A. The manifest, rather than a name suffix or documentation parser,
  supplies those units. Omitted optional attributes retain native defaults.
- A native required reference remains required. The explicitly documented
  `System.clock` exception is supplied by Core's clock-preparation operation when
  the usage omits an explicit clock. The integration does not change reference
  autosatisfaction rules.
- Native wiring comes from mapped `ref part` assignments. Display-port lines
  illustrate those relationships; drawing a line alone does not create a native
  reference. A new component library supplies its definitions and binding
  manifest; a new study supplies its composition, template, parameter targets,
  and resource files. Existing component combinations do not require new exporter
  or worker source code.
- Input `resource_role` explicitly identifies a calibration, prescription, or
  input file, including files stored in native string inputs. Per-instance file
  identity, digest, and portable staging path belong to the semantic instance
  snapshot/resource closure. A string resembling a filename is not sufficient.
- Some native classes remove inherited inputs. `absent_inputs` records and audits
  those removals; the example CurrentLoad explicitly removes `power`. Documented
  feature exclusions remain visible coverage limits. An abstract or partial base
  definition is never presented as a verified runnable instance.

## Contract audit

For optics libraries, select this product's `build/release/bin/glue-config` or
installed `<prefix>/bin/glue-config`. It calls the same Core-owned service with
the optics dependency environment, including CAD libraries. Core's standalone
launcher is sufficient for Core-only contracts but does not supply downstream
product dependencies. The plugin's configuration-executable setting remains
generic; in WSL mode provide the absolute product launcher path.

The shared Python module uses the standard library only:

```bash
glue-config catalog --report native-catalog.json
PYTHONPATH=tools/cameo_glue/python python3 -m glue_cameo.audit \
  --manifest tools/cameo_glue/bindings/glue-core.json \
  --catalog native-catalog.json \
  --snapshot semantic-snapshot.json --report audit.json
```

Add `--manifest` for every imported Glue-backed library and `--baseline-catalog`
to compare an upgrade with a reviewed native catalog. The command emits structured
JSON and exits nonzero for incompatible or unavailable contracts. It checks native
type identity, registered bases, constructibility, inputs, units, required members,
reference targets and collection shape. Upgrade comparisons include constructor
values, units, choices, output contracts, and member additions/removals. No command
automatically rewrites a baseline or adopts a changed default.

The runtime version comes from Core's catalog response. An explicit
`--core-contract-version` can assert a desired version, but cannot override a
different native version. Old catalogs without native version metadata remain
explicitly version-unverified even if the caller provides an assertion.

The plugin supplies a `glue-cameo-semantic-snapshot-v1` inventory containing every
transitively reachable library, its version and persistent element ID, and its
definitions with bases and feature names. Explicit non-Glue libraries are shown
as not applicable. Unmapped libraries and used unmapped definitions are reported
as gaps. Native schema absence is not interpreted as evidence of abstraction.
When no semantic snapshot is supplied, the report explicitly limits its claim to
native binding contracts.

Contract compatibility and concrete instance export are separate results. This
audit always reports zero verified instance exports. The plugin's selected
instance must also pass Core's strict `validate` and verified `export` operations.
Those operations preserve the native lifecycle boundary: configuration inspection
does not call scientific `Initialize`, `Update`, or `Execute`.

## Native contract authoring

`glue_cameo.authoring` accepts a source digest and an explicit authored type/member
mapping. It fills native constructor-schema observations and checks the resulting
candidate through the same audit engine. It does not read SysML syntax, infer
physical mappings, rewrite source models, or produce simulation XML.

```bash
PYTHONPATH=tools/cameo_glue/python python3 -m glue_cameo.authoring generate \
  --mapping tools/cameo_glue/bindings/glue-core-authored.json \
  --catalog native-catalog.json --output candidate-binding.json
PYTHONPATH=tools/cameo_glue/python python3 -m glue_cameo.authoring check \
  --mapping tools/cameo_glue/bindings/glue-core-authored.json \
  --catalog native-catalog.json --manifest candidate-binding.json
```

Use `--dependency-manifest` for imported binding libraries. The authored wrapper
format is in `bindings/authored-types-schema.json` and reuses the existing binding
schema. Unresolved types, missing schemas, source-digest mismatches and changed
authored contracts fail explicitly. Generation is a candidate for review; checking
never changes the saved manifest or approves a new default. Candidate output must
be a new file; generation refuses to replace an existing manifest.

The maintained source catalog follows the actual repositories and build targets:

- `GlueCore.sysml` covers Core's nine constructible types and its two composition/API contracts.
- `GlueOptics.sysml` defines `glueoptics`, grouping reusable definitions under `glue_optics`, `OpticsApi`,
  `Optics`, `OpticsCuda`, `glue_optics_models` and `glue_optics_wave_bridge`.
  Packages below a target follow its public source subdirectories. `OpticsApi`
  describes header-only interfaces; its native provider remains `Optics`.
- `GlueModels.sysml` defines the `gluemodels` package in its reusable local project,
  including the Models API and concrete provider chains used by Optics adapters.
  This is a declared dependency subset, not the entire Models repository; its
  native ownership remains separate from Optics and the study.
- `AdaptiveOpticsStudy.sysml` defines `AdaptiveOpticsStudy`, containing study resources, transparent assemblies,
  diagram interfaces, layouts/views, and concrete `Configurations`. Component and
  study boundary ports use the shared definitions in `glueoptics::OpticsApi`.

The Python bench construction and calibration recipes under
`src/python/optics_experiments` describe the selected two-station study layouts.
They are application helpers, not prerequisites for instantiating native optical
components and not a general calibration system. New projects supply the
calibrations and recipes appropriate to their own hardware composition.

The canonical bindings are `glue-core.json`, `glue-optics.json`,
`glue-models-api.json` and `adaptive-optics-study.json`, with corresponding authored
wrappers. `source-ownership.json` records the native header and build target for
reusable definitions. Source ownership and runtime library-load names are separate;
no native type, input name, reference path or numerical implementation is renamed.

Raw APIs and API publication values are descriptive contracts and do not require
native factory registration. Opaque field/storage values are not constructed as
hardware. Observations, API signatures, display ports and resource links remain
separate from writable native inputs. Inherited detector geometry exclusions still
prevent forbidden instance overrides after the namespace moves.

These files are generated authoring working copies until the reorganized model is
exported through Cameo's public textual service. They do not assert that the latest
native IDs, manually arranged diagrams or saved layout content have already been
captured. Native changes must move existing memberships and preserve IDs; importing
these files over existing definitions is not the migration procedure.

The plugin's **Apply library updates...** command supports guarded additions of
definitions, attributes and reference parts, alongside inheritance, typing,
namespace and used-project updates. Member additions use Cameo's native parser
and move only new members into existing definitions. Documentation updates check
the captured document ID and exact original body before editing that same document.
The preview shows current and proposed text; edits preserve existing element and
diagram IDs and use the native undo mechanism. Generate plans from a fresh
validation snapshot rather than reusing IDs from an older project copy.

The three concrete configuration fixtures retain the approved dm4/wfs500/high
settings and external calibration/nominal resources. Their deterministic bounded
seeds are for Cameo/native configuration validation, and do not replace the sealed
production configurations. Source provenance, actual Cameo selection/export,
native reload/IsSet/logger checks and numerical execution are separate gates.
The existing six-significant-digit native serialization contract is unchanged.

The Power example is a repository test fixture, not part of the normal optical
runtime manifest set. No native API inheritance graph is required by this tooling.

## Verification

```bash
./buildit -r --test '^GlueCameoContractAudit$|^GlueCameoSemanticMapping$|^GlueCameoNativeBoundary$'
```

The configured tests use the selected tptools environment and dependency public
headers for source-fingerprint checks; neighboring checkouts are not required.

The handwritten catalog fixture is explicitly synthetic and exercises controlled
drift detection. It is not physics, Cameo import, or native execution evidence.
The Foundation manifest was also checked against the newly built Core 2026.11.1
catalog. Published Refresh1 semantic API compilation, importing these text
libraries, and concrete live-model export are separate qualification steps; they
require the matching Cameo installation. No internal API or binary-project editing
is used as a substitute.

For a fresh Java mapper Power request, the bounded native boundary check is:

```bash
python3 tools/cameo_glue/test/native_power_smoke.py \
  --request /path/to/resolved-power-request.json \
  --configuration-cli /path/to/core/bin/glue-config \
  --power-library-dir /path/to/models/lib \
  --output /path/to/private-evidence
```

It retains Core's XML/reload report and an ordinary one-second Glue run, checking
source IDs, references, order, 150 V / 10 A = 1500 W and the battery's 75 J energy
floor. Each invocation uses a new evidence subdirectory. The fixture sets the
system to 10 Hz, using its implicit default clock, while its subsystem and Power
components retain their native 1 Hz defaults; those observed rates are reported explicitly. This verifies the
resolved-snapshot/native boundary, not a live Cameo session or physical battery.
