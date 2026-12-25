"""Small stdlib boundaries shared by the local console; no runtime starts here."""
from functools import lru_cache
import importlib.util
import json
from pathlib import Path
import re
import time

HERE=Path(__file__).resolve().parent
BUNDLE=HERE.parents[2]
RUNTIMES=('claude-code','codex','opencode')
ID=re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')

class ConsoleError(ValueError):
    def __init__(self,code,status=400):
        super().__init__(code);self.code=code;self.status=status

def need(condition,code='invalid_request',status=400):
    if not condition:raise ConsoleError(code,status)

def deadline_guard(deadline):
    need(time.monotonic()<deadline,'deadline_exceeded',503)

@lru_cache(maxsize=32)
def bundled(name):
    path=BUNDLE/'agent-kits/shared'/name
    spec=importlib.util.spec_from_file_location('console_shared_'+name.replace('-','_'),path)
    need(spec is not None and spec.loader is not None,'helper_unavailable',503)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

# H-34 (T-15): a sibling module is loaded once per common instance (every request used to reload
# console_transport.py and the discovery modules). build_panel.py keeps its scrubber in module
# globals, so each catalog still gets a fresh namespace.
FRESH_SIBLINGS=frozenset({'build_panel.py'})

def _load_sibling(name):
    spec=importlib.util.spec_from_file_location('console_'+name.replace('-','_'),HERE/name)
    need(spec is not None and spec.loader is not None,'helper_unavailable',503)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

@lru_cache(maxsize=32)
def _cached_sibling(name):
    return _load_sibling(name)

def sibling(name):
    return _load_sibling(name) if name in FRESH_SIBLINGS else _cached_sibling(name)

def json_load(raw):
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'duplicate_json_key')
            result[key]=value
        return result
    try:
        data=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:need(False,'invalid_json'))
        pending=[(data,0)];count=0
        while pending:
            value,depth=pending.pop();count+=1
            need(depth<=32 and count<=20000,'json_budget',413)
            if isinstance(value,dict):pending.extend((v,depth+1) for v in value.values())
            elif isinstance(value,list):pending.extend((v,depth+1) for v in value)
        return data
    except (UnicodeError,json.JSONDecodeError,RecursionError):
        raise ConsoleError('invalid_json') from None

def encoded(data):
    try:return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
    except (ValueError,UnicodeError,RecursionError):raise ConsoleError('invalid_payload') from None

def scrub(text,root=None,maximum=12000):
    need(type(text) is str,'invalid_text')
    return _tidy(bundled('redact.py').redactar(text),root)[:maximum]

def _tidy(clean,root):
    """What follows hiding secrets: no personal paths and no control characters."""
    if root is not None:
        import getpass
        clean=bundled('redact.py').anonimizar(clean,str(root),str(Path.home()),getpass.getuser())
    return ''.join(c for c in clean if c in '\n\t' or ord(c)>=32 and not 0x7f<=ord(c)<=0x9f and c not in '\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069')

def reviewed(text,root=None,maximum=12000):
    """`(scrubbed text, would it lose something else)`, in one reading. For what is saved or sent, never to approve an operation."""
    need(type(text) is str,'invalid_text')
    clean,cut,_=bundled('redact.py').revisar(text)
    clean=_tidy(clean,root)
    return clean[:maximum],cut is not None or len(clean)>maximum

def whole(text,root=None,maximum=12000):
    """What a person sends or saves: scrubbed, never cut. Otherwise it is refused and the caller keeps the text."""
    clean,cut=reviewed(text,root,maximum)
    need(not cut,'text_would_be_cut')
    return clean

def written(value):return value if type(value) is str else json.dumps(value,ensure_ascii=False)

def said(value):
    """A loose value of a request as text that cannot be mistaken for another value: a text that JSON would read as something, or an
    empty one, goes in quotes. So `1` and `"1"`, or `null` and `""`, do not look the same."""
    if type(value) is str and value:
        try:json.loads(value)
        except (ValueError,RecursionError):return value
    return json.dumps(value,ensure_ascii=False)

def approval_view(value,maximum):
    """`(what is shown of a request, why it is not its exact text or None)`.

    Nothing here decides which differences are harmless: any of them means that the original has to be shown before allowing.
    Paths, user names and addresses stay as they are: they say where the operation goes, and this text only reaches the page of the
    person who decides, while the request is pending. Too long a request discloses nothing, because a cut token could leak."""
    if value is ABSENT:return '',None
    try:text=written(value)
    except (TypeError,ValueError,RecursionError):return '','La solicitud no se puede mostrar'
    if len(text)>maximum:return TOO_LONG_TO_PREVIEW,'La solicitud es m\u00e1s larga que la vista previa'
    redactor=bundled('redact.py')
    clean=written(redactor.redactar_valores(value))
    shown=redactor.visible(clean)
    why=[reason for changed,reason in ((clean!=text,'oculta algo que parece un secreto'),
                                       (shown!=clean,'lleva caracteres invisibles o de control')) if changed]
    return shown,'Esto no es el texto exacto: '+' y '.join(why) if why else None

