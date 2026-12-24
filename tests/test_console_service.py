"""Project inventory isolation and fairness share the real background reader budget."""
import importlib.util
import json
import os
from pathlib import Path
import threading
import time
from types import SimpleNamespace

import pytest

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/'skills/plugin-panel/scripts'

def load(name):
    spec=importlib.util.spec_from_file_location('service_test_'+name.replace('.','_'),SCRIPTS/name)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def memory_file(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='')
    os.utime(path, (946684800, 946684800))
    return path


@pytest.fixture
def memory_service(tmp_path):
    module = load('console_service.py')
    registry = load('console_workspaces.py')
    workspace = registry.Workspace('fixture', 'Memoria de prueba', tmp_path, ('codex',))
    service = module.Service({'fixture': workspace}, sessions=SimpleNamespace(close=lambda: None, errors={}, list=lambda _: []))
    yield service, module
    service.close()


def finish_memory_read(service):
    with service.reads.lock:
        threads = tuple(service.reads.threads)
    for thread in threads:
        thread.join(timeout=5)
        assert not thread.is_alive(), 'the synthetic snapshot must finish'
    return service.memory('fixture')


@pytest.fixture
def memory_sources(tmp_path):
    paths = {
        'approved': 'docs/knowledge/approved/adr/fixture.DECISION.cache.md',
        'legacy': 'docs/knowledge/adr/ADR-081.md',
        'candidate': 'docs/knowledge/candidates/pending/candidata.md',
        'journal': 'docs/knowledge/journal/2026-12-10-fixture.md',
    }
    memory_file(tmp_path, paths['approved'], '---\nid: fixture.DECISION.cache\nestado: aprobado\n'
                'version: 2\ncategory: DECISION\nevidencia: human_confirmed_rule\n---\n# Caché aprobada\n')
    memory_file(tmp_path, paths['legacy'], '---\nid: ADR-081\nestado: aceptada\n---\n# Caché heredada\n')
    memory_file(tmp_path, paths['candidate'], '---\ncategory: DECISION\n---\n# Caché propuesta\n')
    memory_file(tmp_path, paths['journal'], '---\nfecha: "2026-12-10"\nsession_id: "fixture"\n'
                'resumen: "Sesión de caché"\nfuente: "fixture"\n---\n\n## Resumen\n\nCaché.\n')
    return paths


def test_memory_snapshot_reports_relative_provenance(memory_service, memory_sources, tmp_path, monkeypatch):
    service, module = memory_service
    observed = '2026-12-11T10:00:00Z'
    monkeypatch.setattr(module.DATA, '_ahora', lambda: observed)
    service.memory('fixture')
    result = finish_memory_read(service)
    assert result['observed_at'] == observed
    assert result['status'] == 'ok' and result['issues'] == []
    assert result['freshness']['state'] == 'current'
    candidates = result['bandeja']['estados']['pending']['items']
    sessions = result['journal']['sesiones']
    rows = result['entradas'] + candidates + sessions
    assert {row.get('origen'): row.get('ruta') for row in rows} == memory_sources
    raw = json.dumps(result, ensure_ascii=False)
    assert str(tmp_path).replace('\\', '\\\\') not in raw and tmp_path.as_posix() not in raw
    assert '2000-01-01' not in raw


def test_memory_query_reports_freshness_and_result_budget(memory_service, memory_sources):
    service, _ = memory_service
    result = service.memory_query('fixture', {'operation': 'search', 'text': 'Caché', 'limit': 1})
    assert result['observed_at'].endswith('Z')
    assert result['status'] == 'partial' and result['complete'] is False
    assert 'result_budget' in result['issues']
    assert result.get('freshness', {}).get('state') == 'current'
    (row,) = result['entries']
    assert row['ruta'] == memory_sources[row['origen']]


