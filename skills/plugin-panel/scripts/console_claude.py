"""Claude Code bidirectional stream-json adapter, without permission bypass flags."""
import importlib.util
import hashlib
import json
import os
import re
from pathlib import Path
import threading
import time
import uuid

_spec=importlib.util.spec_from_file_location('console_claude_common',Path(__file__).with_name('console_common.py'))
C=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(C)
TRANSPORT=C.sibling('console_transport.py')

# What is left out of the card, and nothing else: routing of the message and the constants that say nothing.
TECHNICAL={('type',):C.only('control_request'),('request_id',):C.ident,('request','subtype'):C.only('can_use_tool'),
           ('request','tool_use_id'):C.ident,('request','agent_id'):C.ident,
           ('request','permission_suggestions'):C.only(None,[]),('request','blocked_path'):C.only(None),('request','decision_reason'):C.only(None),
           ('request','requires_user_interaction'):C.only(False)}

def asks_you(request):
    """Claude marks what a one-tap approval must not answer. Its question tool always has the mark; on a permission it is a warning."""
    return [('Claude pide que lo leas y respondas t\u00fa',('request','requires_user_interaction'),'s\u00ed; no vale una aprobaci\u00f3n de un toque')] \
        if request.get('requires_user_interaction') is True else []

def question_plan(inputs):
    """The fields of AskUserQuestion, or None if it cannot be asked: the answers go back by the text of each question."""
    questions=inputs.get('questions')
    if type(questions) is not list or not 0<len(questions)<=8 or not all(type(q) is dict and type(q.get('question')) is str for q in questions):return None
    if len({q['question'] for q in questions})!=len(questions):return None
    fields=[]
    for i,question in enumerate(questions):
        base=('request','input','questions',i);options=question.get('options')
        if options is not None and type(options) is not list:return None
        fields.append({'id':f'q-{i}','label':(*base,'question'),'multi':(*base,'multiSelect'),'notes':[('Cabecera',(*base,'header'))],
                       'options':[{'label':(*base,'options',j,'label'),'notes':[('Descripci\u00f3n',(*base,'options',j,'description')),
                                                                              ('Vista previa',(*base,'options',j,'preview'))]} for j in range(len(options or []))]})
    return fields

