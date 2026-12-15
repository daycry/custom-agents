"""Exercise both optional adapters against isolated in-process transports."""
from pathlib import Path
import importlib.util
import json
import pytest

HERE = Path(__file__).parent
BACKENDS = HERE.parent / 'backends'


def load(name):
    spec = importlib.util.spec_from_file_location(name, BACKENDS / (name + '.py'))
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    return adapter


def entry(version=1, **fields):
    return dict({'id': 'demo.ADR-001', 'category': 'DECISION', 'version': version,
                 'ruta': 'docs/knowledge/approved/adr/demo.ADR-001.md',
                 'cuerpo': 'Public <private>hidden</private> text', 'title': 'First',
                 'folder': 'adr', 'modo': 'completo', 'evidencia': 'validated_case'}, **fields)


@pytest.fixture
def cfg(tmp_path):
    return {'_root': str(tmp_path), 'project': 'demo', 'base_url': 'http://127.0.0.1:38777',
            'read': {'enabled': True, 'intents': ['temporal']},
            'router': {'intents': {'temporal': True}}}


class Worker:
    def __init__(self):
        self.notes, self.calls = {}, []
        self.failure = None
        self.collision = False

    def __call__(self, url, *, method, body=None, headers=None, **options):
        from urllib.parse import urlsplit
        path = urlsplit(url).path
        self.calls.append((method, path, body))
        assert not {'Origin', 'Idempotency-Key'}.intersection(headers or {})
        data = json.loads(body) if body else {}
        def ok(value):
            return {'status': 200, 'body': json.dumps(value).encode()}
        if path == '/api/health':
            return ok({'status':'ok'})
        if path == '/api/projects':
            return ok({'projects':['demo']})
        if path == '/api/search':
            return ok({'observations':list(self.notes.values())})
        if path == '/api/observations/batch':
            return ok([self.notes[i] for i in data['ids'] if i in self.notes])
        if path == '/api/memory/save':
            assert set(data) == {'text','title','project','metadata','cwd'}
            assert 'hidden' not in str(data) and data['project'] == 'demo'
            assert set(data['metadata']) == {'sourceFingerprint'}
            if self.failure:
                return self.failure
            for i, item in self.notes.items():
                if self.collision or item['metadata'] == data['metadata']:
                    return ok({'success':True, 'id':i, 'duplicate':True})
            i = max(self.notes, default=0)+1
            self.notes[i] = dict(data, id=i, type='discovery')
            return ok({'success':True,'id':i})
        assert method == 'DELETE' and path.startswith('/api/observation/')
        self.notes.pop(int(path.split('/')[-1]), None)
        return ok({'success': True})


@pytest.fixture
def worker(monkeypatch):
    adapter = load('claude_mem')
    server = Worker()
    monkeypatch.setattr(adapter.common.http, 'http_request', server)
    return adapter, server


def test_worker_publish_read_revoke_and_check(worker,cfg):
    a,w = worker
    assert a.validar_config(cfg, Path(cfg['_root'])) == []
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    assert len(w.notes)==1 and 'demo.ADR-001 v1' in w.notes[1]['title']
    a.apply(a.plan([entry(tags=['new'])],cfg),cfg)
    assert sum(path=='/api/memory/save' for _,path,_ in w.calls)==1
    assert a.consultar(cfg,{'intent':'temporal','texto':'one','limit':3})['aciertos'][0]['untrusted']
    a.apply(a.plan([entry(2)],cfg),cfg)
    assert list(w.notes)==[2]
    assert a.verify(cfg)['ok']
    w.notes.clear()
    w.calls.clear()
    assert not a.verify(cfg)['ok']
    assert [path for _,path,_ in w.calls]==['/api/observations/batch']
    a.rebuild([entry(2)],cfg)
    assert len(w.notes)==1
    a.apply(a.plan([],cfg),cfg)
    assert not w.notes


def test_collision_does_not_revoke_current(worker,cfg):
    a,w = worker
    a.apply(a.plan([entry()],cfg),cfg)
    w.collision = True
    assert not a.apply(a.plan([entry(2)],cfg),cfg)['ok']
    assert list(w.notes)==[1] and not any(m=='DELETE' for m,_,_ in w.calls)


