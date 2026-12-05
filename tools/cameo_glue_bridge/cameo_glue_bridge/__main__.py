"""Command-line access and detachable console for the same campaign contract."""
import argparse
import importlib.util
import json
from pathlib import Path

from .contracts import atomic_json, budget_preview, read_json
from .transport import SshClient


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    preview=sub.add_parser('budget');preview.add_argument('--trials',type=int,required=True);preview.add_argument('--modes',type=int,required=True)
    preview.add_argument('--seconds-per-case',type=float,required=True);preview.add_argument('--gpu-slots',type=int,required=True)
    # Legacy compatibility adapters are optional distribution contents. Core-only
    # installs do not advertise commands whose implementation is not installed.
    legacy = all(importlib.util.find_spec(__package__+'.'+name) is not None
                 for name in ('sampling', 'model_export', 'compiler'))
    if legacy:
        sampler=sub.add_parser('sample',help='Legacy AO adapter; requires the external study package');sampler.add_argument('--definition',type=Path,required=True);sampler.add_argument('--model',type=Path,required=True);sampler.add_argument('--output',type=Path,required=True)
        exporter=sub.add_parser('export-study',help='Legacy AO textual-study adapter');exporter.add_argument('--model',type=Path,required=True);exporter.add_argument('--output',type=Path,required=True)
        exporter.add_argument('--study-element',required=True)
    launch=sub.add_parser('launch-console');launch.add_argument('--profile',type=Path,required=True)
    launch.add_argument('--state-directory',type=Path,required=True);launch.add_argument('--session-file',type=Path,required=True)
    launch.add_argument('--session-properties',type=Path,required=True);launch.add_argument('--model',type=Path)
    launch.add_argument('--study-definition',type=Path)
    launch.add_argument('--study-element')
    if legacy:
        compiler=sub.add_parser('compile',help='Legacy AO configuration adapter');compiler.add_argument('--profile',type=Path,required=True)
        compiler.add_argument('--definition',type=Path,required=True);compiler.add_argument('--model',type=Path,required=True)
        compiler.add_argument('--output',type=Path,required=True);compiler.add_argument('--stage',action='store_true')
    generic=sub.add_parser('prepare-layout-study');generic.add_argument('--profile',type=Path,required=True)
    generic.add_argument('--study',type=Path,required=True);generic.add_argument('--output',type=Path,required=True)
    generic.add_argument('--stage',action='store_true')
    generic_sample=sub.add_parser('sample-layout-study');generic_sample.add_argument('--study',type=Path,required=True)
    generic_sample.add_argument('--output',type=Path,required=True)
    if legacy:
        configure=sub.add_parser('configure-profile',help='Legacy AO prototype profile adapter')
    generic_configure=sub.add_parser('configure-layout-profile')
    for name in ('base-profile','runtime','output'):
        generic_configure.add_argument('--'+name,type=Path,required=True)
    for name in ('remote-module-root','remote-policy','campaign-root','request-root'):
        generic_configure.add_argument('--'+name,required=True)
    if legacy:
        for name in ('model','preparation','transport-template','output'):
            configure.add_argument('--'+name,type=Path,required=True)
        for name in ('host','user','control-path','remote-module-root','remote-policy','campaign-root','request-root','worker-path'):
            configure.add_argument('--'+name,required=True)
    for name in ('connect','connection','register','submit','status','cancel','list','serve'):
        parser=sub.add_parser(name);parser.add_argument('--profile',type=Path,required=True)
        if name=='register':parser.add_argument('--campaign-file',type=Path,required=True)
        if name in ('submit','status','cancel'):parser.add_argument('--campaign',required=True)
        if name=='serve':
            parser.add_argument('--state-directory',type=Path,required=True);parser.add_argument('--session-file',type=Path,required=True);parser.add_argument('--port',type=int,default=0)
    args=p.parse_args()
    if args.command=='budget':result=budget_preview(args.trials,args.modes,args.seconds_per_case,args.gpu_slots)
    elif args.command=='sample':
        from .sampling import sample
        result=sample(read_json(args.definition),args.model);atomic_json(args.output,result,immutable=True)
    elif args.command=='export-study':
        from .model_export import export
        result=export(args.model,args.study_element);atomic_json(args.output,result,immutable=True)
    elif args.command=='launch-console':
        from .launcher import launch
        result=launch(args.profile,args.state_directory,args.session_file,args.session_properties,
                      model=args.model,element=args.study_element,study_definition=args.study_definition)
    elif args.command=='sample-layout-study':
        from .layout_sampling import sample_study
        result=sample_study(args.study);atomic_json(args.output,result,immutable=True)
    elif args.command=='prepare-layout-study':
        from .layout_campaign import prepare
        profile=read_json(args.profile);result=prepare(args.study,profile,args.output)
        if args.stage:result['stage_receipt']=SshClient(profile).stage_bundle(result['input_directory'])
    elif args.command=='compile':
        from .compiler import compile_campaign
        profile=read_json(args.profile)
        result=compile_campaign(read_json(args.definition),args.model,profile['compiler'],profile['deployment'],args.output)
        if args.stage:result['stage_receipt']=SshClient(profile).stage_bundle(result['input_directory'])
    elif args.command=='configure-profile':
        from .configure import profile_from_pilot
        arguments=vars(args).copy();arguments.pop('command')
        result=profile_from_pilot(**arguments)
    elif args.command=='configure-layout-profile':
        from .configure import layout_profile
        result=layout_profile(args.base_profile,args.runtime,remote_module_root=args.remote_module_root,
            remote_policy=args.remote_policy,campaign_root=args.campaign_root,request_root=args.request_root,output=args.output)
    else:
        profile=read_json(args.profile);client=SshClient(profile)
        if args.command=='connect':result=client.open_login_terminal()
        elif args.command=='connection':result=dict(connected=client.connected())
        elif args.command=='serve':
            from .console import Console
            Console(profile,args.state_directory,client=client).serve(args.session_file,port=args.port);return
        elif args.command=='register':result=client.invoke('register',campaign=read_json(args.campaign_file))
        else:result=client.invoke(args.command,campaign_id=getattr(args,'campaign',None))
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':main()
