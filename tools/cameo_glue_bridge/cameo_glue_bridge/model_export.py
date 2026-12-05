"""Read the declared AO study literals from an exported SysML text snapshot.

This is deliberately not a SysML interpreter, validator or substitute for live
model queries. Expressions/inheritance that require evaluation are rejected.
The installed Cameo tool (or official reference validator) validates the model.
"""
import hashlib
import json
from decimal import Decimal
from pathlib import Path
import re


def without_comments(text):
    result=[];i=0;quoted=None;escaped=False
    while i<len(text):
        c=text[i]
        if quoted:
            result.append(c)
            if escaped:escaped=False
            elif c=='\\':escaped=True
            elif c==quoted:quoted=None
        elif c in ('"',"'"):quoted=c;result.append(c)
        elif text[i:i+2]=='//':
            end=text.find('\n',i+2)
            if end<0:break
            result.extend(' '*(end-i));i=end-1
        elif text[i:i+2]=='/*':
            end=text.find('*/',i+2)
            if end<0:raise ValueError('Unclosed SysML comment')
            result.extend('\n' if x=='\n' else ' ' for x in text[i:end+2]);i=end+1
        else:result.append(c)
        i+=1
    if quoted:raise ValueError('Unclosed SysML string')
    return ''.join(result)


def body(text,declaration):
    matches=list(re.finditer(declaration+r'\s*\{',text))
    if len(matches)!=1:raise ValueError('Expected one AO model declaration: '+declaration)
    start=matches[0].end();depth=1;quoted=False;escaped=False
    for i in range(start,len(text)):
        c=text[i]
        if quoted:
            if escaped:escaped=False
            elif c=='\\':escaped=True
            elif c=='"':quoted=False
        elif c=='"':quoted=True
        elif c=='{':depth+=1
        elif c=='}':
            depth-=1
            if depth==0:return text[start:i]
    raise ValueError('Unclosed AO model declaration')


def literal(text,name):
    values=re.findall(r'^\s*:>>\s+'+re.escape(name)+r'\s*=\s*([^;]+);',text,re.M)
    if len(values)!=1:raise ValueError('Expected one explicitly assigned study literal: '+name)
    value=values[0].strip()
    if value.startswith('(') and value.endswith(')'):value='['+value[1:-1]+']'
    try:return json.loads(value,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('Nonfinite literal')))
    except (ValueError,json.JSONDecodeError)as error:
        raise ValueError('Study value must be an explicit supported literal, not an unevaluated expression: '+name)from error


def study_name(element):
    match=re.fullmatch(r'AOStudy::AOExperiments::([A-Za-z_][A-Za-z_0-9]*)',element)
    if not match: raise ValueError('Expected an explicit AOStudy::AOExperiments study element')
    return match[1]


CANONICALIZATION_VERSION='sysml-ao-tokens-v2'
PRESENTATION_CANONICALIZATION_VERSION='sysml-ao-tokens-v3'