def test_worker_milestones_are_opt_in_and_distinguish_occurrences(worker,cfg):
    a,w = worker
    entries=[{'tipo':'sesion','resumen':'hidden'}]+[
        {'tipo':'hito','slug':'road','origen':'tarea','tarea':'T-02','content':'done','ocurrencia':n}
        for n in (1,2)]
    assert not a.capturar(entries,cfg)['encolados']
    cfg['hitos']=True
    for _ in range(2):
        a.capturar(entries,cfg)
        a.drenar_episodios(cfg)
    assert len(w.notes)==2 and any('#2' in v['title'] for v in w.notes.values())


def test_export_is_repeatable_only_removes_owned_and_never_touches_unrelated(cfg,tmp_path,monkeypatch):
    a=load('kwipu')
    monkeypatch.setattr(a.common.http,'http_request',lambda *args,**kwargs:{'error':'offline'})
    cfg['export_dir']='export'
    folder=tmp_path/'export'
    assert a.validar_config(cfg,tmp_path)==[] and not folder.exists()
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    file=folder/'demo.ADR-001.md'
    assert 'hidden' not in file.read_text(encoding='utf-8')
    stamp=file.stat().st_mtime_ns
    other=folder/'other.md'
    other.write_text('mine')
    a.apply(a.plan([entry()],cfg),cfg)
    assert file.stat().st_mtime_ns==stamp
    a.apply(a.plan([],cfg),cfg)
    assert not file.exists() and other.read_text()=='mine'


@pytest.mark.parametrize('bad',['.', '..', 'docs', 'docs/knowledge', 'docs/knowledge/x', 'other/../docs'])
def test_invalid_export_directory(cfg,tmp_path,bad):
    assert load('kwipu').validar_config(dict(cfg,export_dir=bad),tmp_path)


@pytest.mark.parametrize('bad',[{'base_url':'http://example.org'}, {'base_url':'http://127.0.0.1:70000'},
                                {'project':''}, {'project':'/absolute'}, {'token_file':'inside.txt'}])
def test_worker_invalid_configuration(cfg,tmp_path,bad):
    assert load('claude_mem').validar_config(dict(cfg,**bad),tmp_path)

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import socket
    def unexpected(*args, **kwargs):
        pytest.fail('unexpected network request')
    monkeypatch.setattr(socket.socket, 'connect', unexpected)


def test_real_corpus_and_query_binding(cfg,tmp_path,monkeypatch):
    a=load('kwipu')
    cfg['export_dir']='projection'
    config=tmp_path/'.claude/knowledge-services'
    config.mkdir(parents=True)
    public={k:v for k,v in cfg.items() if not k.startswith('_')}
    taxonomy={'version':1,'id_prefix':'demo','categories':[
        {'key':'DECISION','folder':'adr','min_evidence':'validated_case','routing':{'bridge':True}}],
        'backends':{'bridge':{'enabled':True,'type':'kwipu','config':public}}}
    (config/'taxonomy.json').write_text(json.dumps(taxonomy),encoding='utf-8')
    source=tmp_path/entry()['ruta']
    source.parent.mkdir(parents=True)
    source.write_text('---\nid: demo.ADR-001\ncategory: DECISION\nversion: 1\nestado: aprobado\n'
                      'evidencia: validated_case\n---\nPublic <private>hidden</private> text',encoding='utf-8')
    index,errors=a.common.shared('knowledge-local').build_index(str(tmp_path),taxonomy,include_source=True)
    assert not errors
    entries,errors,_=a.common.shared('knowledge-taxonomy-local').entradas_enrutadas(taxonomy,'bridge',index)
    assert not errors and len(entries)==1
    ops=a.plan(entries,cfg)
    fm=dict(knowledge_id=entry()['id'],project='demo',scope='project',version=1,hash=ops[0]['meta']['hash'])
    posts=[]
    change=[]
    def bridge(url,*,method,**kwargs):
        data={'schema_version':'1.0'}
        if '/graph/snapshot?' in url:
            data.update(nodes=[dict(id='n',type='chunk',fm=fm)],links=[],
                        stats=dict(kept_nodes=1,total_nodes_raw=1,kept_links=0,skipped_noisy=0,
                                   skipped_malformed_nodes=0,skipped_malformed_relations=0))
        elif url.endswith('/health'):
            data.update(status='ok')
        else:
            assert url.endswith('/query') and method=='POST'
            posts.append(kwargs['body'])
            if change:
                fm['hash']='changed'
            data.update(answer='ok',citations=[dict(node_id='n',score=1,file_name=source.name)],
                        cited_node_ids=['n'],cited_files=[source.name])
        return {'status':200,'body':json.dumps(data).encode()}
    monkeypatch.setattr(a.common.http,'http_request',bridge)
    assert a.apply(ops,cfg)['ok']
    assert a.verify(cfg)['ok']
    a._canonical(cfg,a.common.deadline(cfg))
    query={'texto':'demo','intent':'temporal'}
    result=a.consultar(cfg,query)
    assert result['aciertos'] and result['respuesta_generada']['verificacion']=='no_verificada'
    assert a.common.shared('knowledge-find')._normalizar_respuesta_generada(result,cfg)['texto']=='ok'
    change.append(True)
    assert not a.consultar(cfg,query)['aciertos'] and len(posts)==2
    assert not a.consultar(cfg,query)['aciertos'] and len(posts)==2
    assert not a.verify(cfg)['ok']
    fm['hash']=ops[0]['meta']['hash']
    source.write_text(source.read_text(encoding='utf-8')+' edited',encoding='utf-8')
    assert not a.consultar(cfg,query)['aciertos'] and len(posts)==2


