# Glue configuration plugin

This companion adds **Generate Glue XML** for a selected concrete SysML v2
instance and **Validate Libraries for Glue Export** for reachable libraries.
It uses the documented Cameo 2026x Refresh1 semantic API directly. The native
`glue-config` service constructs and validates Glue objects and writes XML;
the Java plugin contains no native graph builder or XML serializer. Existing
campaign and SSH tooling is unchanged.

The reusable model namespace and binding library are `GlueCore`. The plugin's
implementation class, installation ID, JAR and settings filename retain their
historical names; they are separate from the model namespace.

For optics models, configure the executable as the product's build or installed
`bin/glue-config`, which delegates to Core with the product dependency paths.
WSL mode requires its absolute Linux path. The default command name remains
`glue-config`; no particular downstream product is hardcoded into the plugin.

The plugin compiles against the real Cameo2026x Refresh1 SDK and its matching
bundled SysML v2 API. Host loading and read-only library capture have been
verified. Actual selected-instance exports and live library-update transactions
remain separate checks; SDK compilation and framework-free tests do not establish them.

## Build and test

Use JDK 17 or newer. `--jdk` selects its home; otherwise the helper uses
`JAVA_HOME` and then `javac` on `PATH`.

```bash
python3 tools/cameo_glue/java/build_plugin.py --pure-tests --jdk /path/to/jdk
python3 tools/cameo_glue/java/build_plugin.py --cameo-root /path/to/2026xRefresh1 --jdk /path/to/jdk
```

`--output /path/to/evidence` is optional. Every invocation creates a new
subdirectory, retaining earlier logs and receipts. SDK builds scan only the
selected installation's `lib` and `plugins` jars and reject installations lacking
the required documented semantic classes. Compilation uses the real SDK, with
no generated substitutes, private reflection or vendor jars in the distribution.
Successful SDK builds produce the `org.radiance.glue.foundation` plugin folder.
Use `--distribution-output /path/to/staging` for a stable install-only location:
it contains `org.radiance.glue.foundation/plugin.xml` and `glue-foundation.jar`.
Compiler classes, logs, receipts and vendor jars remain outside that folder.
Install it only after the SDK compile gate; then separately verify both actions
in the supported Cameo host.

The product's `GLUE_OPTICS_BUILD_CAMEO_PLUGIN` option builds both this configuration
plugin and the separate campaign-menu plugin. Building `glue_cameo_plugin` also
builds `glue_cameo_campaign_plugin`. The campaign artifact is installed under
`share/glue-optics/tools/cameo_glue_bridge/plugin`; its menu and deployment
instructions are in the [study application README](../../../applications/adaptive_optics_study/README.md).

On Windows, an existing plugin installation can be updated with
`install_plugin.py` using Python 3.12 or newer. Supply the staged two-file plugin
folder, Cameo installation root, and both SHA-256 hashes from the successful
build. The default performs a read-only check; `--install` uses native Windows
UAC when elevation is needed. Close Cameo first. The helper updates only the
existing JAR and plugin descriptor and has no additional Python dependencies.

## Code boundaries

- `Bindings`, `SemanticSnapshot` and `RequestMapper` apply explicit versioned
  binding metadata to a semantic snapshot. They do not read model documentation
  as configuration or parse SysML text. Raw APIs have explicit mapping roles;
  no native API registry or C++ inheritance compatibility walk is used.
- `sdk/` contains the direct vendor API adapter and menu actions.
- `ExternalInputResources` resolves metadata-declared JSON calibration links
  into the detached Core request before XML generation. Resource usages retain
  only their URI, SHA-256, target-model reference and native input-name list;
  the numeric tables remain in files. Relative URIs resolve from the chosen
  XML directory. Missing files/fields, changed hashes, ambiguous targets,
  duplicate assignments and conflicting authored values stop the export.
  Binding metadata can require selected array inputs to be nonempty. The
  resolver never assigns the loaded values to Cameo. Catalog-only validation
  checks the resource contract without loading calibration files.