def test_memory_snapshot_retains_original_read_after_failed_refresh(memory_service, memory_sources, monkeypatch):
    service, module = memory_service
    now = [100.0]
    service.reads.clock = lambda: now[0]
    service.memory('fixture')
    initial = finish_memory_read(service)
    assert initial['entradas'] and initial['freshness']['state'] == 'current'

    def failed(_root):
        raise OSError('synthetic read failure')

    monkeypatch.setattr(module.DATA, 'memoria', failed)
    now[0] += 60
    service.memory('fixture')
    result = finish_memory_read(service)
    assert result['status'] == 'partial' and result['complete'] is False
    assert result['entradas'] == initial['entradas'] and result['observed_at'] == initial['observed_at']
    assert result['freshness'] == {'state': 'refresh_failed', 'age_seconds': 60.0}
    assert any('refresh_failed' in str(issue) for issue in result['issues'])


def test_memory_reuses_only_stateless_readers_and_refreshes_data(memory_service, tmp_path, monkeypatch):
    service, module = memory_service
    helper = module.C.bundled('knowledge-view.py')
    monkeypatch.setattr(helper, 'time', SimpleNamespace(monotonic=lambda: 0.0))
    original = helper._load
    loads = []

    def recording(name):
        loads.append(name)
        return original(name)

    monkeypatch.setattr(helper, '_load', recording)
    for title in ('First', 'Second'):
        memory_file(tmp_path, 'docs/knowledge/adr/ADR-081.md',
                    f'---\nid: ADR-081\nestado: aceptada\n---\n# {title}\n')
        result = service.memory_query('fixture', {'operation': 'show', 'id': 'ADR-081'})
        assert title in result['selected']['texto']
        assert result['citations'] == {'status': 'ok', 'sessions': []}
    assert loads.count('local-read.py') == loads.count('redact.py') == 1
    assert loads.count('knowledge-find.py') == 2


def test_memory_citations_keep_deadline_on_warm_reads(memory_service, tmp_path, monkeypatch):
    _, module = memory_service
    helper = module.C.bundled('knowledge-view.py')
    now = [0.0]
    monkeypatch.setattr(helper, 'time', SimpleNamespace(monotonic=lambda: now[0]))
    assert helper.journal_citations(tmp_path, 'ADR-081')['status'] == 'ok'
    reader = helper._shared('local-read.py')
    original = reader.list_names

    def slow(*args, **kwargs):
        now[0] += helper.JOURNAL_MAX_SECONDS
        return original(*args, **kwargs)

    monkeypatch.setattr(reader, 'list_names', slow)
    assert helper.journal_citations(tmp_path, 'ADR-081') == {'status': 'incomplete', 'sessions': []}


def test_memory_detail_response_contains_clipped_text_and_citations_within_64_kib(memory_service, tmp_path, monkeypatch):
    service, module = memory_service
    # Exercise the byte limit independently of the journal's real-time deadline.
    helper = module.C.bundled('knowledge-view.py')
    monkeypatch.setattr(helper, 'time', SimpleNamespace(monotonic=lambda: 0.0))
    identifier = 'ADR-081'
    body = '🧪á' * (32 * 1024)
    memory_file(tmp_path, 'docs/knowledge/adr/ADR-081.md',
                f'---\nid: {identifier}\nestado: aceptada\n---\n# Caché\n\n{body}\n')
    result = service.memory_query('fixture', {'operation': 'show', 'id': identifier})
    assert 0 < len(module.C.encoded(result)) <= 64 * 1024
    assert result['selected']['id'] == identifier and '🧪á' in result['selected']['texto']
    assert len(result['selected']['texto']) < len(body)
    assert result['status'] == 'partial' and any(issue.endswith('_budget') for issue in result['issues'])
    assert result.get('citations') == {'status': 'ok', 'sessions': []}


def test_native_inventory_is_scoped_cached_for_all_three_runtimes(tmp_path,monkeypatch):
    registry=load('console_workspaces.py');module=load('console_service.py')
    project=registry.Workspace('one','One',tmp_path,('codex','claude-code','opencode'))
    service=module.Service({'one':project},sessions=SimpleNamespace(close=lambda:None))
    method=getattr(service,'native_sessions',None)
    assert callable(method), 'Native inventory endpoint is missing'
    calls=[];original=module.C.sibling
    def discover(workspace,**kwargs):
        calls.append(workspace.root)
        return {'status':'ok','complete':True,'sessions':[{'id':'external','title':'Scoped metadata'}],'observed_at':1}
    monkeypatch.setattr(module.C,'sibling',lambda name:SimpleNamespace(discover=discover) if name in ('console_codex.py','console_claude.py','console_opencode.py') else original(name))
    try:
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            value=method('one')
            if value['status']!='calculating':break
            time.sleep(.01)
        assert value['sessions'][0]['title']=='Scoped metadata'
        assert value['complete'] is True
        assert {p['runtime']:p['status'] for p in value['providers']}=={'codex':'ok','claude-code':'ok','opencode':'ok'}
        method('one');assert calls==[tmp_path,tmp_path,tmp_path]
        try:method('foreign')
        except ValueError:pass
        else:assert False,'Unregistered project accepted'
    finally:service.close()