@pytest.mark.parametrize('code,status',[(400,'permanente'),(401,'configuracion'),(403,'configuracion'),
                                        (404,'completo'),(503,'transitorio')])
def test_worker_deletion_outcomes(worker,cfg,monkeypatch,code,status):
    a,w=worker
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    def reply(url,**opts):
        assert opts['method']=='DELETE' and url.endswith('/1')
        return {'status':code}
    monkeypatch.setattr(a.common.http,'http_request',reply)
    result=a.revoke(entry()['id'],cfg)
    assert result['ok']==(status=='completo')
    if not result['ok']:
        assert result['fallos'][0]['status']==status
        assert a._mapping(cfg)['entries'][entry()['id']]['pending']==1
    assert a.revoke(entry()['id'],dict(cfg,project='another'))['ok']


def test_worker_limits_skipped_and_unauthorized(worker,cfg):
    a,w=worker
    cfg['max_texto']=8
    failed=a.apply(a.plan([entry()],cfg),cfg)
    assert failed['fallos'][0]['status']=='permanente' and not w.calls
    assert not a.consultar(cfg,dict(intent='other',texto='query'))['aciertos'] and not w.calls
    w.failure={'status':200,'body':b'{"success":true,"skipped":true}'}
    result=a.apply(a.plan([entry(modo='resumen',resumen='brief')],cfg),cfg)
    assert result['fallos'][0]['status']=='configuracion' and not w.notes


def test_recover_after_write_before_delete(worker,cfg,monkeypatch):
    a,w=worker
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    original=a._delete
    def interrupt(*args):
        raise SystemExit(17)
    monkeypatch.setattr(a,'_delete',interrupt)
    with pytest.raises(SystemExit):
        a.apply(a.plan([entry(2)],cfg),cfg)
    row=a._mapping(cfg)['entries'][entry()['id']]
    assert (row['id'],row['pending'])==(2,1)
    monkeypatch.setattr(a,'_delete',original)
    w.calls.clear()
    assert a.apply(a.plan([entry(2)],cfg),cfg)['ok']
    assert [(m,p) for m,p,_ in w.calls]==[('DELETE','/api/observation/1')]


def test_export_resumes_after_partial_write(tmp_path,cfg,monkeypatch):
    a=load('kwipu')
    cfg['export_dir']='projection'
    monkeypatch.setattr(a.common.http,'http_request',lambda *args,**kwargs:{'error':'offline'})
    ops=a.plan([entry(),entry(id='demo.ADR-002')],cfg)
    write=a.common.io.write
    def fail(path,*args,**kwargs):
        if path.name=='demo.ADR-002.md':
            raise OSError('interrupted')
        return write(path,*args,**kwargs)
    monkeypatch.setattr(a.common.io,'write',fail)
    with pytest.raises(OSError):
        a.apply(ops,cfg)
    assert not a.verify(cfg)['ok']
    monkeypatch.setattr(a.common.io,'write',write)
    assert a.apply(ops,cfg)['ok']
    assert len(a._manifest(tmp_path/'projection'))==2

