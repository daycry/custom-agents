"""Codex app-server adapter. Native policies stay owned by Codex."""
import importlib.util
import json
from pathlib import Path
import re
import threading
import time

_spec=importlib.util.spec_from_file_location('console_codex_common',Path(__file__).with_name('console_common.py'))
C=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(C)
TRANSPORT=C.sibling('console_transport.py')

def discover(workspace,peer_factory=None,command=None):
    """List indexed, non-archived project metadata. Never attach to external work."""
    rows=[];peer=None;complete=False;reason=None;seen=set();cursors=set()
    deadline=time.monotonic()+12
    def call(method,params):
        C.deadline_guard(deadline)
        return peer.call(method,params,timeout=max(.01,min(4,deadline-time.monotonic())))
    try:
        factory=peer_factory or TRANSPORT.JsonPeer
        peer=factory((command or TRANSPORT.executable('codex',workspace.root))+['app-server'],workspace.root,
                     lambda _:None,env=TRANSPORT.user_environment(CUSTOM_AGENTS_RUNTIME='codex'))
        peer.start()
        call('initialize',{'clientInfo':{'name':'custom_agents_inventory','title':'custom-agents project inventory','version':'1.0.0'}})
        peer.send({'method':'initialized','params':{}})
        cursor=None
        for _ in range(4):
            params={'cwd':str(workspace.root),'useStateDbOnly':True,'archived':False,'limit':50,'sortKey':'updated_at',
                    'sourceKinds':['cli','vscode','exec','appServer','subAgent','subAgentReview','subAgentCompact',
                                   'subAgentThreadSpawn','subAgentOther','unknown']}
            if cursor is not None:params['cursor']=cursor
            value=call('thread/list',params)
            C.need(type(value) is dict and type(value.get('data')) is list and len(value['data'])<=50,'native_inventory_invalid',503)
            for thread in value['data']:
                if type(thread) is not dict or not C.same_root(thread.get('cwd'),workspace.root):
                    reason='native_inventory_partial';continue
                ident=thread.get('id')
                if type(ident) is not str or re.fullmatch(r'[A-Za-z0-9_-]{1,128}',ident) is None:
                    reason='native_inventory_partial';continue
                if ident in seen:continue
                created,updated=thread.get('createdAt'),thread.get('updatedAt')
                if any(type(stamp) not in (int,float) or not 0<=stamp<=time.time()+86400 for stamp in (created,updated)):
                    reason='native_inventory_partial';continue
                title=thread.get('name');role=thread.get('agentRole');parent=thread.get('parentThreadId')
                rows.append({'id':ident,'runtime':'codex','title':C.scrub(title,workspace.root,160) if type(title) is str and title.strip() else 'Codex / '+ident[-8:],
                             'created_at':created,'updated_at':updated,'status':'unconfirmed','source':'native','read_only':True,
                             'role':C.scrub(role,workspace.root,80) if type(role) is str else None,
                             'parent_id':parent if type(parent) is str else None})
                seen.add(ident)
            cursor=value.get('nextCursor')
            if cursor is None:complete=reason is None;break
            C.need(type(cursor) is str and 0<len(cursor)<=4096 and cursor not in cursors,'native_inventory_invalid',503)
            cursors.add(cursor)
        if cursor is not None:reason='native_inventory_limit'
    except Exception:
        reason='native_inventory_unavailable';complete=False
    finally:
        if peer is not None:
            try:peer.close()
            except Exception:reason='native_inventory_cleanup_failed';complete=False
    for row in rows:
        if row['parent_id'] not in seen:row['parent_id']=None
    return {'status':'ok' if complete else 'partial' if rows else 'unavailable','complete':complete,
            'reason':reason,'sessions':rows,'observed_at':time.time(),'scope':'indexed_non_archived_exact_cwd'}

def command_choices(params):
    available=params.get('availableDecisions')
    if available is None:available=['accept','decline','cancel']
    if type(available) is not list:return []
    return [ui for native,ui in [('accept','allow'),('decline','deny'),('cancel','cancel')] if native in available]