def without_presentation(text):
    """Exclude narrowly supported view declarations, never optical members.

    This is a lexical admission guard, not a SysML parser. Cameo/reference
    validation remains separate. View bodies may expose/import existing model
    elements, select renderers, filter their display, or contain nested views.
    Physical declarations, bindings, arbitrary attributes and unsupported view
    customizations fail explicitly instead of being silently discarded.
    """
    name=r"(?:[A-Za-z_][A-Za-z_0-9]*|'(?:\\.|[^'\\])*')"
    path=name+r'(?:::(?:'+name+r'|\*{1,2}))*'
    token_pattern=r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[A-Za-z_][A-Za-z_0-9]*|[^\s]'''
    matches=list(re.finditer(token_pattern,text));tokens=[m.group()for m in matches]
    prefixes={'private','public','protected','abstract','ref'}
    forbidden={'part','attribute','item','port','action','bind','connect','constraint','requirement','analysis','calc','perform','assign'}
    spans=[];view_spans=[]

    def start(index):
        while index and tokens[index-1]in prefixes:index-=1
        return matches[index].start()

    def statement(index):
        j=index
        while j<len(tokens)and tokens[j]not in (';','{','}'):
            j+=1
        if j==len(tokens)or tokens[j]!=';':
            raise ValueError('Unsupported or unterminated presentation directive')
        return j

    def qualified(values):return re.fullmatch(path,''.join(values))is not None

    def view(index):
        j=index+1
        while j<len(tokens)and tokens[j]not in (';','{','}'):
            if tokens[j]in forbidden or tokens[j]=='=':
                raise ValueError('Unsupported view declaration in architecture normalization')
            j+=1
        if j==len(tokens)or tokens[j]=='}':raise ValueError('Unterminated view declaration')
        if tokens[j]==';':return j
        j+=1
        while j<len(tokens)and tokens[j]!='}':
            k=j
            while k<len(tokens)and tokens[k]in prefixes:k+=1
            if k==len(tokens):raise ValueError('Unterminated view body')
            kind=tokens[k]
            if kind=='doc':j=k+1;continue
            if kind=='view':j=view(k)+1;continue
            if kind not in ('expose','import','render','rendering','filter'):
                raise ValueError('Unsupported view member in architecture normalization: '+kind)
            end=statement(k);values=tokens[k+1:end]
            if kind in ('expose','import')and not qualified(values):
                raise ValueError('Unsupported presentation import or exposition')
            if any(v in forbidden for v in values):
                raise ValueError('Physical member found inside a presentation directive')
            if kind=='render'and (not values or values[0]!='rendering')and not qualified(values):
                raise ValueError('Unsupported renderer reference')
            if not values:raise ValueError('Empty presentation directive')
            j=end+1
        if j==len(tokens):raise ValueError('Unterminated view body')
        return j

    i=0
    while i<len(tokens):
        if tokens[i]=='view':
            end=view(i);span=(start(i),matches[end].end())
            spans.append(span);view_spans.append(span);i=end+1
        else:i+=1
    if not view_spans:return text
    # The installed vendor's presentation namespace can be imported alongside
    # its views. Other imports remain part of the physical fingerprint.
    for i,token in enumerate(tokens):
        if token!='import'or any(a<=matches[i].start()<b for a,b in view_spans):continue
        end=statement(i);values=tokens[i+1:end]
        if values and values[0]=='DS_Views'and qualified(values):
            spans.append((start(i),matches[end].end()))

    def blank():
        result=list(text)
        for a,b in spans:
            result[a:b]=['\n'if c=='\n'else' 'for c in text[a:b]]
        return ''.join(result)

    # A newly added package containing only admitted presentation elements is
    # equally nonphysical. Mixed packages retain every remaining physical token.
    braces={};stack=[]
    for i,token in enumerate(tokens):
        if token=='{':stack.append(i)
        elif token=='}':
            if not stack:raise ValueError('Unbalanced presentation scope')
            braces[stack.pop()]=i
    if stack:raise ValueError('Unbalanced presentation scope')
    for i in reversed(range(len(tokens))):
        if tokens[i]!='package':continue
        j=i+1
        while j<len(tokens)and tokens[j]not in ('{',';','}'):j+=1
        if j not in braces:continue
        end=braces[j];a,b=matches[j].end(),matches[end].start()
        if not any(a<=left<right<=b for left,right in view_spans):continue
        if all(x=='doc'for x in blank()[a:b].split()):
            spans.append((start(i),matches[end].end()))
    return blank()


def numeric_token(value):
    """An exact decimal identity, independent of exponent/trailing-zero spelling."""
    number=Decimal(value)
    sign,digits,exponent=number.as_tuple()
    digits=list(digits)
    if not any(digits):return 'number:0'
    while digits[-1]==0:
        digits.pop();exponent+=1
    return 'number:'+('-'if sign else '')+''.join(map(str,digits))+'e'+str(exponent)


def architecture_tokens(text,version):
    if version=='sysml-ao-tokens-v1':
        return re.findall(r'"(?:\\.|[^"\\])*"|[A-Za-z_][A-Za-z_0-9]*|[0-9]+(?:\.[0-9]+)?|[^\s]',text)
    if version not in (CANONICALIZATION_VERSION,PRESENTATION_CANONICALIZATION_VERSION):
        raise ValueError('Unsupported architecture canonicalization version')
    if version==PRESENTATION_CANONICALIZATION_VERSION:text=without_presentation(text)
    # This integration recognizes the standard ISQ alias only when it is in
    # scope through the model's explicit standard import, without a local
    # declaration that could shadow either standard type. Strings, member
    # names and custom qualified types are never rewritten.
    shadowed=bool(re.search(r'\b(?:attribute|part|item|port|action|analysis|alias)(?:\s+def)?\s+(?:TimeValue|DurationValue)\b',text))
    number=r'[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?'
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|[A-Za-z_][A-Za-z_0-9]*|'+number+r'|[^\s]',text)
    result=[];scopes=[dict(isq=False,bench=False)];skip=0
    for index,token in enumerate(tokens):
        if skip:
            skip-=1;continue
        if token=='{':scopes.append(dict(scopes[-1]))
        elif token=='}':
            if len(scopes)==1:raise ValueError('Unbalanced architecture scope')
            scopes.pop()
        elif token=='import' and tokens[index+1:index+6]==['ISQ',':',':','*',';']:
            scopes[-1]['isq']=True
        elif token=='import' and tokens[index+1:index+6]==['AOBench',':',':','*',';']:
            scopes[-1]['bench']=True
        if re.fullmatch(number,token):token=numeric_token(token)
        elif (scopes[-1]['isq'] and not shadowed and token in ('TimeValue','DurationValue')
              and index>0 and tokens[index-1]==':'
              and (index<2 or tokens[index-2]!=':')):
            token='standard-type:ISQBase::DurationValue'
        elif tokens[max(0,index-3):index]==['bind','testbed','=']:
            if token=='AOBench'and tokens[index+1:index+5]==[':',':','pilotBench',';']:
                token='physical-reference:AOStudy::AOBench::pilotBench';skip=3
            elif token=='pilotBench'and scopes[-1]['bench']and tokens[index+1:index+2]==[';']:
                token='physical-reference:AOStudy::AOBench::pilotBench'
        result.append(token)
    return result


def architecture_identity(path,version=CANONICALIZATION_VERSION):
    """Bind the native adapter to all architecture tokens outside study values.

    This refuses unimplemented hardware edits rather than silently ignoring
    them. Study literal changes remain the caller's declared experiment input.
    """
    from .contracts import identity
    text=without_comments(Path(path).read_text())
    declarations=list(re.finditer(r'part\s+([A-Za-z_][A-Za-z_0-9]*)\s*:\s*ExperimentStudy\s*\{',text))
    for match in reversed(declarations):
        interior=body(text,r'part\s+'+re.escape(match[1])+r'\s*:\s*ExperimentStudy')
        kept=''
        if version in (CANONICALIZATION_VERSION,PRESENTATION_CANONICALIZATION_VERSION):
            # Retain the testbed binding, target paths/units and every study
            # declaration. Only supported experiment values may vary. A new
            # model cannot silently redirect this adapter to another bench.
            variable='samplingMethod|samplingSeed|sampleCount|realizationsPerSample|correctionModes|modelSchemaVersion|primaryMetrics|minimum|maximum|scale'
            kept=re.sub(r'(^\s*:>>\s+(?:'+variable+r')\s*=\s*)[^;]+;',r'\1"experiment-value";',interior,flags=re.M)
        start=match.end(); text=text[:start]+text[start:].replace(interior,kept,1)
    return identity(architecture_tokens(text,version))


def export(path,element='AOStudy::AOExperiments::mainStudy'):
    wire=Path(path).read_bytes()
    if len(wire)>8*1024*1024:raise ValueError('Model snapshot exceeds8MiB')
    text=without_comments(wire.decode('utf-8'))
    namespace=body(text,r'package\s+AOStudy')
    namespace=body(namespace,r'package\s+AOExperiments')
    main=body(namespace,r'part\s+'+re.escape(study_name(element))+r'\s*:\s*ExperimentStudy')
    study={name:literal(main,name)for name in ('samplingMethod','samplingSeed','sampleCount','realizationsPerSample',
        'correctionModes','modelSchemaVersion','primaryMetrics')}
    study['parameterRanges']=[]
    for name in ('friedParameterRange','profileCenterRange','profileWidthRange','advectionSpeedRange','controllerGainRange','commandDelayRange'):
        parameter=body(main,r'attribute\s+:>>\s+'+name)
        study['parameterRanges'].append({field:literal(parameter,field)for field in ('parameterName','targetPath','unit','minimum','maximum','scale')})
    return dict(schema='cameo-ao-study-definition-v1',model=dict(element=element,source_sha256=hashlib.sha256(wire).hexdigest()),study=study)
