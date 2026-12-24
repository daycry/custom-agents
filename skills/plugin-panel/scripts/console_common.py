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

def cut_reason(text):
    """Why hiding a secret would also take away something else, or None. Only redact.py knows."""
    return bundled('redact.py').motivo_de_recorte(text)

def whole(text,root=None,maximum=12000):
    """What a person sends or saves: scrubbed, never cut. Otherwise it is refused and the caller keeps the text."""
    need(type(text) is str,'invalid_text')
    clean,cut,_=bundled('redact.py').revisar(text)
    need(cut is None,'text_would_be_cut')
    clean=_tidy(clean,root)
    need(len(clean)<=maximum,'text_would_be_cut')
    return clean

def approval_view(value,root,maximum,where='la solicitud'):
    """What the person sees of a request, and why it cannot be allowed (or None).

    It is decided on the original values: once written as JSON, a line break is two characters that a hidden value can swallow.
    Too long a request discloses nothing, because a cut token could leak."""
    def written(data):return data if type(data) is str else json.dumps(data,ensure_ascii=False)
    name=where[0].upper()+where[1:]
    try:text=written(value)
    except (TypeError,ValueError,RecursionError):return '',f'{name} no se puede mostrar'
    too_long=f'{name} es demasiado larga para mostrarla entera'
    if len(text)>maximum:return f'[{too_long}; consulta la interfaz nativa.]'[:maximum],too_long
    clean,_,message=bundled('redact.py').revisar(value,where)
    clean=_tidy(written(clean),root)
    return clean[:maximum],message or (too_long if len(clean)>maximum else None)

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