def test_shutdown_closes_owned_inventory_peers_and_prevents_late_start(tmp_path,monkeypatch):
    module=load('console_service.py');service=module.Service({},sessions=SimpleNamespace(close=lambda:None))
    factory=getattr(service,'native_peer',None)
    assert callable(factory), 'Inventory process ownership is missing'
    closed=[]
    class FakePeer:
        def __init__(self,*args):pass
        def start(self):pass
        def close(self):closed.append(self)
    original=module.C.sibling
    monkeypatch.setattr(module.C,'sibling',lambda n:SimpleNamespace(JsonPeer=FakePeer) if n=='console_transport.py' else original(n))
    peer=factory([],tmp_path,lambda _:None);peer.start()
    service.close()
    assert peer in closed and not service.discovery_peers
    late=factory([],tmp_path,lambda _:None)
    try:late.start()
    except ValueError:pass
    else:assert False,'Process started after console shutdown'


def test_activity_execution_detail_uses_project_history_and_rejects_unknown_identity(tmp_path,monkeypatch):
    registry=load('console_workspaces.py');module=load('console_service.py')
    service=module.Service({'one':registry.Workspace('one','One',tmp_path,())},sessions=SimpleNamespace(close=lambda:None))
    method=getattr(service,'activity_run',None)
    assert callable(method), 'Activity execution details are missing'
    reads=[]
    monkeypatch.setattr(module.DATA,'activity_history',lambda root:(reads.append(root) or {'test':True},None))
    monkeypatch.setattr(module.DATA,'actividad_run',lambda history,key16,now: {'status':'ok','key16':key16,'run':{'role':'reviewer'},'eventos':[]} if key16=='a'*16 else None)
    try:
        assert method('one','a'*16)['run']['role']=='reviewer'
        for invalid in ('../outside','b'*16):
            try:method('one',invalid)
            except ValueError:pass
            else:assert False,'Unknown execution accepted'
        assert all(root==tmp_path for root in reads)
    finally:service.close()

def test_a_slow_catalog_cannot_reserve_all_readers_while_other_projects_wait(tmp_path,monkeypatch):
    registry=load('console_workspaces.py');module=load('console_service.py');workspaces={}
    for name in ['slow','fast-one','fast-two','fast-three','plan']:
        root=tmp_path/name;root.mkdir();workspaces[name]=registry.Workspace(name,name,root,())
    service=module.Service(workspaces,sessions=SimpleNamespace(close=lambda:None,errors={},list=lambda _:[]))
    release=threading.Event();started=threading.Event();original=module.C.sibling
    def inventory(_root,**kwargs):
        if Path(kwargs['project']).name=='slow':started.set();release.wait(timeout=5)
        return {'agents':[],'skills':[],'commands':[]}
    def sibling(name):
        return SimpleNamespace(build_inventory=inventory) if name=='build_panel.py' else original(name)
    monkeypatch.setattr(module.C,'sibling',sibling)
    try:
        service.catalog('slow');assert started.wait(timeout=2)
        for name in ['fast-one','fast-two','fast-three']:service.catalog(name)
        deadline=time.monotonic()+1.5;value={}
        while time.monotonic()<deadline:
            value=service.plans('plan')
            if value['status']=='not_found':break
            time.sleep(.01)
        assert value.get('status')=='not_found','unrelated plans waited behind a catalog mutex'
    finally:release.set();service.close()