# What is left out of the card, and nothing else: routing of the message and the constants that say nothing.
TECHNICAL={('id',):C.ident,('jsonrpc',):C.only('2.0'),('params','threadId'):C.ident,('params','turnId'):C.ident,('params','itemId'):C.ident,('params','approvalId'):C.ident,
           ('params','startedAtMs'):lambda value:type(value) is int}
QUESTION={**TECHNICAL,('method',):C.only('item/tool/requestUserInput'),('params','autoResolutionMs'):C.only(None),
          ('params','questions','*','options'):C.only(None,[]),('params','questions','*','isOther'):C.only(False,None),('params','questions','*','isSecret'):C.only(False,None)}
PROPERTY=('params','requestedSchema','properties')
FORM={**TECHNICAL,('method',):C.only('mcpServer/elicitation/request'),('params','mode'):C.only('form','openai/form'),('params','_meta'):C.only(None),
      ('params','requestedSchema','type'):C.only('object'),(*PROPERTY,'*','type'):C.only('string')}
KIND=[('Tipo de solicitud',('method',))]
SAID=[('Descripci\u00f3n','description'),('Valor por defecto','default'),('Formato','format'),('Longitud m\u00ednima','minLength'),('Longitud m\u00e1xima','maxLength')]

def question_plan(questions):
    if type(questions) is not list or not 0<len(questions)<=8 or not all(type(q) is dict and type(q.get('id')) is str for q in questions):return None
    names=[q['id'] for q in questions]
    if len(set(names))!=len(names):return None
    fields=[]
    for i,(ident,question) in enumerate(zip(C.field_ids(names),questions)):
        base=('params','questions',i);options=question.get('options')
        if options is not None and type(options) is not list:return None
        notes=[('Cabecera',(*base,'header')),('Nombre del campo',(*base,'id'))]
        if question.get('isOther') is True:notes.append(('Admite otra respuesta',(*base,'isOther'),'s\u00ed; aqu\u00ed solo se puede elegir de la lista' if options else 's\u00ed'))
        if question.get('isSecret') is True:notes.append(('La respuesta es secreta',(*base,'isSecret'),'s\u00ed'))
        fields.append({'id':ident,'label':(*base,'question'),'notes':notes,
                       'options':[{'label':(*base,'options',j,'label'),'notes':[('Descripci\u00f3n',(*base,'options',j,'description'))]} for j in range(len(options or []))]})
    return fields

def waiting(params):
    """What Codex says about the wait. The person cannot see it anywhere else."""
    rows=[]
    if type(params.get('isBlocking')) is bool:
        rows.append(('Mientras respondes',('params','isBlocking'),'el agente espera' if params['isBlocking'] else 'el agente sigue trabajando'))
    if params.get('autoResolutionMs') is not None:rows.append(('Sin respuesta, sigue solo a los (ms)',('params','autoResolutionMs')))
    return rows

def form_plan(schema):
    """`(fields, technical)`: every property by its own name, which is what the server receives."""
    properties=schema['properties'];required=schema.get('required');fields=[]
    required=required if type(required) is list else []
    for ident,(name,value) in zip(C.field_ids(list(properties)),properties.items()):
        base=(*PROPERTY,name);values=value.get('enum',[]);names=value.get('enumNames')
        paired=type(values) is list and type(names) is list and len(names)==len(values)
        titled=bool(value.get('title'))   # without a title, the name is already the text of the field
        notes=[*([('Nombre del campo',name)] if titled else []),*((text,(*base,key)) for text,key in SAID)]
        if name not in required:notes.append(('Obligatorio','no para quien pregunta'))
        fields.append({'id':ident,'label':(*base,'title') if titled else name,'notes':notes,
                       'options':[{'label':(*base,'enum',j),'notes':[('Nombre',(*base,'enumNames',j))] if paired else []} for j in range(len(values))]
                                 if type(values) is list else None})
    known=lambda value:type(value) is list and all(type(name) is str and name in properties for name in value)
    return fields,{**FORM,('params','requestedSchema','required'):known}