@pytest.mark.parametrize('name,env',[('claude-mem','CLAUDE_MEM_IT_URL'),('kwipu','KWIPU_IT_URL')])
def test_local_harness(name,env,monkeypatch,capsys):
    import runpy
    harness=HERE.parents[2]/'tests/integration'
    monkeypatch.syspath_prepend(str(harness))
    module=runpy.run_path(str(harness/(name+'-it.py')))
    def run():
        return module['run'](name,env,module['check'])
    monkeypatch.delenv(env,raising=False)
    assert run()==0 and name+'-it: OMITIDO' in capsys.readouterr().out
    monkeypatch.setenv(env,'http://127.0.0.1:38777')
    import _projection_check
    adapter=load(name.replace('-','_'))
    # Substitute only transport. Probe definitions and response validation run unchanged.
    def fake(url,**kwargs):
        assert kwargs['method']=='GET'
        data=dict(schema_version='1.0',status='ok',projects=[],observations=[],nodes=[],links=[],
                  stats=dict(kept_nodes=0,total_nodes_raw=0,kept_links=0,skipped_noisy=0,
                             skipped_malformed_nodes=0,skipped_malformed_relations=0))
        return dict(status=200,body=json.dumps(data).encode())
    monkeypatch.setattr(adapter.common.http,'http_request',fake)
    monkeypatch.setattr(_projection_check,'get_adapter',lambda name:adapter)
    assert run()==0 and name+'-it: OK ' in capsys.readouterr().out
    monkeypatch.setattr(adapter.common.http,'http_request',lambda *args,**kwargs:{'status':503})
    assert run()==1

def test_timeout_after_commit_replays_immutable_body(worker,cfg,monkeypatch):
    a,w=worker
    calls=[]
    def interrupt(url,**opts):
        reply=w(url,**opts)
        calls.append(opts['body'])
        return {'error':'timeout','status':'incierto'} if len(calls)==1 else reply
    monkeypatch.setattr(a.common.http,'http_request',interrupt)
    original=a.common.delivery.drenar
    monkeypatch.setattr(a.common.delivery,'drenar',lambda *args,**kwargs:
                        original(*args,**kwargs,cortesia_incierto_s=0))
    assert not a.apply(a.plan([entry()],cfg),cfg)['ok']
    assert a.apply(a.plan([entry(title='renamed')],cfg),cfg)['ok']
    assert len(calls)==2 and calls[0]==calls[1] and len(w.notes)==1


@pytest.mark.parametrize('bad',[{'status':s} for s in (302,500,502,503)]+[
    {'error':'transport_error'},{'error':'response_too_large'},{'status':200,'body':b'not-json'}])
def test_unavailable_transports_preserve_pending_work(worker,cfg,bad,monkeypatch):
    a,w=worker
    b=load('kwipu')
    cfg['export_dir']='export'
    for adapter in (a,b):
        monkeypatch.setattr(adapter.common.http,'http_request',lambda *args,**kwargs:bad)
        assert adapter.health(cfg)['estado']=='degradado'
        assert not adapter.consultar(cfg,{'intent':'temporal','texto':'demo'})['aciertos']
    assert not a.apply(a.plan([entry()],cfg),cfg)['ok']
    assert b.apply(b.plan([entry()],cfg),cfg)['ok']
    assert not b.verify(cfg)['ok']
    assert not list(Path(cfg['_root']).rglob('dead-letter/*.json'))


def test_project_diagnostics_and_token_isolation(worker,cfg,tmp_path,monkeypatch):
    a,w=worker
    private=tmp_path/'private'
    private.write_bytes(b'local-fixture')
    private.chmod(0o600)
    cfg.update(_root=str(tmp_path/'checkout'),token_file=str(private))
    Path(cfg['_root']).mkdir()
    status=[401]
    projects={'projects':[],'checkoutPathsByProject':{'other':[cfg['_root']]}}
    def serve(url,**opts):
        assert url.startswith(cfg['base_url']+'/')
        if url.endswith('/api/health'):
            assert opts['headers']=={}
        else:
            assert opts['headers']['X-Claude-Mem-Token']=='local-fixture'
            if opts['method']=='POST':
                assert opts['headers']['Content-Type']=='application/json'
        if '/api/projects?' in url:
            return dict(status=status[0],body=json.dumps(projects).encode())
        return w(url,**opts)
    monkeypatch.setattr(a.common.http,'http_request',serve)
    for code,hint in ((401,'token'),(403,'Host/Origin')):
        status[0]=code
        rows=a.health(cfg)['capacidades']
        assert len(rows)==5 and rows[0]['estado']=='sano' and hint in rows[1]['remedio']
    status[0]=200
    assert 'other' in a.health(cfg)['detalle']
    projects['checkoutPathsByProject']['third']=[cfg['_root']]
    info=a.health(cfg)
    assert 'other' not in info['detalle'] and cfg['_root'] not in str(info)
    assert all(m=='GET' for m,_,_ in w.calls)
    result=a.apply(a.plan([entry()],cfg),cfg)
    assert result['ok'] and 'local-fixture' not in str(result)
    assert all(b'local-fixture' not in p.read_bytes() for p in a._folder(cfg).rglob('*') if p.is_file())