def test_parallel_real_catalogs_keep_project_roots_and_metadata_separate(tmp_path):
    registry=load('console_workspaces.py');module=load('console_service.py');workspaces={}
    for name in ('one','two'):
        root=tmp_path/name;root.mkdir();workspace=registry.Workspace(name,name,root,())
        workspaces[name]=workspace
        agents=root/'.claude/agents';agents.mkdir(parents=True)
        (agents/('private-'+name+'.md')).write_text('---\nname: private-'+name+'\ndescription: '+str(workspace.root)+'\n---\n\nBODY MUST NOT BE EXPORTED\n',encoding='utf-8')
    service=module.Service(workspaces,sessions=SimpleNamespace(close=lambda:None,errors={},list=lambda _:[]))
    try:
        for name in workspaces:service.catalog(name)
        deadline=time.monotonic()+15;values={}
        while time.monotonic()<deadline:
            values={name:service.catalog(name) for name in workspaces}
            if all(value.get('extensions') for value in values.values()):break
            time.sleep(.05)
        for name,value in values.items():
            raw=json.dumps(value)
            assert value.get('extensions'),value.get('status')
            assert [p['name'] for p in value['extensions']['pieces']]==['private-'+name]
            assert str(workspaces[name].root) not in raw and 'BODY MUST NOT BE EXPORTED' not in raw
    finally:service.close()


LEDGER_FIXTURE = """# Fixture

> Ledger canónico.

## Resumen de progreso

| Fase | Completadas | Total | Progreso |
|---|---|---|---|
| Fase 1 — Fixture | 0 | 1 | 0.0% |
| **TOTAL** | **0** | **1** | **0.0%** |

## Fase 1 — Fixture

**Estado**: borrador · **Est.**: 1h

### T-03 — {title}

- **Estado**: borrador

**Criterios de aceptación**
- [x] Verified.
"""


def transitions_service(tmp_path, folders, rows=None, raw=None, index=None):
    import hashlib
    registry=load('console_workspaces.py');module=load('console_service.py')
    for folder,title in folders.items():
        path=tmp_path/'docs'/'roadmap'/folder/'tasks.md';path.parent.mkdir(parents=True)
        path.write_text(LEDGER_FIXTURE.replace('{title}',title),encoding='utf-8')
    state=tmp_path/'.ledger-write';state.mkdir()
    now=time.time()
    built=[{'schema_version':1,'event':'task.transition','plan':slug if slug=='f'*16 else hashlib.sha256(slug.encode()).hexdigest()[:16],
            'task':'T-03','from':'borrador','to':'en-progreso','runtime':'claude','role':'implementer',
            'source':'usage-meter','observed_at':now-position} for position,slug in enumerate(rows or [])]
    (state/'task-transitions.json').write_text(raw if raw is not None else json.dumps(built),encoding='utf-8')
    if index is not None:(state/'task-plans.json').write_text(json.dumps(index),encoding='utf-8')
    service=module.Service({'one':registry.Workspace('one','One',tmp_path,())},sessions=SimpleNamespace(close=lambda:None))
    return service,module


def test_a_transition_resolves_to_the_initiative_and_task_title_of_its_own_plan(tmp_path):
    service,_=transitions_service(tmp_path,{'2026-12-01-alpha':'Primera tarea','2026-12-02-beta':'Otra tarea'},
                                  rows=['2026-12-01-alpha','2026-12-02-beta'])
    try:
        value=service.activity('one')
        rows={row['iniciativa']:row for row in value['task_transitions']}
        assert rows['2026-12-01-alpha']['titulo']=='Primera tarea'
        assert rows['2026-12-02-beta']['titulo']=='Otra tarea'
        assert all(row['plan_estado']=='resuelto' and len(row['plan_id'])==16 for row in rows.values())
        assert value['task_transitions_status']=='ok'
    finally:service.close()


def test_activity_lists_the_portfolio_once_per_poll(tmp_path, monkeypatch):
    folders = {'2026-12-01-alpha': 'Primera tarea', '2026-12-02-beta': 'Otra tarea'}
    service, module = transitions_service(tmp_path, folders, rows=list(folders))
    repeated = []
    original = module.DATA._carpeta
    def resolve(*args):
        repeated.append(args[1])
        return original(*args)
    monkeypatch.setattr(module.DATA, '_carpeta', resolve)
    try:
        rows = service.activity('one')['task_transitions']
        assert {row['titulo'] for row in rows} == set(folders.values())
        assert not repeated
    finally:
        service.close()


