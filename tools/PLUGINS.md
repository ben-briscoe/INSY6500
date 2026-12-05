# Cameo plugin source

These two source trees preserve their layout from the Glue Optics project:

- `cameo_glue`: **Glue Configuration**, including all Java SDK adapters, public semantic mapping, XML-export client, library updater, bindings, catalog authoring sources, tests and CMake packaging.
- `cameo_glue_bridge`: **Glue Studies**, including its Java menu, Python campaign console, browser assets, SSH/session handling, resource preparation, workers, Slurm supervision and tests.

The saved native Cameo projects listed in the repository README are the presentation artifacts. The `.sysml` files under `cameo_glue/library` are the corresponding maintained source/catalog material used by the tooling and its tests; they are not additional native project installations.

## Build

Both plugins are Java applications; they do not link against the C++ simulation libraries. Building installable JARs requires **JDK 17 or newer** and the matching **Cameo 2026x Refresh1 SDK**. The SDK, proprietary Glue runtime and compiled plugin JARs are not bundled here. Core's `glue-config` service performs native construction, validation and XML writing; running an optical simulation also requires the separately built Glue Optics libraries.

SDK-independent Java checks, from the repository root:

```bash
python tools/cameo_glue/java/build_plugin.py --pure-tests \
  --jdk /path/to/jdk --output /tmp/glue-configuration-checks
python tools/cameo_glue_bridge/java/build_plugin.py --pure-tests \
  --jdk /path/to/jdk --output /tmp/glue-studies-checks
```

For installable plugins, replace `--pure-tests` with `--cameo-root /path/to/Cameo` and add `--distribution-output /path/to/staging`. Both helpers produce the plugin descriptor and JAR without copying vendor libraries. See [configuration build instructions](cameo_glue/java/README.md) and the [standalone Core client instructions](cameo_glue/README.md#independent-core-client). The standalone CMake entry is `tools/cameo_glue/CMakeLists.txt`; it also packages the sibling campaign client.

## Python client and dependencies

The current generic configuration/campaign tools use the Python standard library. Run their source with both package roots on `PYTHONPATH`:

```bash
export PYTHONPATH="$PWD/tools/cameo_glue/python:$PWD/tools/cameo_glue_bridge"
python -m cameo_glue_bridge --help
python -m glue_cameo.audit --help
```

The optional legacy AO-specific `compiler.py`, `model_export.py` and `sampling.py` adapters are retained as source. Their older workflow additionally needs the external `optics_experiments` package from Glue Optics, its scientific Python dependencies and its native runtime; the current generic portable-layout workflow does not use that compiler. Full optical catalog/source-ownership regressions likewise require the Glue Optics source and installed Core/Models dependencies. No duplicate C++ simulator is included in this course repository.

Cluster addresses, account details, deployment profiles, runtime releases and credentials are supplied by each installation. Credentials are entered through the local SSH/login flow; none are distributed with these source files. Building or opening the dashboard does not submit cluster work.
