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

def approval_view(value,root,maximum):
    """`(what is shown of a request, why it is not its exact text or None)`.

    Nothing here decides which differences are harmless: any of them means that the original has to be shown before allowing.
    Too long a request discloses nothing, because a cut token could leak."""
    try:text=written(value)
    except (TypeError,ValueError,RecursionError):return '','La solicitud no se puede mostrar'
    if len(text)>maximum:return '[Solicitud larga: no cabe en la vista previa]','La solicitud es m\u00e1s larga que la vista previa'
    import getpass
    redactor=bundled('redact.py')
    clean=written(redactor.redactar_valores(value))
    private=redactor.anonimizar(clean,str(root),str(Path.home()),getpass.getuser())
    shown=redactor.visible(private)
    why=[reason for changed,reason in ((clean!=text,'oculta algo que parece un secreto'),
                                       (private!=clean,'cambia un correo, un nombre de usuario o una ruta'),
                                       (shown!=private,'lleva caracteres invisibles o de control')) if changed]
    return shown,'Esto no es el texto exacto: '+' y '.join(why) if why else None

MAX_ORIGINAL=200*1024  # encoded; a whole API answer has 256 KiB
PLAIN_KEY=re.compile(r'[A-Za-z_][A-Za-z0-9_-]*')

def exact_rows(title,preview):
    """Every value of a request with the name of its field, whole, or None if it is too long. Line breaks are kept; what cannot be
    seen is written as U+XXXX by `redact.visible`. `json` tells a number or an empty list from a text that looks the same."""
    visible=bundled('redact.py').visible
    rows=[];size=0;stack=[('Solicitud',title),('' if type(preview) in (dict,list) else 'Contenido',preview)][::-1]
    while stack:
        name,value=stack.pop()
        if type(value) is dict and value:
            keys=[(name+'.' if name else '')+key if PLAIN_KEY.fullmatch(key) else name+'['+visible(json.dumps(key,ensure_ascii=False))+']' for key in value]
            stack.extend(reversed(list(zip(keys,value.values()))));continue
        if type(value) is list and value:
            stack.extend(reversed([(f'{name}[{i}]',child) for i,child in enumerate(value)]));continue
        row={'name':name or 'Contenido','text':visible(written(value)),'json':type(value) is not str}
        size+=len(encoded(row))+1;rows.append(row)
        if size>MAX_ORIGINAL or len(rows)>4000 or len(stack)>20000:return None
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