def test_an_index_entry_for_an_existing_folder_resolves_its_plan(tmp_path):
    import hashlib
    slug='2026-12-01-alpha'
    service,_=transitions_service(tmp_path,{slug:'Primera tarea'},rows=[slug],
                                  index={hashlib.sha256(slug.encode()).hexdigest()[:16]:slug})
    try:
        row=service.activity('one')['task_transitions'][0]
        assert (row['iniciativa'],row['plan_estado'])==(slug,'resuelto')
    finally:service.close()


def test_a_hash_that_matches_no_folder_is_an_unidentified_plan_without_guessing(tmp_path):
    service,_=transitions_service(tmp_path,{'2026-12-01-alpha':'Primera tarea'},rows=['f'*16])
    try:
        row=service.activity('one')['task_transitions'][0]
        assert row['plan_estado']=='sin_identificar'
        assert row['iniciativa'] is None and row['plan_id'] is None and row['titulo'] is None
    finally:service.close()


def test_an_index_naming_a_folder_that_is_not_in_this_workspace_is_unidentified(tmp_path):
    import hashlib
    slug='2026-12-09-elsewhere'
    service,_=transitions_service(tmp_path,{'2026-12-01-alpha':'Primera tarea'},rows=[slug],
                                  index={hashlib.sha256(slug.encode()).hexdigest()[:16]:slug})
    try:
        row=service.activity('one')['task_transitions'][0]
        assert (row['plan_estado'],row['iniciativa'])==('sin_identificar',None)
    finally:service.close()


def test_an_unreadable_transitions_file_is_reported_and_an_absent_one_is_not(tmp_path):
    service,_=transitions_service(tmp_path,{},raw='{broken')
    try:
        value=service.activity('one')
        assert value['task_transitions']==[] and value['task_transitions_status']=='unreadable'
    finally:service.close()
    other=tmp_path/'second';other.mkdir()
    registry=load('console_workspaces.py');module=load('console_service.py')
    service=module.Service({'two':registry.Workspace('two','Two',other,())},sessions=SimpleNamespace(close=lambda:None))
    try:
        value=service.activity('two')
        assert value['task_transitions']==[] and value['task_transitions_status']=='ok'
    finally:service.close()



def discovery_steps(tmp_path,monkeypatch,titles):
    """Runs one discovery per title with a provider that renews its observation hour on every read."""
    registry=load('console_workspaces.py');module=load('console_service.py');snapshots=load('console_snapshots.py')
    project=registry.Workspace('one','One',tmp_path,('codex',))
    service=module.Service({'one':project},sessions=SimpleNamespace(close=lambda:None))
    clock=[1000.0]
    service.discovery_reads=snapshots.Snapshots(clock=lambda:clock[0])
    reads=[];original=module.C.sibling
    def discover(workspace,**kwargs):
        reads.append(1)
        return {'status':'ok','complete':True,'sessions':[{'id':'external','title':titles[min(len(reads),len(titles))-1]}],
                'observed_at':5000.0+len(reads),'reason':None}
    monkeypatch.setattr(module.C,'sibling',lambda name:SimpleNamespace(discover=discover) if name=='console_codex.py' else original(name))
    waits=[]
    try:
        for _ in titles:
            clock[0]+=500
            service.native_sessions('one')
            for thread in tuple(service.discovery_reads.threads):thread.join(timeout=5)
            waits.append(service.native_age['one'])
    finally:service.close()
    return waits


def test_espera_progresiva_climbs_when_only_the_observation_hour_renews(tmp_path,monkeypatch):
    assert discovery_steps(tmp_path,monkeypatch,['same']*5)==[15,30,60,120,120]


def test_espera_progresiva_returns_to_fifteen_seconds_when_the_threads_really_change(tmp_path,monkeypatch):
    assert discovery_steps(tmp_path,monkeypatch,['same','same','same','other','other'])==[15,30,60,15,30]