class Driver:
    def __init__(self,workspace,emit,process_factory=None,command=None):
        self.workspace,self.emit=workspace,emit
        self.factory=process_factory or TRANSPORT.LineProcess
        self.command=command;self.process=None;self.native_id=None
        self.lock=threading.RLock();self.controls={};self.pending=C.Waiting()
        self.message_id=None;self.blocks={};self.interrupt_requested=False;self.closing=False
    def _control(self,request,timeout=30):
        key='console-'+uuid.uuid4().hex;pending={'event':threading.Event()}
        with self.lock:self.controls[key]=pending
        try:
            self.process.send({'type':'control_request','request_id':key,'request':request})
            C.need(pending['event'].wait(timeout),'native_request_timeout',503)
            C.need(pending.get('ok') is True,'native_request_failed',503)
            return pending.get('result')
        finally:
            with self.lock:self.controls.pop(key,None)
    def start(self,resume_id=None):
        if resume_id:
            try:uuid.UUID(resume_id)
            except (ValueError,TypeError,AttributeError):raise C.ConsoleError('invalid_native_identity') from None
        self.native_id=resume_id or str(uuid.uuid4())
        argv=(self.command or TRANSPORT.executable('claude-code',self.workspace.root))+['--print','--input-format','stream-json','--output-format','stream-json',
              '--verbose','--include-partial-messages','--permission-prompt-tool','stdio']
        argv.append(('--resume=' if resume_id else '--session-id=')+self.native_id)
        self.process=self.factory(argv,self.workspace.root,self.handle,self._exit)
        self.process.start();self._control({'subtype':'initialize','hooks':None})
        # Claude history remains in the native runtime. Only sessions created/known
        # by this console can be resumed; no scan of private transcript directories.
        return self.native_id
    def send(self,text):
        self.interrupt_requested=False
        self.process.send({'type':'user','message':{'role':'user','content':text},'session_id':self.native_id,'parent_tool_use_id':None})
    def _reply(self,key,response):
        self.process.send({'type':'control_response','response':{'subtype':'success','request_id':key,'response':response}})
    def _request(self,message):
        key=message.get('request_id');request=message.get('request')
        if type(key) is not str or type(request) is not dict:return
        if request.get('subtype')!='can_use_tool':
            self.process.send({'type':'control_response','response':{'subtype':'error','request_id':key,'error':'Unsupported dashboard control request'}});return
        tool=request.get('tool_name','Tool');inputs=request.get('input')
        C.need(type(inputs) is dict,'native_protocol_error',503)
        with self.lock:key,replaced=self.pending.admit(key,request)
        if replaced:self.emit({'type':'resolved','id':replaced})
        if tool=='AskUserQuestion':
            self.emit({'type':'question','id':key,'choices':['submit','cancel'],'native':message,'title':'Pregunta de Claude','notes':asks_you(request),'fields':question_plan(inputs),
                       'technical':{**TECHNICAL,('request','tool_name'):C.only('AskUserQuestion')}})
        else:
            self.emit({'type':'approval','id':key,'choices':['allow','deny'],'native':message,'technical':TECHNICAL,'notes':asks_you(request),
                       'title':('request','tool_name') if 'tool_name' in request else tool,'body':('request','input')})
    def _assistant(self,message):
        body=message.get('message') or {};content=body.get('content') or []
        ident=body.get('id') or self.message_id or 'message'
        text='\n'.join(b['text'] for b in content if type(b) is dict and b.get('type')=='text' and type(b.get('text')) is str)
        if text:self.emit({'type':'message','id':ident,'role':'assistant','text':text})
        for block in content:
            if type(block) is dict and block.get('type')=='tool_use':
                tool=block.get('name','Tool');inputs=block.get('input') or {}
                actor=inputs.get('subagent_type','') if type(inputs) is dict else ''
                self.emit({'type':'tool','id':str(block.get('id','')),'name':str(tool),'state':'started','actor':str(actor)})
    def _stream(self,event):
        kind=event.get('type')
        if kind=='message_start':
            self.message_id=(event.get('message') or {}).get('id');self.blocks={}
            self.emit({'type':'status','status':'running'})
        elif kind=='content_block_start':
            block=event.get('content_block') or {};index=event.get('index')
            self.blocks[index]=block.get('type')
            if block.get('type')=='tool_use':
                self.emit({'type':'tool','id':str(block.get('id','')),'name':str(block.get('name','Tool')),'state':'started','actor':''})
        elif kind=='content_block_delta':
            delta=event.get('delta') or {}
            if self.blocks.get(event.get('index'))=='text' and delta.get('type')=='text_delta' and type(delta.get('text')) is str:
                self.emit({'type':'message','id':self.message_id or 'message','role':'assistant','text':delta['text'],'delta':True})
    def handle(self,message):
        kind=message.get('type')
        if kind=='control_response':
            response=message.get('response') or {};key=response.get('request_id')
            with self.lock:
                pending=self.controls.get(key)
                if pending:
                    pending['ok']=response.get('subtype')=='success';pending['result']=response.get('response');pending['event'].set()
        elif kind=='control_request':self._request(message)
        elif kind=='control_cancel_request':
            key=message.get('request_id')
            with self.lock:key=self.pending.retire(str(key))
            self.emit({'type':'resolved','id':key})
        elif kind=='system' and message.get('subtype')=='init':
            directory=message.get('cwd')
            C.need(C.same_root(directory,self.workspace.root),'native_scope_mismatch',403)
            C.need(message.get('session_id')==self.native_id,'native_identity_mismatch',403)
            self.emit({'type':'capabilities','tools':message.get('tools') or [],'agents':message.get('agents') or [],'skills':message.get('skills') or [],
                       'mcp':[m.get('name','') for m in message.get('mcp_servers') or [] if type(m) is dict]})
        elif kind=='stream_event':
            event=message.get('event')
            if type(event) is dict:self._stream(event)
        elif kind=='assistant':self._assistant(message)
        elif kind=='user':
            for block in (message.get('message') or {}).get('content') or []:
                if type(block) is dict and block.get('type')=='tool_result':
                    self.emit({'type':'tool','id':str(block.get('tool_use_id','')),'name':'tool_result','state':'failed' if block.get('is_error') is True else 'completed','actor':''})
        elif kind=='result':
            with self.lock:self.pending.clear()
            failed=message.get('is_error') is True or message.get('subtype') not in ('success',None)
            status='interrupted' if failed and self.interrupt_requested else 'failed' if failed else 'idle'
            self.emit({'type':'status','status':status,'error':'native_turn_failed' if failed and not self.interrupt_requested else None})
    def answer(self,key,payload):
        with self.lock:
            C.need(key in self.pending,'native_request_not_pending',409)
            request=self.pending[key];inputs=request['input']
            if request.get('tool_name')=='AskUserQuestion' and 'answers' in payload:
                questions=inputs.get('questions') or []
                answers={}
                for i,question in enumerate(questions):
                    value=payload['answers'][f'q-{i}']
                    answers[question['question']]=', '.join(value) if type(value) is list else value
                response={'behavior':'allow','updatedInput':{**inputs,'answers':answers}}
            else:
                decision=payload.get('decision');C.need(decision in ('allow','deny','cancel'),'invalid_decision')
                response={'behavior':'allow','updatedInput':inputs} if decision=='allow' else {'behavior':'deny','message':'Declined in custom-agents dashboard'}
            self._reply(self.pending.native(key),response);del self.pending[key]
    def interrupt(self):
        self.interrupt_requested=True;self._control({'subtype':'interrupt'},timeout=5)
    def _exit(self,code):
        with self.lock:
            for pending in self.controls.values():pending['ok']=False;pending['event'].set()
            self.pending.clear()
        if not self.closing:self.emit({'type':'status','status':'disconnected','error':code})
    def close(self):
        self.closing=True
        with self.lock:self.pending.clear()
        if self.process:self.process.close()


