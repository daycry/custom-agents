"""Workspace-bound native sessions. Chat is bounded process memory, never an export."""
from collections import deque
import copy
from datetime import datetime,timezone
import hashlib
import importlib.util
from pathlib import Path
import re
import threading
import uuid

_spec=importlib.util.spec_from_file_location('console_sessions_common',Path(__file__).with_name('console_common.py'))
C=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(C)
STATE=C.sibling('console_state.py')
KEY=re.compile('[a-f0-9]{32}')
NATIVE=re.compile('[A-Za-z0-9_.:-]{1,160}')
BUSY={'connecting','sending','queued','running','waiting','interrupting','disconnecting'}
STATES=BUSY|{'idle','failed','interrupted','uncertain','disconnected'}

def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')

def native_factory(workspace,runtime,emit):
    module=C.sibling({'codex':'console_codex.py','claude-code':'console_claude.py','opencode':'console_opencode.py'}[runtime])
    return module.Driver(workspace,emit)

GRANTS=('allow','submit')
CARD=12*1024   # bytes of a request in the answer of `get`: eight of them have to fit

class Request:
    """A pending request. `public` is all that `get` returns. The original lives only here, so it goes away with the request."""
    def __init__(self,public,choices,exact,original=None,options=None):
        self.public,self.choices,self.exact=public,choices,exact
        self.original,self.options=original,options or {};self.receipt=None
    def show(self):
        self.receipt=self.receipt or uuid.uuid4().hex
        return {'request_id':self.public['id'],'version':self.public['version'],'receipt':self.receipt,'choices':self.choices,**self.original}
    def grants(self,choice):return choice in self.choices and (self.exact or self.original is not None)
    def was_shown(self,receipt):
        """The proof is the version of a request whose view is exact, or the receipt that came with the original of this one."""
        return type(receipt) is str and receipt==(self.public['version'] if self.exact else self.receipt)

class Session:
    def __init__(self,workspace,runtime,title,key,ident=None,native_id=None,created_at=None):
        self.id=ident or uuid.uuid4().hex;self.workspace=workspace
        self.runtime,self.title,self.create_key=runtime,title,key
        self.native_id=native_id;self.created_at=created_at or now();self.updated_at=now()
        self.status='disconnected';self.error=None;self.driver=None
        self.messages=deque(maxlen=20);self.events=deque(maxlen=200)
        self.buffers={};self.pending={};self.sent={};self.truncated=False
        self.seq=0;self.capabilities={};self.closed=False;self.generation=0
    def metadata(self):
        return {'id':self.id,'runtime':self.runtime,'title':self.title,'create_key':self.create_key,
                'native_id':self.native_id,'created_at':self.created_at}
    def summary(self):
        return {'id':self.id,'workspace':self.workspace,'runtime':self.runtime,'title':self.title,
                'status':self.status,'created_at':self.created_at,'updated_at':self.updated_at,
                'error':self.error,'native_id':self.native_id,'seq':self.seq,
                'can_resume':self.native_id is not None and self.driver is None,
                'can_disconnect':self.driver is not None and self.status not in BUSY}