def test_memory_keeps_the_failure_flag_while_the_retry_after_a_failed_refresh_runs(memory_service, memory_sources, monkeypatch):
    service, module = memory_service
    now = [100.0]
    service.reads.clock = lambda: now[0]
    service.memory('fixture')
    initial = finish_memory_read(service)
    original = module.DATA.memoria
    monkeypatch.setattr(module.DATA, 'memoria', lambda _root: (_ for _ in ()).throw(OSError('synthetic read failure')))
    now[0] += 60
    service.memory('fixture')
    assert finish_memory_read(service)['freshness']['state'] == 'refresh_failed'
    release = threading.Event()

    def slow(root):
        release.wait(timeout=5)
        return original(root)

    monkeypatch.setattr(module.DATA, 'memoria', slow)
    now[0] += 60
    during = service.memory('fixture')
    try:
        assert during['freshness']['state'] == 'refreshing'
        assert during['freshness'].get('after_failure') is True
        assert any('refresh_failed' in str(issue) for issue in during['issues'])
        assert during['observed_at'] == initial['observed_at']
    finally:
        release.set()
    recovered = finish_memory_read(service)
    assert recovered['status'] == 'ok' and not any('refresh_failed' in str(issue) for issue in recovered['issues'])
    assert 'after_failure' not in recovered['freshness']


SECRET_TITLE = 'Fuga ghp_abcdefghijklmnopqrstuvwxyz0123456789 en ' + str(Path.home() / 'secreto')


def test_a_task_title_in_a_transition_is_redacted_like_the_one_in_the_plan_view(tmp_path):
    slug = '2026-12-01-alpha'
    service, _ = transitions_service(tmp_path, {slug: SECRET_TITLE}, rows=[slug])
    try:
        row = service.activity('one')['task_transitions'][0]
        plan = service.plan('one', row['plan_id'])
        expected = [task['titulo'] for task in plan['tareas'] if task['id'] == 'T-03'][0]
        assert 'ghp_' not in expected and row['titulo'] == expected
        assert 'ghp_abcdef' not in json.dumps(service.activity('one'))
        assert Path.home().name not in json.dumps(service.activity('one'))
    finally:
        service.close()


def counting_plan(module, monkeypatch):
    calls = []
    real = module.DATA._plan_de

    def counted(digest, slug, view):
        calls.append(digest)
        return real(digest, slug, view)

    monkeypatch.setattr(module.DATA, '_plan_de', counted)
    return calls


def test_a_second_poll_without_changes_does_not_project_the_ledgers_again(tmp_path, monkeypatch):
    slugs = ['2026-12-01-alpha', '2026-12-02-beta', '2026-12-03-gamma']
    service, module = transitions_service(tmp_path, {slug: 'Tarea ' + slug for slug in slugs}, rows=slugs)
    calls = counting_plan(module, monkeypatch)
    try:
        first = service.activity('one')['task_transitions']
        assert len(calls) == 3 and all(row['titulo'] for row in first)
        service.activity('one')
        service.activity('one')
        assert len(calls) == 3
    finally:
        service.close()


def test_a_ledger_that_changes_is_read_again_by_the_next_poll(tmp_path, monkeypatch):
    slug = '2026-12-01-alpha'
    service, module = transitions_service(tmp_path, {slug: 'Titulo viejo'}, rows=[slug])
    calls = counting_plan(module, monkeypatch)
    try:
        assert service.activity('one')['task_transitions'][0]['titulo'] == 'Titulo viejo'
        path = tmp_path / 'docs' / 'roadmap' / slug / 'tasks.md'
        path.write_text(path.read_text(encoding='utf-8').replace('Titulo viejo', 'Titulo nuevo y mas largo'), encoding='utf-8')
        assert service.activity('one')['task_transitions'][0]['titulo'] == 'Titulo nuevo y mas largo'
        assert len(calls) == 2
    finally:
        service.close()