class Driver:
    def __init__(self,workspace,emit,peer_factory=None,command=None):
        self.workspace,self.emit=workspace,emit;self.thread_id=None;self.turn_id=None
        self.pending=C.Waiting();self.lock=threading.RLock();self.closing=False
        self.items={}   # what an open operation does: its approval request may not repeat it
        self.turn_revision=0
        factory=peer_factory or TRANSPORT.JsonPeer
        self.peer=factory((command or TRANSPORT.executable('codex',self.workspace.root))+['app-server'],workspace.root,
                          self.handle,self._exit,env=TRANSPORT.user_environment(CUSTOM_AGENTS_RUNTIME='codex'))
    def _scope(self,thread):
        C.need(type(thread) is dict and type(thread.get('cwd')) is str,'native_scope_unverified',503)
        C.need(C.same_root(thread['cwd'],self.workspace.root),'native_scope_mismatch',403)
    def start(self,resume_id=None):
        self.peer.start()
        self.peer.call('initialize',{'clientInfo':{'name':'custom_agents_dashboard','title':'custom-agents dashboard','version':'1.0.0'}})
        self.peer.send({'method':'initialized','params':{}})
        if resume_id:
            existing=self.peer.call('thread/read',{'threadId':resume_id,'includeTurns':False})
            thread=existing.get('thread');self._scope(thread)
            C.need((thread.get('status') or {}).get('type')!='active','native_session_active',409)
            result=self.peer.call('thread/resume',{'threadId':resume_id,'cwd':str(self.workspace.root),'excludeTurns':True})
        else:result=self.peer.call('thread/start',{'cwd':str(self.workspace.root)})
        thread=result.get('thread');self._scope(thread)
        C.need(type(thread.get('id')) is str,'native_identity_missing',503)
        self.thread_id=thread['id']
        if resume_id:self.history()
        try:
            result=self.peer.call('skills/list',{'cwds':[str(self.workspace.root)]},timeout=5)
            skills=[]
            for group in result.get('data',[]):
                if group.get('cwd')==str(self.workspace.root):
                    skills.extend(s['name'] for s in group.get('skills',[]) if type(s) is dict and type(s.get('name')) is str)
            if skills:self.emit({'type':'capabilities','skills':skills})
        except Exception:pass
        return self.thread_id
    def history(self):
        try:
            result=self.peer.call('thread/items/list',{'threadId':self.thread_id,'limit':20,'sortDirection':'desc'})
            for entry in reversed(result.get('data',[])):
                item=entry.get('item') if type(entry) is dict else None
                if type(item) is dict:self._item(item,history=True)
            if result.get('nextCursor'):self.emit({'type':'history','complete':False})
        except Exception:self.emit({'type':'history','complete':False})
    def send(self,text):
        with self.lock:revision=self.turn_revision
        result=self.peer.call('turn/start',{'threadId':self.thread_id,'input':[{'type':'text','text':text}]})
        turn=result.get('turn');C.need(type(turn) is dict and type(turn.get('id')) is str,'native_turn_unverified',503)
        with self.lock:
            if self.turn_revision==revision:
                self.turn_id=turn['id']
                self.emit({'type':'status','status':'running'})
    def _item(self,item,state=None,history=False):
        kind=item.get('type');ident=item.get('id','native-item')
        if kind=='agentMessage' and type(item.get('text')) is str:
            self.emit({'type':'message','id':ident,'role':'assistant','text':item['text']})
        elif kind=='userMessage' and history:
            content=item.get('content',[])
            text='\n'.join(p.get('text','') for p in content if type(p) is dict and p.get('type')=='text' and type(p.get('text')) is str)
            if text:self.emit({'type':'message','id':ident,'role':'user','text':text})
        elif kind in ('commandExecution','mcpToolCall','dynamicToolCall','collabAgentToolCall','webSearch','fileChange') and state:
            name=(str(item.get('server',''))+'/'+str(item.get('tool',''))) if kind=='mcpToolCall' else str(item.get('tool') or kind)
            self.emit({'type':'tool','id':ident,'name':name,'state':state,'actor':str(item.get('senderThreadId') or '')})
    def _request(self,message):
        method=message['method'];params=message.get('params') or {};key=str(message['id'])
        allowed={'item/commandExecution/requestApproval','item/fileChange/requestApproval','item/permissions/requestApproval',
                 'item/tool/requestUserInput','mcpServer/elicitation/request'}
        if method not in allowed:
            self.peer.send({'id':message['id'],'error':{'code':-32601,'message':'Unsupported dashboard request'}});return
        ident=params.get('itemId')
        lost={'missing':'Codex no dice de qu\u00e9 operaci\u00f3n se trata'} if type(ident) in (list,dict) else {}
        with self.lock:key,replaced=self.pending.admit(key,message);item={} if lost else self.items.get(ident,{})
        if replaced:self.emit({'type':'resolved','id':replaced})
        if method=='item/tool/requestUserInput':
            self.emit({'type':'question','id':key,'choices':['submit','cancel'],'native':message,'technical':QUESTION,'title':'Pregunta de Codex',
                       'notes':waiting(params),'fields':question_plan(params.get('questions')),**lost});return
        if method=='mcpServer/elicitation/request':
            schema=params.get('requestedSchema');schema=schema if type(schema) is dict else {};properties=schema.get('properties')
            supported=params.get('mode') in ('form','openai/form') and type(properties) is dict and 0<len(properties)<=8
            supported=supported and all(type(v) is dict and v.get('type')=='string' for v in properties.values())
            if supported:
                fields,technical=form_plan(schema)
                self.emit({'type':'question','id':key,'choices':['submit','cancel'],'native':message,'technical':technical,
                           'title':('params','message') if params.get('message') else 'Formulario MCP',
                           'notes':[('Servidor que pregunta',('params','serverName'))],'fields':fields,**lost});return
            self.emit({'type':'approval','id':key,'choices':['cancel'],'native':message,'technical':TECHNICAL,
                       'title':'Solicitud MCP requiere la interfaz nativa','notes':KIND,'body':('params',)});return
        choices=['allow','deny','cancel'];missing=lost.get('missing')
        completed=dict(params)   # Codex sends the order or the patch of some requests in the item, before the request itself
        if method=='item/commandExecution/requestApproval':
            choices=command_choices(params)
            for name in ('command','cwd'):
                if completed.get(name) is None and item.get(name) is not None:completed[name]=item[name]
            if not completed.get('command') and not completed.get('networkApprovalContext'):missing=missing or 'Codex no ha enviado la orden que quiere ejecutar'
        elif method=='item/fileChange/requestApproval':
            if item.get('changes'):
                completed['changes']=item['changes']
                if 'changes' in params and C.encoded(params['changes'])!=C.encoded(item['changes']):completed['changes (en la solicitud)']=params['changes']
            else:missing=missing or 'Codex no ha enviado los cambios que quiere hacer'
        if missing:choices=[x for x in choices if x!='allow']
        self.emit({'type':'approval','id':key,'choices':choices,'native':{**message,'params':completed},'technical':TECHNICAL,
                   'title':('params','reason') if params.get('reason') else method.rsplit('/',1)[0],'notes':KIND,'body':('params',),**({'missing':missing} if missing else {})})
    def _changes(self,params):
        """The patch of an open file change is another one: a request on the old one is asked again."""
        ident=params.get('itemId')
        with self.lock:
            if type(ident) is not str or type(params.get('changes')) is not list:return
            self._open({'id':ident,'type':'fileChange','changes':params['changes']})
            waiting=[m for m in self.pending.values() if m.get('method')=='item/fileChange/requestApproval' and (m.get('params') or {}).get('itemId')==ident]
        for message in waiting:self._request(message)
    def _open(self,item):
        if type(item.get('id')) is not str or item.get('type') not in ('commandExecution','fileChange'):return
        self.items.pop(item['id'],None);self.items[item['id']]={k:item.get(k) for k in ('command','cwd','changes')}
        while len(self.items)>32:self.items.pop(next(iter(self.items)))
    def handle(self,message):
        method=message.get('method');params=message.get('params')
        if type(method) is not str or type(params) is not dict:return
        if params.get('threadId')!=self.thread_id:return
        if 'id' in message:self._request(message);return
        if method=='item/agentMessage/delta' and type(params.get('delta')) is str:
            self.emit({'type':'message','id':str(params.get('itemId','message')),'role':'assistant','text':params['delta'],'delta':True})
        elif method in ('item/started','item/completed'):
            item=params.get('item')
            if type(item) is dict:
                with self.lock:
                    if method=='item/started':self._open(item)
                    elif type(item.get('id')) is str:self.items.pop(item['id'],None)
                state='started' if method=='item/started' else 'failed' if item.get('status') in ('failed','declined') else 'completed'
                self._item(item,state)
        elif method=='item/fileChange/patchUpdated':self._changes(params)
        elif method=='turn/started':
            with self.lock:
                self.turn_revision+=1;self.turn_id=(params.get('turn') or {}).get('id')
                self.emit({'type':'status','status':'running'})
        elif method=='turn/completed':
            with self.lock:
                self.turn_revision+=1;status=(params.get('turn') or {}).get('status');self.turn_id=None
                self.items.clear()
                if status in ('completed','failed','interrupted'):self.pending.clear()
                self.emit({'type':'status','status':{'completed':'idle','failed':'failed','interrupted':'interrupted'}.get(status,'uncertain')})
        elif method=='serverRequest/resolved':
            key=str(params.get('requestId',''))
            with self.lock:key=self.pending.retire(key)
            self.emit({'type':'resolved','id':key})
    def answer(self,key,payload):
        with self.lock:
            C.need(key in self.pending,'native_request_not_pending',409)
            request=self.pending[key];method=request['method'];params=request['params']
            if method=='item/tool/requestUserInput':
                names=[q['id'] for q in params['questions']] if 'answers' in payload else []
                result={'answers':{name:{'answers':[payload['answers'][key_]]} for key_,name in zip(C.field_ids(names),names)}}
            elif method=='mcpServer/elicitation/request':
                names=list(params['requestedSchema']['properties']) if 'answers' in payload else []
                result={'action':'accept','content':{name:payload['answers'][key_] for key_,name in zip(C.field_ids(names),names)}} if names else {'action':'cancel','content':None}
            elif method=='item/permissions/requestApproval':
                decision=payload.get('decision');C.need(decision in ('allow','deny','cancel'),'invalid_decision')
                result={'permissions':params.get('permissions',{}) if decision=='allow' else {},'scope':'turn'}
            else:
                decision=payload.get('decision');C.need(decision in ('allow','deny','cancel'),'invalid_decision')
                if method=='item/commandExecution/requestApproval':C.need(decision in command_choices(params),'invalid_decision')
                result={'decision':{'allow':'accept','deny':'decline','cancel':'cancel'}[decision]}
            self.peer.send({'id':request['id'],'result':result});del self.pending[key]
    def interrupt(self):
        C.need(self.turn_id is not None,'native_turn_unknown',409)
        self.peer.call('turn/interrupt',{'threadId':self.thread_id,'turnId':self.turn_id})
    def _forget(self):
        with self.lock:self.pending.clear();self.items.clear()
    def _exit(self,code):
        self._forget()
        if not self.closing:self.emit({'type':'status','status':'disconnected','error':code})
    def close(self):
        self.closing=True;self._forget();self.peer.close()
