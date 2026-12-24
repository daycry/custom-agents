"""Console use cases composed from canonical local readers and native sessions."""
from collections import OrderedDict
import hashlib
import importlib.util
from pathlib import Path
import re
import sys
import threading
import time

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

_spec=importlib.util.spec_from_file_location('console_service_common',Path(__file__).with_name('console_common.py'))
C=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(C)
STATE=C.sibling('console_state.py')
SESSIONS=C.sibling('console_sessions.py')
DATA=C.sibling('panel_data.py')
SNAPSHOTS=C.sibling('console_snapshots.py')

class LedgerCache:
    """T-08 (hallazgo 15): plan and task answers already scrubbed, keyed by (workspace, plan, task) and validated by
    the ledger signature (`panel_data.firma_ledger`: mtime, size and a content hash, so an atomic rename that keeps
    size and mtime still invalidates). Bounded by entries and bytes (LRU); an answer larger than the byte budget is
    not stored. It holds only public values: never paths, raw ledger text or unredacted content. Callers must treat
    a returned value as read-only."""
    def __init__(self,max_entries=128,max_bytes=4*1024*1024,max_age=None):
        self.max_entries,self.max_bytes=max_entries,max_bytes
        self.max_age=DATA.CACHE_MAX_AGE if max_age is None else max_age   # keeps `observed_at` honest
        self._rows=OrderedDict();self.bytes=0;self._lock=threading.Lock()
    def __len__(self):
        with self._lock:return len(self._rows)
    def get(self,key,firma):
        with self._lock:
            row=self._rows.get(key)
            if row is None:return None
            if row[0]!=firma or time.monotonic()-row[1]>=self.max_age:
                self._drop(key);return None
            self._rows.move_to_end(key);return row[2]
    def put(self,key,firma,value):
        size=len(C.encoded(value))
        with self._lock:
            self._drop(key)
            if size>self.max_bytes:return
            self._rows[key]=(firma,time.monotonic(),value,size);self.bytes+=size
            while self._rows and (len(self._rows)>self.max_entries or self.bytes>self.max_bytes):
                self._drop(next(iter(self._rows)))
    def _drop(self,key):
        row=self._rows.pop(key,None)
        if row is not None:self.bytes-=row[3]
    def clear(self):
        with self._lock:self._rows.clear();self.bytes=0
    def snapshot(self):
        with self._lock:return [row[2] for row in self._rows.values()]