- Configuration capture runs read-only model traversal in a background worker.
  Refresh1 explicitly documents [thread-safe SysML v2 reads](https://docs.nomagic.com/DEVG/2026x-refresh1/sysml-v2-303989216.html).
  Selection, presentation IDs, project-state checks, dialogs and model writes
  stay on Swing's event thread. A modal progress window prevents UI edits;
  saved/unsaved state and attachment revisions are checked after capture and
  before publishing XML. Output is validated in a temporary file beside its
  destination, preserving relative paths and the previous file on failure.
- Package reorganization moves existing owning memberships into source-aligned
  packages. The plan pins the saved project revision and existing element IDs;
  values, reference targets and diagram arrangements must remain unchanged.
  Validation reports include the public package/import inventory needed to
  prepare those plans. No existing model root is replaced or reimported.
- **Apply library updates** previews an explicit, ID-pinned update plan before
  changing existing definition bases, abstract flags, or owned reference types.
  It uses one undoable public-API command, preserves existing elements and
  diagrams, and rejects stale targets. It never reimports or replaces an existing root package.
  A catalog-addition plan uses Cameo's native textual importer for a new temporary
  package, then moves only the new declarations into their existing target
  packages. That import/move/undo path requires a live scratch-project check
  before use on a maintained study.
- Instance-configuration plans update explicitly identified usages, values and
  ordered references through the public SDK. They can add typed usages and
  remove explicitly guarded, unreferenced leaf usages. Plans pin the saved
  project and old values; existing diagrams and unrelated elements are checked
  before and after the undoable operation. Normal validation captures a
  read-only instance inventory, including file-value expression references, so
  a file-resource binding can be preserved rather than replaced by a literal.
  Large numeric sequences use balanced expression trees. Integer values outside
  the SDK's 32-bit literal range are rejected rather than rounded.
  Older imported sequences can still have deeply nested expression trees;
  Cameo recursively disposes those trees when replacing their values. Diagnose
  a native stack overflow before retrying; a temporary per-launch Java stack
  increase can accommodate that legacy cleanup without changing the plugin.
  Large edits also trigger native indexing after the transaction closes, so
  an unresponsive window alone does not establish that the update is stuck.
  Explicit endpoint edits can keep existing FeatureChaining relationships in
  sync with those values, including references to newly added usages. Obsolete
  BindingConnectorAsUsage relationships can be removed using exact membership,
  owner and endpoint guards. Both actions run in the same transaction before
  unreferenced leaf usages are removed.
- `RuntimeSettings` and `RuntimeLaunch` run the configured local or WSL
  `glue-config` executable and the shared `glue_cameo.audit` Python module using
  argument lists. They never start SSH or accept credentials.
- `Json` reads and writes the request/manifest/report JSON boundary.
- `SemanticRequestTest` and `RuntimeLaunchTest` exercise the framework-free
  contracts, request mapping, paths and process boundary.

Library capture distinguishes language-standard libraries and Cameo's standard
system-profile projects using the public SDK ownership markers. Unknown user
libraries remain unmapped errors. Explicit `display-interface` bindings describe
diagram connections without creating native C++ components; they are not
executable parts and are omitted from native child expansion.

Settings are stored in `~/.glue/cameo-foundation.properties`. Configure a native
export executable, the audit module's Python, binding manifests, library paths,
working directory and expected Core contract version. In WSL mode, select the
distribution and absolute executable paths inside it. Local Windows paths and
matching WSL UNC paths are converted; a different distribution is rejected.
For `export`, library paths belong in the composition request. For `catalog`,
the launcher passes them as the native CLI's explicit library flags.
Export uses Core's `--simple` writer so omitted inputs remain unset after reload.
The native round-trip check remains enabled; configurations whose logger state
cannot survive that writer are rejected. This checks configuration, without
initializing models. The save chooser adds `.xml` when needed, and the resizable
result dialog shows the chosen local path and scrollable report details.
The working directory stores diagnostics; it can be outside the project folders.
Relative simulation assets resolve from the chosen XML's directory.

Bindings name the actual SysML/native features and IO units. An omitted optional
attribute retains the native default. Literal quantities use their explicit
binding units; unresolved expressions, unsupported quantity representations,
ambiguous types or reference targets are errors, not guessed values. Declared
asset roles must be used for resource handling; filenames alone do not establish
that an ordinary string input is a portable resource.
When a native subclass removes an inherited input, its binding retains that
feature as forbidden for instance assignments. Definition-owned defaults and
derived observations remain visible without becoming exported inputs. An
explicit instance override, or any supplied snapshot value without a native
input binding, is rejected rather than discarded.
The same rule applies to excluded references, including owned reference-value
expressions and reference subsettings; unknown supplied reference names reject.
Owned physical/runtime parts must resolve to one occurrence. Declare separate
instances for a collection; unresolved or bulk multiplicities such as `Lens[3]`
are rejected rather than silently exported as one lens. Ordered reference
collections are supported independently of this construction limit.

## Public API references

- [Root namespaces and reachable project roots](https://jdocs.nomagic.com/2026xRefresh1/com/dassault_systemes/modeler/kerml/model/RootNamespaces.html)
- [Features and redefinitions](https://jdocs.nomagic.com/2026xRefresh1/com/dassault_systemes/modeler/kerml/model/Features.html)
- [Feature values](https://jdocs.nomagic.com/2026xRefresh1/com/dassault_systemes/modeler/kerml/model/FeatureValues.html)
- [KerML element identities](https://jdocs.nomagic.com/2026xRefresh1/com/dassault_systemes/modeler/kerml/model/kerml/Element.html)
- [SysML part usages](https://jdocs.nomagic.com/2026xRefresh1/com/dassault_systemes/modeler/sysml/model/sysml/PartUsage.html)
- [Standard library classification](https://jdocs.nomagic.com/2026xRefresh1/com/dassault_systemes/modeler/kerml/model/kerml/LibraryPackage.html)

Native validation, round-trip configuration verification, scientific checks and
live Cameo extraction are separate evidence. A successful library audit does not
claim that every abstract definition is a tested executable instance.

The SDK-free `SemanticRequestTest` can also write the small Power fixture through
the real binding manifests and request mapper:

```text
SemanticRequestTest --write-power-request request.json --bindings-directory /path/to/cameo_glue/bindings
```

Run that class using the pure build's classes/test-classes classpath. Its request
explicitly labels the snapshot as a fixture; it is not evidence of live Cameo extraction.
The builder's `--write-power-request /path/to/request.json` option performs that
step after its tests and records the fixture hash in the build receipt.