ABSENT=type('Absent',(),{'__repr__':lambda self:'ABSENT'})()
TOO_LONG_TO_PREVIEW='[Solicitud larga: no cabe en la vista previa]'
MAX_ORIGINAL=200*1024  # encoded; a whole API answer has 256 KiB
PLAIN_KEY=re.compile(r'[A-Za-z_][A-Za-z0-9_-]*')
FIELD=re.compile(r'[A-Za-z0-9_.:-]{1,160}')
IDENT=re.compile(r'[A-Za-z0-9_.:-]{1,200}')

# What a driver may leave out of the card, field by field: each one with the only values that make it technical. A sentence in the
# place of an identifier is not an identifier, so it counts as not shown.
def ident(value):return value is None or type(value) is int or type(value) is str and IDENT.fullmatch(value) is not None
def only(*values):return lambda value:any(type(value) is type(one) and value==one for one in values)

def at(value,path):
    for key in path:
        if type(value) is dict and type(key) is str and key in value or type(value) is list and type(key) is int and 0<=key<len(value):value=value[key]
        else:return ABSENT
    return value

def rest(value,shown,technical,path=()):
    """What is left of a native message without the paths that the card shows and without its technical fields. ABSENT if nothing is."""
    if path in shown or any(len(pattern)==len(path) and all(p in ('*',k) for p,k in zip(pattern,path)) and check(value)
                            for pattern,check in technical.items()):return ABSENT
    if type(value) not in (dict,list) or not value:return value
    kept={}
    for key,child in value.items() if type(value) is dict else enumerate(value):
        left=rest(child,shown,technical,(*path,key))
        if left is not ABSENT:kept[key]=left
    if not kept:return ABSENT
    return list(kept.values()) if type(value) is list and len(kept)==len(value) else kept   # otherwise each item keeps its number

def _own_plan(event):
    """An event without a native message is its own message."""
    native={k:v for k,v in event.items() if v is not None or k not in ('title','preview')}
    fields=native.get('fields')
    return {'native':native,'technical':{(name,):lambda _:True for name in ('type','id','choices','missing')}|{('fields','*','id'):ident},
            'title':('title',),'body':('preview',),
            'fields':[{'id':f.get('id'),'label':('fields',i,'label') if 'label' in f else 'Respuesta',
                       'options':[{'label':('fields',i,'options',j)} for j in range(len(f['options']))] if type(f.get('options',[])) is list and 'options' in f else
                                 [] if 'options' not in f else None} if type(f) is dict else None
                      for i,f in enumerate(fields)] if type(fields) is list else None}

def card(event):
    """The only place that decides what a request says: over the whole native message, never over what a driver picked from it.

    A driver gives the message, where each thing that the card paints is in it, and its closed list of technical fields. The values are
    read here, and what is read is painted: nothing counts as shown because it says little. Everything else of the message is `left`,
    and the card paints that too, so a field that nobody expected is always there.
    Returns `(title, body, left, notes, fields)`; `fields` is None if the question cannot be asked."""
    plan=event if 'native' in event else _own_plan(event)
    native,technical,shown=plan['native'],plan.get('technical',{}),set()
    def read(source):
        if type(source) is not tuple:return source
        value=at(native,source)
        if value is not ABSENT:shown.add(source)
        return value
    def notes(rows):
        result=[]
        for name,source,*instead in rows or []:
            value=read(source)
            if value is not ABSENT:result.append((name,instead[0] if instead else said(value)))
        return result
    title=read(plan.get('title','Solicitud'))
    title='Solicitud' if title is ABSENT else said(title)
    head=notes(plan.get('notes'));fields=None
    if event['type']=='question':
        wanted=plan.get('fields');fields=[]
        for field in wanted if type(wanted) is list and 0<len(wanted)<=8 else [None]:
            if type(field) is not dict or type(field['id']) is not str or not FIELD.fullmatch(field['id']) or any(f['id']==field['id'] for f in fields) \
               or type(field.get('options')) is not list or len(field['options'])>20:fields=None;break
            label=read(field['label']);options=[]
            for option in field['options']:
                text=read(option['label']);send=text;about=notes(option.get('notes'))
                if 'send' in option:   # what goes back is the label itself, or it is painted
                    send=at(native,option['send']);shown.add(option['send'])
                    if type(send) is not str or send!=text:about.insert(0,('Valor que se env\u00eda',said(send)))
                options.append({'label':text,'send':send,'notes':about})
            if type(label) is not str or any(type(o['label']) is not str for o in options):fields=None;break
            multi=at(native,field['multi']) if 'multi' in field else ABSENT
            if type(multi) is bool and (options or not multi):shown.add(field['multi'])
            fields.append({'id':field['id'],'label':label,'multi':multi is True and bool(options),'notes':notes(field.get('notes')),'options':options})
    body=ABSENT
    if 'body' in plan:
        body=rest(at(native,plan['body']),shown,technical,plan['body'])
        shown.add(plan['body'])
    return title,body,rest(native,shown,technical),head,fields