class SessionManager:
    def __init__(self,workspaces,factory=None):
        self.workspaces=workspaces;self.factory=factory or native_factory
        self.lock=threading.RLock();self.sessions={};self.errors={};self.threads=set();self.closed=False
        for workspace in workspaces.values():
            try:
                data,_=STATE.Store(workspace.root).read('sessions.json',{'sessions':[]})
                C.need(type(data) is dict and set(data)=={'sessions'} and type(data['sessions']) is list and len(data['sessions'])<=128,'invalid_sessions',409)
                for record in data['sessions']:
                    C.need(type(record) is dict and set(record)=={'id','runtime','title','create_key','native_id','created_at'},'invalid_sessions',409)
                    C.need(type(record['id']) is str and KEY.fullmatch(record['id']) and record['id'] not in self.sessions and type(record['create_key']) is str and KEY.fullmatch(record['create_key']),'invalid_sessions',409)
                    C.need(record['runtime'] in workspace.runtimes and type(record['title']) is str and len(record['title'])<=100 and type(record['created_at']) is str and len(record['created_at'])<=40,'invalid_sessions',409)
                    C.need(record['native_id'] is None or type(record['native_id']) is str and NATIVE.fullmatch(record['native_id']),'invalid_sessions',409)
                    session=Session(workspace.id,record['runtime'],C.scrub(record['title'],workspace.root,100),record['create_key'],record['id'],record['native_id'],record['created_at'])
                    self.sessions[session.id]=session
            except Exception:
                self.errors[workspace.id]='session_state_unavailable'
                self.sessions={k:s for k,s in self.sessions.items() if s.workspace!=workspace.id}
    def _workspace(self,ident):
        C.need(type(ident) is str and ident in self.workspaces,'workspace_not_found',404)
        workspace=self.workspaces[ident];workspace.validate();return workspace
    def _session(self,workspace,ident):
        self._workspace(workspace)
        C.need(type(ident) is str and KEY.fullmatch(ident) and ident in self.sessions and self.sessions[ident].workspace==workspace,'session_not_found',404)
        return self.sessions[ident]
    def _save(self,workspace):
        records=[s.metadata() for s in self.sessions.values() if s.workspace==workspace.id]
        C.need(len(records)<=128,'session_registry_full',413)
        STATE.Store(workspace.root).update('sessions.json',{'sessions':[]},lambda data:data.update(sessions=records))
    def _connection_count(self):
        # A startup reserves capacity before the background factory has returned.
        return sum(s.driver is not None or s.status=='connecting' for s in self.sessions.values())
    def _background(self,fn):
        def run():
            try:fn()
            finally:
                with self.lock:self.threads.discard(threading.current_thread())
        thread=threading.Thread(target=run,daemon=True)
        self.threads.add(thread);thread.start()
    def _start(self,session,resume=False):
        workspace=self.workspaces[session.workspace]
        session.generation+=1;generation=session.generation
        def run():
            driver=None
            try:
                workspace.validate();driver=self.factory(workspace,session.runtime,lambda event:self.emit(session.id,event,generation))
                with self.lock:
                    if self.closed or session.closed or session.generation!=generation:driver.close();return
                    session.driver=driver
                native_id=driver.start(session.native_id if resume else None)
                C.need(type(native_id) is str and NATIVE.fullmatch(native_id),'invalid_native_identity',503)
                with self.lock:
                    if self.closed or session.closed or session.generation!=generation:driver.close();return
                    session.native_id=native_id
                    if session.status=='connecting':session.status='idle'
                    session.error=None
                    session.updated_at=now();session.seq+=1;self._save(workspace)
            except Exception as error:
                with self.lock:
                    if session.generation==generation:
                        session.status='failed';session.error=getattr(error,'code','native_start_failed');session.seq+=1
                        session.driver=None;session.pending.clear()
                if driver:
                    try:driver.close()
                    except Exception:pass
        self._background(run)
    def create(self,workspace,runtime,title,request_id):
        with self.lock:
            selected=self._workspace(workspace)
            C.need(not self.closed,'console_closed',503)
            C.need(runtime in selected.runtimes,'runtime_not_enabled',403)
        C.need(type(title) is str and 0<len(title.strip())<=100 and type(request_id) is str and KEY.fullmatch(request_id),'invalid_session')
        clean=C.whole(title.strip(),selected.root,100)
        with self.lock:
            C.need(not self.closed,'console_closed',503)
            for s in self.sessions.values():
                if s.workspace==workspace and s.create_key==request_id:
                    C.need(s.runtime==runtime and s.title==clean,'request_conflict',409);return s.summary()
            C.need(workspace not in self.errors,'session_state_unavailable',503)
            C.need(sum(s.workspace==workspace for s in self.sessions.values())<128,'session_registry_full',429)
            C.need(self._connection_count()<8,'session_connections',429)
            s=Session(workspace,runtime,clean,request_id);self.sessions[s.id]=s
            try:self._save(selected)
            except Exception:self.sessions.pop(s.id,None);raise
            s.status='connecting';self._start(s);return s.summary()
    def resume(self,workspace,ident):
        with self.lock:
            s=self._session(workspace,ident)
            C.need(s.native_id is not None and s.status in ('disconnected','failed','interrupted','uncertain') and s.driver is None,'session_not_resumable',409)
            C.need(not self.closed and self._connection_count()<8,'session_connections',429)
            s.closed=False;s.status='connecting';self._start(s,resume=True);return s.summary()
    def list(self,workspace):
        with self.lock:
            self._workspace(workspace)
            return sorted((s.summary() for s in self.sessions.values() if s.workspace==workspace),key=lambda s:s['updated_at'],reverse=True)
    def get(self,workspace,ident):
        with self.lock:
            s=self._session(workspace,ident);root=self.workspaces[workspace].root
            value={**s.summary(),'messages':[dict(m) for m in s.messages],
                   'events':[dict(e) for e in s.events],'pending':copy.deepcopy([r.public for r in s.pending.values()]),
                   'capabilities':copy.deepcopy(s.capabilities),'truncated':s.truncated}
        # Projection work must not hold the cross-project session lock.
        for message in value['messages']:message['text']=C.scrub(message['text'],root,20000)
        size=len(C.encoded(value))
        if size>240*1024:
            overflow=size-(240*1024-128)
            for name in ('events','messages'):
                rows=value[name];cut=0
                while cut<len(rows) and overflow>0:
                    overflow-=len(C.encoded(rows[cut]))+1;cut+=1
                if cut:del rows[:cut]
                if overflow<=0:break
            value['truncated']=True
            C.need(len(C.encoded(value))<=240*1024,'response_budget',413)
        return value
    def _request(self,event,root):
        """What the person decides on. If the view is not the exact text, the choices that let it run come only with the original."""
        kind=event['type'];raw_choices=event.get('choices',[]);blocked=None;reasons=[];seen=[]
        choices=[x for x in raw_choices if x in ('allow','deny','cancel','submit')] if type(raw_choices) is list else []
        if event.get('missing') is not None:blocked=C.scrub(str(event['missing']),root,300)
        try:title,body,left,notes,fields=C.card(event)
        except (TypeError,ValueError,RecursionError):title,body,left,notes,fields='Solicitud',C.ABSENT,C.ABSENT,[],None;blocked=blocked or 'La solicitud no se puede mostrar'
        size=0
        def fits(value,maximum):
            """Each text is measured before it is redacted: once the card is full, nothing else is read."""
            nonlocal size
            try:text='' if value is C.ABSENT else C.written(value)
            except (TypeError,ValueError,RecursionError):text=''   # `approval_view` says so
            if len(text)<=maximum:size+=len(text.encode('utf-8','surrogatepass'))   # a longer one is not redacted at all
            return size<=CARD
        view=lambda value,maximum=2000:seen.append(C.approval_view(value,maximum) if fits(value,maximum) else ('',None)) or seen[-1][0]
        def told(rows):return [{'name':name,'text':view(text)} for name,text in rows]
        public={'id':event['id'],'version':uuid.uuid4().hex,'type':kind,'title':view(title,300),'preview':view(body),'notes':told(notes)}
        whole=[]
        if kind=='question':
            if fields is None:blocked=blocked or 'La pregunta no se puede mostrar entera'
            public['fields']=[{'id':f['id'],'label':view(f['label']),'multi':f['multi'],'notes':told(f['notes']),
                               'options':[view(o['label']) for o in f['options']],'option_notes':[told(o['notes']) for o in f['options']]} for f in fields or []]
        if left is not C.ABSENT:public['notes']+=told([('Otros datos de la solicitud',left)])
        # The limit is on what is sent, not on what it was before writing the invisible characters: it has to be read to be denied.
        if size>CARD or len(C.encoded(public))>CARD:
            public.update(preview=C.TOO_LONG_TO_PREVIEW,notes=[]);reasons.append('La solicitud es m\u00e1s larga que la vista previa')
            if kind=='question':public['fields']=[]
        reasons=[why for _,why in seen if why]+reasons;reason=reasons[0] if reasons else None;original=None
        if reason and not blocked:
            rows=C.exact_rows(title,body,left,notes)
            if rows is not None and kind=='question':
                visible=C.bundled('redact.py').visible
                def shown(items):return [{'name':visible(name),'text':visible(text)} for name,text in items]
                whole=[{'id':f['id'],'label':visible(f['label']),'multi':f['multi'],'notes':shown(f['notes']),
                        'options':[visible(o['label']) for o in f['options']],'option_notes':[shown(o['notes']) for o in f['options']]} for f in fields]
            if rows is None or len(C.encoded([rows,whole]))>C.MAX_ORIGINAL:blocked='La solicitud es demasiado larga para mostrarla entera'
            else:original={'rows':rows,**({'fields':whole} if kind=='question' else {})}
        if blocked and kind=='question':public['fields']=[]
        exact=not (reason or blocked)
        public.update(choices=choices if exact else [x for x in choices if x not in GRANTS],truncated=not exact,reason=blocked or reason,original=original is not None)
        offered={} if blocked else {f['id']:(f['multi'],[o['send'] for o in f['options']]) for f in fields or []}
        return Request(public,choices,exact,original,offered)
    def emit(self,ident,event,generation=None):
        request=None
        if type(event) is dict and event.get('type') in ('approval','question'):
            if type(event.get('id')) is not str or len(event['id'])>200:return
            with self.lock:
                s=self.sessions.get(ident)
                if s is None:return
                root=self.workspaces[s.workspace].root
            request=self._request(event,root)   # it reads the whole request: never with the cross-project lock held
        with self.lock:
            s=self.sessions.get(ident)
            if s is None or s.closed or self.closed or type(event) is not dict or (generation is not None and generation!=s.generation):return
            kind=event.get('type');root=self.workspaces[s.workspace].root
            if kind=='message':
                role=event.get('role');key=event.get('id');text=event.get('text')
                if role not in ('user','assistant') or type(key) is not str or len(key)>160 or type(text) is not str:return
                previous=s.buffers.get(key,'') if event.get('delta') is True else ''
                combined=previous+text
                if len(combined)>20000:s.truncated=True
                combined=combined[:20000]
                if key not in s.buffers and len(s.buffers)>=20:s.buffers.pop(next(iter(s.buffers)));s.truncated=True
                s.buffers[key]=combined
                message=next((m for m in s.messages if m['id']==key),None)
                if message:message['text']=combined
                else:
                    if len(s.messages)==s.messages.maxlen:s.truncated=True
                    s.messages.append({'id':key,'role':role,'text':combined,'created_at':now()})
            elif kind=='status':
                if event.get('status') not in STATES:return
                if event.get('source')=='poll' and event['status']=='idle' and s.status in ('sending','interrupting','disconnecting'):return
                s.status=event['status']
                if s.status in ('idle','failed','interrupted'):
                    s.pending.clear()
                if event.get('error'):s.error=C.scrub(str(event['error']),root,200)
                elif s.status == 'idle':s.error=None
                if s.status == 'disconnected' and s.driver is not None:
                    # Keep capacity reserved until owned cleanup has completed.
                    driver=s.driver;current_generation=s.generation
                    s.status='disconnecting';s.pending.clear()
                    def detach():
                        try:driver.close()
                        except Exception:
                            with self.lock:
                                if s.driver is driver and s.generation==current_generation:
                                    s.status='uncertain';s.error='cleanup_incomplete';s.seq+=1
                            return
                        with self.lock:
                            if s.driver is driver and s.generation==current_generation:
                                s.driver=None;s.generation+=1;s.status='disconnected';s.seq+=1
                    self._background(detach)
            elif kind=='tool':
                if event.get('state') not in ('started','completed','failed'):return
                if len(s.events)==s.events.maxlen:s.truncated=True
                s.events.append({'id':C.scrub(str(event.get('id','')),root,160),'type':'tool','name':C.scrub(str(event.get('name','Tool')),root,160),
                                 'state':event['state'],'actor':C.scrub(str(event.get('actor','')),root,100),'at':now()})
            elif kind in ('approval','question'):
                key=event.get('id')
                if len(s.pending)>=8 and key not in s.pending:return
                s.pending[key]=request;s.status='waiting'
            elif kind=='resolved':
                s.pending.pop(str(event.get('id','')),None)
                if not s.pending and s.status=='waiting':s.status='running'
            elif kind=='history':
                if event.get('complete') is False:s.truncated=True
            elif kind=='capabilities':
                caps={}
                for name in ('agents','skills','tools','mcp'):
                    values=event.get(name,[])
                    if type(values) is list:
                        caps[name]=[];size=2
                        if len(values)>100:s.truncated=True
                        for value in values[:100]:
                            clean=C.scrub(str(value),root,160);cost=len(C.encoded(clean))+1
                            if size+cost>8192:s.truncated=True;break
                            caps[name].append(clean);size+=cost
                s.capabilities=caps
            else:return  # thinking/reasoning and unknown native payloads never enter the view
            s.updated_at=now();s.seq+=1
    def send(self,workspace,ident,text,request_id):
        with self.lock:self._session(workspace,ident)
        C.need(type(text) is str and 0<len(text.strip())<=16000 and type(request_id) is str and KEY.fullmatch(request_id),'invalid_message')
        # Checking the whole text must not hold the cross-project session lock.
        clean=C.whole(text,maximum=16000);signature=hashlib.sha256(clean.encode('utf-8')).hexdigest()
        with self.lock:
            s=self._session(workspace,ident)
            if request_id in s.sent:
                C.need(s.sent[request_id]==signature,'request_conflict',409);return s.summary()
            C.need(not s.closed and s.status in ('idle','interrupted','failed') and s.driver is not None,'session_busy',409)
            C.need(len(s.sent)<256,'turn_budget',429)
            s.sent[request_id]=signature;s.status='sending';s.seq+=1
            self.emit(ident,{'type':'message','id':request_id,'role':'user','text':clean})
            driver=s.driver;generation=s.generation
            def run():
                try:
                    driver.send(clean)
                    with self.lock:
                        if s.generation==generation and s.driver is driver and s.status=='sending':s.status='queued';s.seq+=1
                except Exception as error:
                    with self.lock:
                        if s.generation==generation and s.driver is driver:
                            s.status='uncertain';s.error=getattr(error,'code','delivery_uncertain');s.seq+=1
            self._background(run);return s.summary()
    def original(self,workspace,ident,request_id,version):
        """The exact text of a pending request, asked for on purpose, and the receipt that allowing it needs. Nothing is stored."""
        with self.lock:
            s=self._session(workspace,ident)
            request=s.pending.get(request_id) if type(request_id) is str else None
            C.need(request is not None,'request_not_pending',409)
            C.need(request.public['version']==version,'request_changed',409)
            C.need(request.original is not None,'original_unavailable',409)
            return request.show()
    def _answers(self,request,answers):
        C.need(set(answers)==set(request.options),'invalid_answers')
        result={}
        for key,value in answers.items():
            multi,offered=request.options[key]
            if not offered:
                C.need(type(value) is str and len(value)<=2000,'invalid_answers')
                result[key]=C.whole(value,maximum=2000);continue
            # An option is picked by its place, because two of them may say the same, and goes back as the agent wrote it.
            picked=value if multi else [value]
            C.need(type(picked) is list and picked and all(type(v) is int and 0<=v<len(offered) for v in picked) and len(set(picked))==len(picked),'invalid_answers')
            result[key]=[offered[v] for v in picked] if multi else offered[value]
        return {'answers':result}
    def answer(self,workspace,ident,request_id,payload,receipt=None):
        """Allowing needs the proof that the exact text of THIS request was in front of the person. Denying and cancelling never do."""
        def check(request):
            """What goes to the driver, or None if the answers still have to be read."""
            if request.public['type']=='approval':
                C.need(set(payload)=={'decision'} and payload['decision'] in ('allow','deny','cancel'),'invalid_decision')
                choice=payload['decision']
                C.need(request.grants(choice) if choice in GRANTS else choice in request.choices,'invalid_decision')
            else:
                submission=set(payload)=={'answers'} and type(payload['answers']) is dict and request.grants('submit')
                C.need(submission or set(payload)=={'decision'} and payload['decision']=='cancel' and 'cancel' in request.choices,'invalid_answers')
                choice='submit' if submission else 'cancel'
            C.need(choice not in GRANTS or request.was_shown(receipt),'original_not_shown',409)
            return choice
        with self.lock:
            s=self._session(workspace,ident)
            request=s.pending.get(request_id) if type(request_id) is str else None
            C.need(request is not None and type(payload) is dict,'request_not_pending',409)
            choice=check(request)
        if choice=='submit':payload=self._answers(request,payload['answers'])       # outside the lock, like every check of a whole text
        with self.lock:
            s=self._session(workspace,ident);C.need(s.pending.get(request_id) is request,'request_not_pending',409)
            # Reserve before I/O. Lost responses are uncertain and cannot be approved twice.
            del s.pending[request_id];s.seq+=1
            driver=s.driver;generation=s.generation
        try:driver.answer(request_id,payload)
        except Exception as error:
            with self.lock:
                if s.generation==generation and s.driver is driver:
                    s.status='uncertain';s.error=getattr(error,'code','decision_uncertain');s.seq+=1
            raise C.ConsoleError('decision_uncertain',503) from None
        with self.lock:
            C.need(s.generation==generation and s.driver is driver,'session_changed',409)
            if not s.pending and s.status=='waiting':s.status='running'
            return s.summary()
    def interrupt(self,workspace,ident):
        with self.lock:
            s=self._session(workspace,ident)
            C.need(s.driver is not None and s.status in BUSY-{'connecting','disconnecting'},'session_not_running',409)
            s.status='interrupting';s.seq+=1
            driver=s.driver;generation=s.generation
            def run():
                try:driver.interrupt()
                except Exception:
                    with self.lock:
                        if s.generation==generation and s.driver is driver:
                            s.status='uncertain';s.error='interrupt_uncertain';s.seq+=1
            self._background(run);return s.summary()
    def disconnect(self,workspace,ident):
        with self.lock:
            s=self._session(workspace,ident)
            C.need(s.status not in BUSY,'session_busy',409)
            driver=s.driver;s.closed=True;s.generation+=1;s.status='disconnecting';s.seq+=1
        try:
            if driver:driver.close()
        except Exception:
            with self.lock:s.status='uncertain';s.error='cleanup_incomplete';s.seq+=1
            raise C.ConsoleError('cleanup_incomplete',503) from None
        with self.lock:
            s.driver=None;s.status='disconnected';s.pending.clear();s.seq+=1
            return s.summary()
    def close(self):
        with self.lock:
            if self.closed:return
            self.closed=True;drivers=[]
            for s in self.sessions.values():
                s.closed=True;s.pending.clear()
                if s.driver:drivers.append(s.driver)
        for driver in drivers:
            try:driver.close()
            except Exception:pass
        for thread in list(self.threads):thread.join(timeout=1)