def test_many_plans_only_project_the_ledgers_of_the_rows_the_console_shows(tmp_path, monkeypatch):
    slugs = ['2026-12-%02d-plan%03d' % (1 + index % 28, index) for index in range(128)]
    service, module = transitions_service(tmp_path, {slug: 'Tarea ' + slug for slug in slugs}, rows=slugs)
    calls = counting_plan(module, monkeypatch)
    try:
        started = time.monotonic()
        value = service.activity('one')
        assert len(calls) <= 20
        assert len(value['task_transitions']) == 128
        assert all(row['plan_estado'] == 'resuelto' for row in value['task_transitions'])
        service.activity('one')
        assert len(calls) <= 20
        assert time.monotonic() - started < 25
    finally:
        service.close()


def test_a_transitions_file_with_only_blanks_counts_as_empty_without_a_warning(tmp_path):
    for content in ('', '   ', '\n\n \r\n'):
        folder = tmp_path / ('case%d' % len(content))
        folder.mkdir()
        service, _ = transitions_service(folder, {}, raw=content)
        try:
            value = service.activity('one')
            assert value['task_transitions'] == [] and value['task_transitions_status'] == 'ok'
        finally:
            service.close()


def catalog_for(tmp_path, pieces):
    registry = load('console_workspaces.py')
    module = load('console_service.py')
    for relative, text in pieces.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    service = module.Service({'one': registry.Workspace('one', 'One', tmp_path, ())}, sessions=SimpleNamespace(close=lambda: None))
    try:
        service.catalog('one')
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            for thread in tuple(service.reads.threads):
                thread.join(timeout=5)
            value = service.catalog('one')
            if value.get('status') != 'calculating':
                return value
        raise AssertionError('the catalog did not settle')
    finally:
        service.close()


def test_a_name_conflict_reaches_the_client_with_the_scope_environment_and_relative_source_of_every_piece(tmp_path):
    value = catalog_for(tmp_path, {
        '.claude/skills/tdd/SKILL.md': '---\nname: tdd\ndescription: mi tdd\n---\ncuerpo\n',
        '.claude/commands/tdd.md': '---\ndescription: mi comando\n---\ncuerpo\n'})
    conflicts = value['extensions']['conflicts']
    invocable = [c for c in conflicts if c['kind'] == 'invocable' and c['name'] == 'tdd' and 'bundled_source' in c][0]
    origins = invocable['procedencias']
    assert len(origins) == len(invocable['ids']) + 1 >= 3
    assert {o['ambito'] for o in origins} == {'bundle', 'project'}
    assert all(set(o) == {'ambito', 'entorno', 'fuente'} and o['entorno'] for o in origins)
    assert any(o['ambito'] == 'bundle' and o['fuente'] == 'skills/tdd/SKILL.md' for o in origins)
    assert str(tmp_path) not in json.dumps(value)


def test_the_conflict_keys_that_already_existed_keep_their_names(tmp_path):
    value = catalog_for(tmp_path, {'.claude/skills/tdd/SKILL.md': '---\nname: tdd\ndescription: x\n---\ncuerpo\n'})
    conflict = value['extensions']['conflicts'][0]
    assert {'runtime', 'kind', 'name', 'ids', 'resolution'} <= set(conflict)
    assert conflict['bundled_source'] == 'skills/tdd/SKILL.md'


def failing_then_working_catalog(tmp_path, monkeypatch):
    registry = load('console_workspaces.py')
    module = load('console_service.py')
    service = module.Service({'one': registry.Workspace('one', 'One', tmp_path, ())}, sessions=SimpleNamespace(close=lambda: None))
    clock = [1000.0]
    service.reads.clock = lambda: clock[0]
    state = {'calls': 0, 'works': False}

    def build_inventory(*args, **kwargs):
        state['calls'] += 1
        if not state['works']:
            raise OSError('synthetic read failure')
        return {'status': 'ok', 'complete': True, 'agents': [], 'skills': [], 'commands': []}

    original = module.C.sibling
    monkeypatch.setattr(module.C, 'sibling', lambda name: SimpleNamespace(build_inventory=build_inventory) if name == 'build_panel.py' else original(name))

    def settle():
        for thread in tuple(service.reads.threads):
            thread.join(timeout=5)

    return service, clock, state, settle