def field_ids(names):
    """The public id of each field: its own name if it can be one, or a number of its own. The driver undoes it with the same list."""
    result=[]
    for number,name in enumerate(names):
        key=name if FIELD.fullmatch(name) else f'campo-{number}'
        while key in result or key!=name and key in names:key+='-'
        result.append(key)
    return result

def exact_rows(title,preview,left=ABSENT,notes=()):
    """Every value of a request with the name of its field, whole, or None if it is too long. Line breaks are kept; what cannot be
    seen is written as U+XXXX by `redact.visible`. `json` tells a number or an empty list from a text that looks the same.

    A name is written once per value below it, so the names are counted before they are written."""
    visible=bundled('redact.py').visible
    rows=[];size=waiting=0
    stack=[('Solicitud',title),*notes,*([] if preview is ABSENT else [('' if type(preview) in (dict,list) else 'Contenido',preview)]),
           *([] if left is ABSENT else [('' if type(left) in (dict,list) else 'Contenido',left)])][::-1]
    while stack:
        name,value=stack.pop();waiting-=len(name)
        if type(value) in (dict,list) and value:
            extra=len(value)*(len(name)+1)+(sum(len(k) if type(k) is str else 3 for k in value) if type(value) is dict else 0)
            if size+waiting+extra>MAX_ORIGINAL or len(stack)+len(value)>20000:return None
            if type(value) is dict:
                named=[((name+'.' if name else '')+key if PLAIN_KEY.fullmatch(key) else name+'['+visible(json.dumps(key,ensure_ascii=False))+']')
                       if type(key) is str else f'{name}[{key}]' for key in value]
                children=list(zip(named,value.values()))
            else:children=[(f'{name}[{i}]',child) for i,child in enumerate(value)]
            waiting+=sum(len(child[0]) for child in children);stack.extend(reversed(children));continue
        row={'name':name or 'Contenido','text':visible(written(value)),'json':type(value) is not str}
        size+=len(encoded(row))+1;rows.append(row)
        if size>MAX_ORIGINAL or len(rows)>4000:return None
    return rows

class Waiting(dict):
    """Requests that a driver is waiting on, by public id. Each one gets an id that was never used before in the session, so an
    answer to a request cannot reach another one that reuses its native id."""
    def __init__(self):super().__init__();self.public={};self.names={};self.used=set()
    def admit(self,native,item):
        """`(public id, public id of the request it replaces or None)`."""
        before=self.public.get(native);replaced=before if before in self else None
        self.retire(native)
        public,number=native,1
        while public in self.used:number+=1;public=f'{native}~{number}'
        self.used.add(public);self.public[native]=public;self.names[public]=native;self[public]=item
        return public,replaced
    def native(self,public):return self.names.get(public,public)
    def retire(self,native):
        public=self.public.pop(native,native);self.pop(public,None);return public

def safe_root(raw):
    import stat
    need(type(raw) is str and 0<len(raw)<=2048 and not raw.startswith(('\\\\','//')),'invalid_project')
    root=Path(raw)
    need(root.is_absolute() and root.parent!=root,'invalid_project')
    reader=bundled('local-read.py')
    try:
        for part in [*reversed(root.parents),root]:
            info=part.lstat()
            need(stat.S_ISDIR(info.st_mode) and not reader._redirected(info),'unsafe_project')
        return root.resolve(strict=True)
    except OSError:raise ConsoleError('project_unavailable') from None


def same_root(native,root):
    """Accept the native Windows extended drive spelling, never UNC/device paths."""
    import os
    if type(native) is not str:return False
    prefix=chr(92)*2+'?'+chr(92)
    if os.name=='nt' and native.startswith(prefix):
        native=native[len(prefix):]
        if re.match(r'^[A-Za-z]:[\\/]',native) is None:return False
    if native.startswith((chr(92)*2,'//')):return False
    try:
        candidate=safe_root(native)
        return os.path.samefile(candidate,safe_root(str(root)))
    except (OSError,ValueError):return False
