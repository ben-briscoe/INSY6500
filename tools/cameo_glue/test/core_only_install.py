"""Qualify relocated generic clients without an Optics/Models installation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def command(arguments, cwd, *, environment=None):
    result = subprocess.run(list(map(str, arguments)), cwd=cwd, env=environment,
                            text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('build-dir', 'core-cli', 'cmake', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--bindir', type=Path, default=Path('bin'))
    parser.add_argument('--datadir', type=Path, default=Path('share/glue-cameo'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    temporary = args.output/'staging'
    relocated = args.output/'relocated client'
    for owned in (temporary, relocated):
        if owned.exists():
            shutil.rmtree(owned)
    command([args.cmake, '--install', args.build_dir, '--prefix', temporary], args.output)
    temporary.rename(relocated)
    data = relocated/args.datadir
    forbidden = ('GlueOptics.sysml', 'GlueModels.sysml', 'AdaptiveOpticsStudy.sysml',
                 'glue-optics.json', 'adaptive-optics-study.json', 'compiler.py', 'model_export.py', 'sampling.py')
    assert not [path for path in data.rglob('*') if path.name in forbidden]
    env = os.environ.copy()
    for key in ('PYTHONPATH', 'PYTHONHOME', 'LD_LIBRARY_PATH', 'GLUE_PLUGINS_DIR', 'GLUE_MODELS_LIBRARY_DIR'):
        env.pop(key, None)
    # Blocking imports proves independence even if another checkout is present.
    check = """import importlib.abc,sys
class Block(importlib.abc.MetaPathFinder):
 def find_spec(self,name,path=None,target=None):
  if name.split('.')[0] in {'optics_experiments','postproc','numpy','scipy'}:
   raise ImportError('Domain package unavailable: '+name)
sys.meta_path.insert(0,Block())
import cameo_glue_bridge.console,cameo_glue_bridge.layout_campaign,cameo_glue_bridge.layout_worker
import glue_cameo.audit,glue_cameo.authoring,glue_cameo.native_snapshot
print('generic imports passed')
"""
    suffix = '.cmd' if os.name == 'nt' else ''
    def launcher(name, *arguments):
        value = [relocated/args.bindir/(name+suffix), *arguments]
        return ['cmd.exe', '/d', '/c', *value] if os.name == 'nt' else value
    command(launcher('glue-cameo-python', '-c', check), args.output, environment=env)
    help_text = command(launcher('glue-campaign', '--help'), args.output, environment=env)
    assert 'prepare-layout-study' in help_text
    command([sys.executable, data/'cameo_glue/check_installed.py',
             '--core-cli', args.core_cli, '--output', args.output/'native-audit'], args.output, environment=env)
    report = dict(valid=True, relocated=True, core_only_catalog=True,
                  blocked_domain_imports=True, source_checkout_required=False,
                  linked_cpp_libraries=False, live_cameo_verified=False, slurm_submitted=False)
    (args.output/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