def test_volver_a_consultar_recomputes_a_failed_catalog_through_the_real_cache_without_waiting_a_minute(tmp_path, monkeypatch):
    service, clock, state, settle = failing_then_working_catalog(tmp_path, monkeypatch)
    try:
        service.catalog('one');settle()
        assert service.catalog('one')['status'] == 'unavailable' and state['calls'] == 1
        clock[0] += 5
        service.catalog('one');settle()
        assert state['calls'] == 1, 'the ordinary read still waits for its age'
        state['works'] = True
        service.catalog('one', force=True);settle()
        assert state['calls'] == 2
        assert service.catalog('one')['status'] == 'ok'
    finally:
        service.close()


def test_forcing_the_catalog_keeps_a_minimum_interval_and_the_thread_cap(tmp_path, monkeypatch):
    service, clock, state, settle = failing_then_working_catalog(tmp_path, monkeypatch)
    try:
        service.catalog('one');settle()
        for _ in range(20):
            service.catalog('one', force=True)
        settle()
        assert state['calls'] == 1, 'repeated forcing within the minimum interval reads again'
        clock[0] += 3
        service.catalog('one', force=True);settle()
        assert state['calls'] == 2
        assert len(service.reads.threads) <= 4
    finally:
        service.close()


def test_the_ledger_view_helper_is_loaded_once_per_process(tmp_path):
    module = load('panel_data.py')
    first = module._load_ledger_view()
    assert module._load_ledger_view() is first


def native_service(tmp_path):
    registry = load('console_workspaces.py')
    module = load('console_service.py')
    snapshots = load('console_snapshots.py')
    service = module.Service({'one': registry.Workspace('one', 'One', tmp_path, ('codex',))}, sessions=SimpleNamespace(close=lambda: None))
    clock = [1000.0]
    service.discovery_reads = snapshots.Snapshots(clock=lambda: clock[0])
    return service, module, clock


def test_a_provider_that_fails_keeps_the_time_of_its_last_good_reading(tmp_path, monkeypatch):
    service, module, clock = native_service(tmp_path)
    answers = [{'status': 'ok', 'complete': True, 'sessions': [], 'observed_at': 5000.0, 'reason': None},
               {'status': 'unavailable', 'complete': False, 'sessions': [], 'observed_at': 6000.0, 'reason': 'x'}]
    original = module.C.sibling
    monkeypatch.setattr(module.C, 'sibling', lambda name: SimpleNamespace(discover=lambda workspace, **kw: answers.pop(0)) if name == 'console_codex.py' else original(name))
    try:
        seen = []
        for _ in range(2):
            clock[0] += 500
            service.native_sessions('one')
            for thread in tuple(service.discovery_reads.threads):
                thread.join(timeout=5)
            seen.append(service.native_sessions('one')['providers'][0])
        assert seen[0]['observed_at'] == 5000.0
        assert seen[1]['status'] == 'unavailable' and seen[1]['observed_at'] == 5000.0
    finally:
        service.close()


def test_a_provider_that_never_read_well_reports_no_reading_time(tmp_path, monkeypatch):
    service, module, clock = native_service(tmp_path)
    original = module.C.sibling
    monkeypatch.setattr(module.C, 'sibling', lambda name: SimpleNamespace(discover=lambda workspace, **kw: {'status': 'unavailable', 'complete': False, 'sessions': [], 'observed_at': 6000.0, 'reason': 'x'}) if name == 'console_codex.py' else original(name))
    try:
        clock[0] += 500
        service.native_sessions('one')
        for thread in tuple(service.discovery_reads.threads):
            thread.join(timeout=5)
        assert 'observed_at' not in service.native_sessions('one')['providers'][0]
    finally:
        service.close()

def test_home_can_refresh_portfolio_on_its_first_poll(memory_service, monkeypatch):
    service, module = memory_service
    tick = [0.0]
    calls = []
    service.reads.clock = lambda: tick[0]
    def portfolio(root):
        calls.append(tick[0])
        return {'status': 'ok', 'complete': True, 'iniciativas': [], 'totales': {}}
    monkeypatch.setattr(module.DATA, 'cartera', portfolio)
    for now in (0, 1, 2):
        tick[0] = now
        service.plans('fixture')
        with service.reads.lock:
            threads = tuple(service.reads.threads)
        for thread in threads:
            thread.join(timeout=5)
            assert not thread.is_alive()
    assert calls == [0, 2]