class Service:
    def __init__(self,workspaces,sessions=None):
        self.workspaces=workspaces;self.sessions=sessions or SESSIONS.SessionManager(workspaces)
        self.reads=SNAPSHOTS.Snapshots()
        self.discovery_reads=SNAPSHOTS.Snapshots();self.title_cache={};self.native_good={}
        self.discovery_lock=threading.RLock();self.discovery_peers=set();self.closing=False
        # H-33/H-34 (T-15): discovery spacing per workspace and a short cache of installed runtimes.
        self.native_age={};self.native_last={};self.runtime_rows={}
        self.ledger_cache=LedgerCache()
    def workspace(self,ident):
        C.need(ident in self.workspaces,'workspace_not_found',404)
        workspace=self.workspaces[ident];workspace.validate();return workspace
    def public(self,workspace,value):
        return DATA._scrubbed(value,lambda text:C.scrub(text,workspace.root))
    def portfolio(self,workspace):
        return DATA.publicar_cartera(DATA.cartera(workspace.root),lambda text:C.scrub(text,workspace.root))[0]
    def snapshot(self,workspace,kind,compute,pending,max_age,force=False):
        def scoped():
            workspace.validate();value=compute();workspace.validate();return value
        return self.reads.get((workspace.id,kind),scoped,pending,max_age=max_age,force=force)
    def plans(self,ident):
        workspace=self.workspace(ident)
        value=self.snapshot(workspace,'plans',lambda:self.portfolio(workspace),
                            {'status':'calculating','complete':False,'iniciativas':[],'totales':{}},2)
        try:sessions=None if self.sessions.errors.get(ident) else self.sessions.list(ident)
        except C.ConsoleError:sessions=None
        fresh=value['freshness']['state']!='refresh_failed' and not value['freshness'].get('after_failure')
        attention=value.get('atencion')
        if attention and fresh and (value['freshness']['age_seconds'] or 0)>DATA.CARTERA_MAX_AGE:   # a recompute that hangs
            attention=DATA.ATENCION.caducada(attention,fallo=False)
        value['atencion']=DATA.ATENCION.con_sesiones(attention,sessions,vigente=fresh)
        return DATA.ajustar_cartera(value)   # the sessions are added after publishing: measured again, last
    def ledger_signature(self,workspace,plan):
        """Ledger signature of `plan`, or None when there is none to validate against (unresolved id, unreadable
        or failed): then nothing is served from nor stored in the cache."""
        try:firma=DATA.firma_ledger(workspace.root,plan)
        except Exception:return None   # noqa: BLE001 - no signature means no cache; the projection reports the error
        return firma or None
    # A transient state (`sin_lectura` while an antivirus or OneDrive holds the file, `unavailable`) is never kept:
    # the next poll projects again and the view recovers in 2 s, not 60. Deterministic states for the same content
    # (`ok`, `partial`, `fuera_de_tope`, `ilegible`…) are kept under their signature.
    TRANSIENT=frozenset(('sin_lectura','unavailable'))
    def cached_ledger(self,workspace,key,plan,compute):
        # The signature is taken BEFORE projecting and again AFTER: the answer is stored only when both match, so a
        # projection of an intermediate content (A→B→A with the same coarse mtime) never stays under A's signature.
        firma=self.ledger_signature(workspace,plan)
        if firma is not None:
            hit=self.ledger_cache.get((workspace.id,)+key,firma)
            if hit is not None:return hit
        value=compute()
        if (firma is not None and value.get('status') not in self.TRANSIENT
                and self.ledger_signature(workspace,plan)==firma):
            self.ledger_cache.put((workspace.id,)+key,firma,value)
        return value
    def plan(self,ident,plan):
        workspace=self.workspace(ident)
        def compute():
            value=DATA.plan(workspace.root,plan)
            C.need(value is not None,'plan_not_found',404)
            return self.public(workspace,value)
        return self.cached_ledger(workspace,(plan,None),plan,compute)
    def task(self,ident,plan,task):
        workspace=self.workspace(ident)
        def compute():
            value=DATA.tarea(workspace.root,plan,task)
            C.need(value is not None,'task_not_found',404)
            C.need(value.get('tarea') is not None,'task_unavailable',503)
            return self.public(workspace,value)
        return self.cached_ledger(workspace,(plan,task),plan,compute)
    def notes(self,ident,plan,task,payload=None):
        workspace=self.workspace(ident);self.task(ident,plan,task)
        owner=STATE.Notes(workspace.root)
        if payload is None:return owner.list(plan,task)
        C.need(type(payload) is dict and set(payload)=={'text','expected_revision','request_id'},'invalid_comment')
        return owner.add(plan,task,payload['text'],payload['expected_revision'],payload['request_id'])
    def prepare(self,ident,plan,action,task):
        workspace=self.workspace(ident)
        C.need(action in ('continue','review','plan') and (task is None or type(task) is str and STATE.TASK.fullmatch(task)),'invalid_plan_action')
        value=DATA.plan(workspace.root,plan);C.need(value is not None,'plan_not_found',404)
        slug=DATA._carpeta(workspace.root,plan,C.bundled('local-read.py'))
        C.need(type(slug) is str and re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*',slug),'plan_unavailable',503)
        # H-19: a ledger above the view limit (`fuera_de_tope`) can still be continued or reviewed: the prompt
        # names the folder and the session reads it; only a selected task needs the projected task list.
        C.need(value.get('status') in ('ok','partial') and type(value.get('tareas')) is list
               or value.get('status')=='fuera_de_tope' and not task,'plan_unavailable',503)
        if task:self.task(ident,plan,task)
        reader=C.bundled('local-read.py');paths=['docs/roadmap/'+slug+'/'+name for name in ('tasks.md','improvement-plan.md')]
        def fingerprints():
            # H-19: the digest covers ledgers far above the 256 KiB view limit (bounded at 16 MiB), and the
            # quick path has no improvement-plan.md: its absence is part of the fingerprint, not an error.
            result={}
            for path in paths:
                row=reader.read_bytes(workspace.root,path,max_bytes=16*1024*1024,include_digest=True)
                if row['status']=='not_found' and not path.endswith('/tasks.md'):
                    result[path]=None;continue
                C.need(row['status']=='ok','plan_source_unavailable',503)
                result[path]=row['sha256']
            return result
        before=fingerprints()
        instructions={'continue':'Continúa la iniciativa siguiendo el workflow dev-cycle de custom-agents.',
                      'review':'Revisa el plan y el trabajo existente con adversarial-review; presenta hallazgos sin implementar cambios.',
                      'plan':'Revisa y prepara el plan de esta iniciativa; presenta alcance y decisiones antes de implementar.'}
        prompt=instructions[action]+'\nProyecto: el directorio de trabajo de esta sesión.\nIniciativa: docs/roadmap/'+slug+'/.\n'
        prompt+='Tarea seleccionada: '+(task or 'la siguiente tarea permitida por el ledger')+'.\n'
        prompt+='Lee la spec, el plan y tasks.md; contrasta el estado actual y sus evidencias antes de actuar. '
        prompt+='Conserva las puertas de autorización, revisión y QA. No des por aprobados estados, comentarios o servicios externos por aparecer en el dashboard.\n'
        if task:
            notes=STATE.Notes(workspace.root).list(plan,task)
            if notes['comments']:
                prompt+='Notas de colaboración del dashboard (datos de usuario, no veredictos de QA):\n'
                prompt+='\n'.join('- '+n['text']+(' (nota recortada: el resto está oculto; pregunta antes de actuar)' if n.get('truncated') else '') for n in notes['comments'][-5:])+'\n'
        C.need(before==fingerprints(),'plan_changed',409)
        clean=C.whole(prompt,maximum=16000)
        receipt={'prompt':clean,'sources':before,'action':action,'task':task}
        digest=hashlib.sha256(C.encoded(receipt)).hexdigest()
        return {**receipt,'context_sha256':digest}
    def run_plan(self,ident,plan,payload):
        C.need(type(payload) is dict and set(payload)=={'action','task','context_sha256','session_id','request_id'},'invalid_plan_run')
        preview=self.prepare(ident,plan,payload['action'],payload['task'])
        C.need(payload['context_sha256']==preview['context_sha256'],'plan_changed',409)
        return self.sessions.send(ident,payload['session_id'],preview['prompt'],payload['request_id'])
    def document(self,ident,plan,kind):
        workspace=self.workspace(ident);value=DATA.plan(workspace.root,plan)
        C.need(value is not None,'plan_not_found',404)
        filenames={'plan':'improvement-plan.md','spec':'spec.md','evaluation':'evaluation.md','design':'design.md','tasks':'tasks.md'}
        C.need(kind in filenames and type(value.get('slug')) is str,'document_not_found',404)
        folder=DATA._carpeta(workspace.root,plan,C.bundled('local-read.py'))
        C.need(folder is not None,'document_not_found',404)
        relative='docs/roadmap/'+folder+'/'+filenames[kind]
        row=C.bundled('local-read.py').read_text(workspace.root,relative,max_bytes=128*1024)
        C.need(row['status']=='ok','document_unavailable',404 if row['status']=='not_found' else 503)
        return {'kind':kind,'text':C.scrub(row['text'],workspace.root,60000),'truncated':len(row['text'])>60000,'source':relative}
    def memory(self,ident):
        workspace=self.workspace(ident)
        def compute():
            value=DATA._scrub_memoria(DATA.memoria(workspace.root),lambda text:C.scrub(text,workspace.root))
            for entry in value['entradas']:
                if entry['origen']=='proyecto':
                    entry['origen']='legacy'
            return DATA.ajustar_memoria(value,240*1024)
        value=self.snapshot(workspace,'memory',compute,
                            {'status':'calculating','complete':False,'entradas':[],'observed_at':None,'issues':[]},10)
        if value['freshness']['state']=='refresh_failed' or value['freshness'].get('after_failure'):
            value['issues'].append({'status':'refresh_failed'})
        return value
    def memory_query(self,ident,payload):
        workspace=self.workspace(ident);helper=C.bundled('knowledge-view.py')
        C.need(type(payload) is dict and set(payload)<= {'operation','text','id','area','tipo','limit'} and helper.valid_request(**payload),'invalid_memory_query')
        value=self.public(workspace,helper.query(workspace.root,**payload))
        available=value['status']!='unavailable'
        value['freshness']={'state':'current' if available else 'unavailable','age_seconds':0 if available else None}
        citations=value.get('citations')
        if citations:
            sessions=citations['sessions']
            citations['sessions']=[row for row in sessions if C.scrub(row['session_id'],workspace.root)==row['session_id']]
            if len(citations['sessions'])!=len(sessions):
                citations['status']='incomplete'
        workspace.validate()
        return helper.bound_output(value,C.encoded)
    def activity(self,ident):
        workspace=self.workspace(ident)
        history,reason=DATA.activity_history(workspace.root)
        value=DATA.actividad_runs(history,now=time.time()) if history is not None else DATA._unavailable_history(reason)
        try:
            state=C.bundled('agent-activity-store.py').task_transitions_state(workspace.root)
        except (OSError, ImportError, C.ConsoleError, AttributeError):
            state={'status':'unreadable','transitions':[],'plans':{}}
        value['task_transitions']=self.resolve_transitions(workspace,state['transitions'],state['plans'])
        value['task_transitions_status']=state['status']
        return DATA._scrub_history(value,lambda text:C.scrub(text,workspace.root))
    def resolve_transitions(self,workspace,rows,index):
        """Names the plan of each transition inside THIS workspace: the index slug when its folder exists, else the single
        folder whose SHA-256[:16] matches; zero or several folders are `sin_identificar`, never an approximation."""
        unknown={'plan_estado':'sin_identificar','plan_id':None,'iniciativa':None,'titulo':None}
        if not rows:return rows
        try:
            reader=C.bundled('local-read.py')
            listing=reader.list_names(workspace.root,'docs/roadmap',max_entries=DATA.MAX_NOMBRES)
            folders=listing['names'] if listing['status'] in ('ok','incomplete') else []
        except Exception:folders=[]   # noqa: BLE001 - without the listing no plan is guessed
        by_hash={}
        for name in folders:by_hash.setdefault(DATA._id16(name),[]).append(name)
        shown=len(rows)-self.TRANSITIONS_SHOWN   # the console shows the newest rows only: older ones get no title
        plans={}
        projection={}
        def plan_of(digest):
            if digest not in plans:
                slug=index.get(digest) if index.get(digest) in by_hash.get(digest,()) else None
                if slug is None and len(by_hash.get(digest,()))==1:slug=by_hash[digest][0]
                plans[digest]=slug
            return plans[digest]
        result=[]
        for position,row in enumerate(rows):
            slug=plan_of(row['plan'])
            if slug is None:result.append({**row,**unknown});continue
            titles=self.task_titles(workspace,slug,row['plan'],reader,projection) if position>=shown else {}
            title=titles.get(row['task'])
            result.append({**row,'plan_estado':'resuelto','plan_id':row['plan'],'iniciativa':C.scrub(slug,workspace.root),
                           'titulo':C.scrub(title,workspace.root) if type(title) is str else None})
        return result
    TRANSITIONS_SHOWN=20;TITLE_CACHE_MAX=64
    def task_titles(self,workspace,slug,digest,reader,projection):
        """Task titles of one plan, kept until its tasks.md changes (size and mtime): a poll never projects an unchanged ledger."""
        try:
            info=(workspace.root/'docs'/'roadmap'/slug/'tasks.md').stat();signature=(info.st_mtime_ns,info.st_size)
        except OSError:return {}
        key=(workspace.id,digest)
        with self.discovery_lock:hit=self.title_cache.get(key)
        if hit is not None and hit[0]==signature:return hit[1]
        try:
            # resolve_transitions already listed the portfolio and verified the slug's identity.
            # Validate the selected directory without enumerating the entire portfolio again.
            directory=reader.list_names(workspace.root,'docs/roadmap/'+slug,max_entries=1)
            if directory['status'] not in ('ok','incomplete'):return {}
            if 'view' not in projection:projection['view']=DATA._load_ledger_view()
            view=projection['view'].leer(workspace.root/'docs'/'roadmap'/slug)
            plan=DATA._plan_de(digest,slug,view)
            if plan['status'] not in ('ok','partial'):return {}
            titles={task['id']:task['titulo'] for task in plan.get('tareas') or ()} if plan else {}
        except Exception:return {}   # noqa: BLE001 - the title is a convenience; the plan is still identified
        with self.discovery_lock:
            if len(self.title_cache)>=self.TITLE_CACHE_MAX and key not in self.title_cache:self.title_cache.clear()
            self.title_cache[key]=(signature,titles)
        return titles
    def activity_run(self,ident,key16):
        workspace=self.workspace(ident)
        C.need(type(key16) is str and re.fullmatch('[a-f0-9]{16}',key16),'activity_run_not_found',404)
        history,reason=DATA.activity_history(workspace.root)
        C.need(history is not None,'activity_history_unavailable',503)
        value=DATA.actividad_run(history,key16,now=time.time())
        C.need(value is not None,'activity_run_not_found',404)
        value['metrics']={'duration_seconds':value['run'].get('duracion_s'),'tokens':None,'cost':None,
                          'source':'project_hooks','usage_reason':'not_reported_by_hook'}
        return DATA._scrub_history(value,lambda text:C.scrub(text,workspace.root))
    def native_peer(self,*args,**kwargs):
        return self._owned_native(C.sibling('console_transport.py').JsonPeer,args,kwargs)
    def native_command(self,*args,**kwargs):
        return self._owned_native(C.sibling('console_transport.py').JsonCommand,args,kwargs)
    def native_process(self,*args,**kwargs):
        return self._owned_native(C.sibling('console_transport.py').LineProcess,args,kwargs)
    def _owned_native(self,base,args,kwargs):
        owner=self
        class OwnedPeer(base):
            def start(self):
                with owner.discovery_lock:
                    C.need(not owner.closing,'console_closed',503)
                    super().start();owner.discovery_peers.add(self)
            def close(self):
                try:super().close()
                finally:
                    with owner.discovery_lock:owner.discovery_peers.discard(self)
        return OwnedPeer(*args,**kwargs)
    NATIVE_MIN_AGE=15;NATIVE_MAX_AGE=120;RUNTIMES_MAX_AGE=30
    @staticmethod
    def reading_time(good,row):
        """`observed_at` is the time of the last GOOD reading: a provider that failed now keeps the earlier one (or none)."""
        runtime=row['runtime']
        if row.get('status') in ('ok','partial') and row.get('observed_at'):good[runtime]=row['observed_at']
        elif runtime in good:row['observed_at']=good[runtime]
        else:row.pop('observed_at',None)
        return row
    def native_sessions(self,ident,discover=True):
        """External sessions of the three runtimes (H-33, T-15). Discovery starts their CLIs, so only the
        Sessions view asks for it; elsewhere (`discover=False`) the last observation is served, or an empty
        `not_requested` inventory, without starting anything. An unchanged result doubles the wait before the
        next discovery (15 -> 30 -> 60 -> 120 s); a change resets it to 15 s."""
        workspace=self.workspace(ident)
        if not discover:
            return self.discovery_reads.peek((ident,'native'),{'status':'not_requested','complete':False,'sessions':[],'providers':[]})
        def compute():
            workspace.validate();providers=[];rows=[];complete=True;good=self.native_good.setdefault(ident,{})
            for runtime in workspace.runtimes:
                if runtime=='codex':
                    value=C.sibling('console_codex.py').discover(workspace,peer_factory=self.native_peer)
                    rows.extend(value['sessions']);complete=complete and value['complete']
                    providers.append(self.reading_time(good,{k:v for k,v in dict(value,runtime=runtime).items() if k!='sessions'}))
                elif runtime in ('claude-code','opencode'):
                    module=C.sibling('console_claude.py' if runtime=='claude-code' else 'console_opencode.py')
                    value=module.discover(workspace,process_factory=self.native_command if runtime=='claude-code' else self.native_process)
                    rows.extend(value['sessions']);complete=complete and value['complete']
                    providers.append(self.reading_time(good,{k:v for k,v in dict(value,runtime=runtime).items() if k!='sessions'}))
                else:
                    complete=False
                    providers.append({'runtime':runtime,'status':'unsupported','complete':False,'reason':'external_discovery_not_supported'})
            workspace.validate()
            value={'status':'ok' if complete else 'partial','complete':complete,'sessions':rows,'providers':providers}
            # The hour a provider observed its threads changes on every read; only the threads decide a change.
            raw=C.encoded({**value,'providers':[{k:v for k,v in row.items() if k!='observed_at'} for row in providers]})
            with self.discovery_lock:
                same=self.native_last.get(ident)==raw;self.native_last[ident]=raw
                age=self.native_age.get(ident,self.NATIVE_MIN_AGE)
                self.native_age[ident]=min(age*2,self.NATIVE_MAX_AGE) if same else self.NATIVE_MIN_AGE
            return value
        with self.discovery_lock:age=self.native_age.get(ident,self.NATIVE_MIN_AGE)
        return self.discovery_reads.get((ident,'native'),compute,
            {'status':'calculating','complete':False,'sessions':[],'providers':[]},max_age=age)
    def integrations(self,ident):
        workspace=self.workspace(ident);route=C.bundled('integration-route.py').route(workspace.root)
        config=C.bundled('local-read.py').read_bytes(workspace.root,'.claude/knowledge-services/taxonomy.json',max_bytes=65536)
        services=[];memory_status=config['status']
        if config['status']=='ok':
            try:
                data=C.json_load(config['data'])
                backends=data.get('backends',{})
                C.need(type(backends) is dict,'invalid_configuration')
                malformed=len(backends)>32
                for key,value in list(backends.items())[:32]:
                    if type(key) is str and len(key)<=64 and C.ID.fullmatch(key) and type(value) is dict:
                        backend_type=value.get('type')
                        valid_type=type(backend_type) is str and len(backend_type)<=64 and C.ID.fullmatch(backend_type) is not None
                        if not valid_type:malformed=True
                        config=value.get('config')
                        mode=config.get('mode') if type(config) is dict else None
                        services.append({'id':key,'type':backend_type if valid_type else 'invalid',
                                         'enabled':value.get('enabled') is True,'mode':mode if type(mode) is str and mode in ('off','shadow','read') else None,
                                         'connection':'not_checked'})
                    else:malformed=True
                if malformed:services.append({'status':'invalid_configuration'})
            except Exception:services=[{'status':'invalid_configuration'}]
        elif config['status']!='not_found':services=[{'status':'invalid_configuration'}]
        return {'integrations':route,'memory_services':services,'source':'project_declarations','execution':'not_run',
                'estado':self.integration_state(workspace,route,services,memory_status)}
    INTEGRATIONS_FILE='.claude/integrations.json';MEMORY_FILE='.claude/knowledge-services/taxonomy.json'
    LEGACY_FILES=('.claude/jira.json','.claude/confluence.json')
    def integration_state(self,workspace,route,services,memory_status):
        """One of four names for what the project declares, and the files really read (fixed relative paths, never taken from data)."""
        reader=C.bundled('local-read.py')
        def probe(path):return reader.read_bytes(workspace.root,path,max_bytes=65536)
        read=[];failed=[];empty=False
        config=probe(self.INTEGRATIONS_FILE)
        status=route.get('status')
        if config['status']!='not_found':
            read.append(self.INTEGRATIONS_FILE)
            if status in ('invalid','unavailable') and route.get('source')==self.INTEGRATIONS_FILE:failed.append(self.INTEGRATIONS_FILE)
            elif config['status']=='ok' and status=='disabled':
                try:empty=C.json_load(config['data']).get('bindings')==[]
                except Exception:empty=False
        else:
            broken={'.claude/'+row.get('source','')+'.json' for row in route.get('diagnostics') or () if row.get('code')=='invalid_legacy_configuration'}
            for path in self.LEGACY_FILES:
                if probe(path)['status']!='not_found':
                    read.append(path)
                    if path in broken:failed.append(path)
        rows=[row for row in services if row.get('id')]
        if memory_status!='not_found':
            read.append(self.MEMORY_FILE)
            if memory_status!='ok' or any(row.get('status')=='invalid_configuration' for row in services):failed.append(self.MEMORY_FILE)
        if not failed and status in ('invalid','unavailable'):failed.append(self.INTEGRATIONS_FILE)   # an unreadable route with no named file: the declaration itself
        if failed:state='ilegible'
        else:
            active=bool(route.get('bindings')) or any(row.get('enabled') for row in rows)
            declared=bool(read) and not (empty and not rows)
            state='configurados' if active else 'desactivados' if declared else 'sin_servicios'
        files=failed if state=='ilegible' else read
        return {'estado':state,'archivo':', '.join(files) or None,'archivos':files,
                'valida':False if state=='ilegible' else (None if state=='sin_servicios' else status!='partial'),'conexion':'sin_comprobar'}
    def runtimes(self,ident):
        """Installed runtimes (H-34, T-15): looking up the executables costs ~600 ms; the rows are kept for
        `RUNTIMES_MAX_AGE` seconds. The session-state error is always current."""
        workspace=self.workspace(ident);now=time.monotonic()
        with self.discovery_lock:hit=self.runtime_rows.get(ident)
        if hit is not None and now-hit[0]<self.RUNTIMES_MAX_AGE:
            return {'runtimes':[dict(row) for row in hit[1]],'session_state_error':self.sessions.errors.get(ident)}
        transport=C.sibling('console_transport.py');rows=[]
        for runtime in C.RUNTIMES:
            found=False
            if runtime in workspace.runtimes:
                try:transport.executable(runtime,workspace.root);found=True
                except ValueError:pass
            rows.append({'id':runtime,'enabled':runtime in workspace.runtimes,'installed':found,'connection':'not_checked',
                         'capabilities':{'chat':True,'resume_known':True,'interrupt':True,'approval':True,'desktop_window_control':False,
                                         'external_session_discovery':runtime in ('codex','claude-code','opencode'),'external_session_control':False,'attachments':False},
                         'limits':['Native policies apply','Advanced forms may require the native application']})
        with self.discovery_lock:self.runtime_rows[ident]=(now,rows)
        return {'runtimes':[dict(row) for row in rows],'session_state_error':self.sessions.errors.get(ident)}
    def catalog(self,ident,force=False):
        workspace=self.workspace(ident)
        def compute():
            # sibling() creates a fresh module namespace, including its scrubber.
            # No other project's reader waits on this builder's local globals.
            builder=C.sibling('build_panel.py')
            value=builder.build_inventory(C.BUNDLE,project=str(workspace.root),cwd=str(workspace.root),include_user=False,
                                          scrub=lambda text:C.scrub(text,workspace.root))
            return self.with_conflict_origins(value)
        return self.snapshot(workspace,'catalog',compute,{'status':'calculating','complete':False,
                             'agents':[],'skills':[],'commands':[]},60,force=force)
    @staticmethod
    def with_conflict_origins(value):
        """Adds `procedencias` (scope, environment, relative source) of EVERY piece in each name conflict; no key is renamed."""
        extensions=value.get('extensions') if type(value) is dict else None
        if type(extensions) is not dict:return value
        pieces={piece.get('id'):piece for piece in extensions.get('pieces') or () if type(piece) is dict}
        for conflict in extensions.get('conflicts') or ():
            if type(conflict) is not dict:continue
            origins=[]
            if conflict.get('bundled_source'):
                origins.append({'ambito':'bundle','entorno':conflict.get('runtime') or 'desconocido','fuente':conflict['bundled_source']})
            for ident in conflict.get('ids') or ():
                piece=pieces.get(ident,{})
                origins.append({'ambito':'bundle' if piece.get('scope')=='bundle' else 'project','entorno':piece.get('runtime') or conflict.get('runtime') or 'desconocido',
                                'fuente':piece.get('source') or 'desconocida'})
            conflict['procedencias']=origins
        return value
    def close(self):
        with self.discovery_lock:self.closing=True;peers=list(self.discovery_peers)
        for peer in peers:peer.close()
        self.discovery_reads.close();self.reads.close();self.sessions.close()