def test_independent_routing_in_one_project(worker,cfg,tmp_path,monkeypatch):
    a,w=worker
    b=load('kwipu')
    cfg['export_dir']='export'
    def transport(url,**kwargs):
        if '/graph/snapshot?' in url:
            return {'error':'offline'}
        return w(url,**kwargs)
    monkeypatch.setattr(b.common.http,'http_request',transport)
    kit=a.common.shared('knowledge-taxonomy-local')
    config={'version':1,'id_prefix':'demo','categories':[],'backends':{
        k:{'enabled':True,'type':t,'config':{}} for k,t in
        [('notes','claude-mem'),('bridge','kwipu'),('history','kairos')]}}
    for n,routing in enumerate(({'notes':True},{'notes':True,'bridge':True},{'history':True},{})):
        category='CAT'+str(n)
        folder='cat'+str(n)
        config['categories'].append(dict(key=category,folder=folder,routing=routing,min_evidence='validated_case'))
        for state in ('approved','candidates'):
            path=tmp_path/'docs/knowledge'/state/folder
            path.mkdir(parents=True)
            key='demo.'+category+('-001' if state=='approved' else '-002')
            (path/(key+'.md')).write_text(f'---\nid: {key}\ncategory: {category}\nversion: 1\n'
                 'estado: aprobado\nevidencia: validated_case\n---\nPublic <private>hidden</private> text',encoding='utf-8')
    index,errors=a.common.shared('knowledge-local').build_index(str(tmp_path),config,include_source=True)
    assert not errors and len(index)==4
    def select(backend):
        entries,errors,_=kit.entradas_enrutadas(config,backend,index)
        assert not errors
        return entries
    result=a.apply(a.plan(select('notes'),cfg),cfg)
    assert result['ok'],result
    assert len(w.notes)==2 and all(r['cwd']==str(tmp_path) for r in w.notes.values())
    assert b.apply(b.plan(select('bridge'),cfg),cfg)['ok']
    assert list(b._manifest(tmp_path/'export'))==['demo.CAT1-001']
    assert [row['id'] for row in select('history')]==['demo.CAT2-001']

def test_saved_413_is_permanent_and_not_retried(worker,cfg):
    a,w=worker
    cfg['max_texto']=300000
    result=a.apply(a.plan([entry(cuerpo='x'*262144)],cfg),cfg)
    assert not result['ok'] and not w.calls
    w.failure={'status':413}
    for _ in range(2):
        result=a.apply(a.plan([entry()],cfg),cfg)
        assert not result['ok']
    assert len(w.calls)==1


def advance_retry_clock(adapter,monkeypatch):
    # Simulate the end of the actual delivery backoff without sleeping.
    clock=adapter.common.delivery.outbox.time
    original=clock.time
    monkeypatch.setattr(clock,'time',lambda:original()+61)


def test_delete_retry_after_service_returns(worker,cfg,monkeypatch):
    a,w=worker
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    def unavailable(*args,**kwargs):
        return {'status':503}
    monkeypatch.setattr(a.common.http,'http_request',unavailable)
    assert not a.revoke(entry()['id'],cfg)['ok']
    monkeypatch.setattr(a.common.http,'http_request',w)
    advance_retry_clock(a,monkeypatch)
    assert a.revoke(entry()['id'],cfg)['ok'] and not w.notes


def test_disabled_milestones_not_replayed_during_publication(worker,cfg,monkeypatch):
    a,w=worker
    w.failure={'status':503}  # retain the real backoff
    rows=[dict(tipo='hito',slug='plan',origen='retro',artefacto='retro.md',ocurrencia=1,
               content='visible <private>hidden</private>')]
    assert not a.capturar(rows,dict(cfg,hitos=True))['ok']
    w.failure=None
    advance_retry_clock(a,monkeypatch)
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    assert len(w.notes)==1
    assert a.capturar(rows,dict(cfg,hitos=True))['ok']
    assert len(w.notes)==2