def discover(workspace,*,capture=None,command=None,process_factory=None):
    """Read active local session metadata through the supported native CLI only."""
    rows=[];reason=None;seen=set()
    try:
        argv=(command or TRANSPORT.executable('claude-code',workspace.root))+[
            'agents','--json','--cwd',str(workspace.root),'--setting-sources','',
            '--strict-mcp-config','--settings','{"disableAllHooks":true}']
        values=(capture or TRANSPORT.capture_json)(argv,workspace.root,timeout=4,process_factory=process_factory)
        C.need(type(values) is list,'native_inventory_invalid',503)
        if len(values)>200:reason='native_inventory_limit'
        for value in values[:200]:
            if type(value) is not dict or not C.same_root(value.get('cwd'),workspace.root):
                reason=reason or 'native_inventory_partial';continue
            if value.get('kind') not in ('interactive','background'):
                reason=reason or 'native_inventory_partial';continue
            started=value.get('startedAt')
            if type(started) not in (int,float) or not 0<=started/1000<=time.time()+86400:
                reason=reason or 'native_inventory_partial';continue
            ident=value.get('sessionId')
            if ident is not None:
                try:ident=str(uuid.UUID(ident))
                except (ValueError,TypeError,AttributeError):reason=reason or 'native_inventory_partial';continue
            elif value['kind']=='background' and type(value.get('id')) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,128}',value['id']):
                ident='observed-background-'+value['id']
            else:
                pid=value.get('pid')
                if type(pid) is not int or pid<=0:reason=reason or 'native_inventory_partial';continue
                ident='observed-'+hashlib.sha256((str(workspace.root)+':'+str(pid)+':'+str(started)).encode()).hexdigest()[:24]
            if ident in seen:continue
            seen.add(ident);title=value.get('name')
            rows.append({'id':ident,'runtime':'claude-code','title':C.scrub(title,workspace.root,160) if type(title) is str and title.strip() else 'Claude Code / '+ident[-8:],
                         'created_at':started/1000,'updated_at':None,'status':'unconfirmed',
                         'source':'native','read_only':True,'role':None,'parent_id':None})
    except Exception:reason='native_inventory_unavailable'
    complete=reason is None
    return {'status':'ok' if complete else 'partial' if rows else 'unavailable',
            'complete':complete,'reason':reason,'sessions':rows,'observed_at':time.time(),
            'scope':'native_active_exact_cwd'}