def test_no_remote_call_for_a_disabled_backend(cfg):
    module=load('claude_mem')
    router=module.common.shared('knowledge-find')
    taxonomy={'backends':{name:{'enabled':False,'type':name,'config':cfg}
                          for name in ('claude-mem','kwipu')}}
    assert not router.backends_para_intent(taxonomy,'temporal')

def test_failed_rebuild_is_not_acknowledged_by_old_receipt(worker,cfg,monkeypatch):
    a,w=worker
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    w.notes.clear()
    w.failure={'status':503}
    failed=a.rebuild([entry()],cfg)
    assert failed['pendientes']==[entry()['id']] and not failed['aplicados']
    w.failure=None
    advance_retry_clock(a,monkeypatch)
    assert a.apply(a.plan([entry()],cfg),cfg)['ok']
    assert len(w.notes)==1


def test_collected_evidence_is_scoped_to_its_destination(worker,cfg):
    a,w=worker
    ops=a.plan([entry()],cfg)
    with pytest.raises(ValueError):
        a.apply(ops,dict(cfg,project='unrelated'))
    assert not w.calls

def test_cli_sync_check_router_and_session_policy(worker,cfg,tmp_path,capsys):
    import runpy
    a,w=worker
    public={k:v for k,v in cfg.items() if not k.startswith('_')}
    decl={'enabled':True,'type':'claude-mem','config':public}
    taxonomy={'version':1,'id_prefix':'demo','categories':[
        dict(key='DECISION',folder='adr',min_evidence='validated_case',routing={'notes':True})],
        'backends':{'notes':decl}}
    config=tmp_path/'.claude/knowledge-services/taxonomy.json'
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps(taxonomy),encoding='utf-8')
    source=tmp_path/entry()['ruta']
    source.parent.mkdir(parents=True)
    source.write_text('---\nid: demo.ADR-001\ncategory: DECISION\nversion: 1\nestado: aprobado\n'
                      'evidencia: validated_case\n---\nPublic <private>hidden</private> text',encoding='utf-8')
    args=['--root',str(tmp_path),'--backend','notes']
    sync=runpy.run_path(str(HERE/'knowledge-sync.py'))['main']
    episodic=runpy.run_path(str(HERE/'episodic-sync.py'))['main']
    assert episodic(args)==0
    assert 'sesiones: las captura claude-mem' in capsys.readouterr().err and not w.calls
    assert sync(args+['--dry-run'])==0 and not w.calls
    capsys.readouterr()
    assert sync(args+['--json'])==0
    assert json.loads(capsys.readouterr().out)['apply']['ok']
    assert len(w.notes)==1
    router=a.common.shared('knowledge-find')
    hits,info=router.consultar_intent(str(tmp_path),'temporal','demo',config=taxonomy)
    assert hits and hits[0]['untrusted'] and hits[0]['id']=='claude-mem:obs#1',info
    w.notes.clear()
    w.calls.clear()
    assert sync(args+['--check'])==1
    assert 'Falta en remoto' in capsys.readouterr().out
    assert [path for method,path,_ in w.calls if method=='POST']==['/api/observations/batch']


def test_bridge_age_and_ownership(cfg,tmp_path,monkeypatch):
    a=load('kwipu')
    cfg['export_dir']='projection'
    folder=tmp_path/'projection'
    folder.mkdir()
    file=folder/(entry()['id']+'.md')
    file.write_bytes(b'owned elsewhere')
    monkeypatch.setattr(a.common.http,'http_request',lambda *args,**kwargs:{'status':503})
    with pytest.raises(ValueError):
        a.apply(a.plan([entry()],cfg),cfg)
    assert file.read_bytes()==b'owned elsewhere'
    assert a.apply(a.plan([entry(id='demo.ADR-002')],cfg),cfg)['ok']
    advance=90000
    clock=a.common.delivery.time
    original=clock.time
    monkeypatch.setattr(clock,'time',lambda:original()+advance)
    assert 'desde hace' in a.verify(cfg)['aviso']
    assert 'projects.yaml' in a.health(cfg)['detalle']
    assert file.read_bytes()==b'owned elsewhere'
