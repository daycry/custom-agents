"""Opt-in plan controller renders text and never consumes a receipt."""
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import types

from panel_render import pagina

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/plugin-panel/scripts/build_panel.py'
DATA = {'counts': dict.fromkeys(('agents', 'skills', 'commands', 'tools', 'hooks'), 0),
        'agents': [], 'skills': [], 'commands': [], 'tools': [], 'hooks': [],
        'runtimes': {}, 'memory': {}, 'warnings': [], 'workflow': {'roles': {}}}

@pytest.fixture
def panel():
    spec = importlib.util.spec_from_file_location('review_builder', SCRIPT)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def test_review_is_explicit_live_only(panel):
    for kwargs in ({}, {'live': True}, {'review_enabled': True}):
        output = pagina(panel, DATA, 'plan', **kwargs)
        assert 'id="plan-review"' not in output and 'api/review/' not in output and 'panel-review.js' not in output
    output = pagina(panel, DATA, 'plan', live=True, review_enabled=True)
    assert 'src="assets/panel-review.js"' in output
    for identity in ('plan-review', 'review-status', 'review-sections', 'review-save', 'review-approve',
                     'review-changes', 'review-refresh', 'review-close', 'review-open', 'review-version',
                     'review-feedback', 'review-feedback-history', 'review-original', 'review-original-box'):
        assert 'id="'+identity+'"' in output
    assert 'aria-live="polite"' in output
    assert '@@' not in output

def test_missing_review_asset_degrades_only_requested_review(panel, tmp_path, monkeypatch):
    import shutil as _shutil
    copy = tmp_path / 'assets'
    _shutil.copytree(SCRIPT.parents[1] / 'assets', copy)
    (copy / 'panel-review.js').unlink()
    pages = panel._load_pages()
    monkeypatch.setattr(pages, 'ASSETS_DIR', copy)
    with pytest.raises(ValueError,match='bundled review panel asset unavailable'):
        pages.cargar_assets('servido', review=True)
    files, _, _ = pages.cargar_assets('servido')
    assert 'assets/panel-review.js' not in files and 'assets/panel-live.js' in files
    assert 'id="plan-review"' not in pagina(panel, DATA, 'plan', live=True)
    assert 'api/review/' not in pagina(panel, DATA, 'plan', review_enabled=True)

@pytest.mark.parametrize('argv', [ ['--review-initiative','docs/roadmap/2026-10-09-example'],
    ['--serve','--project','synthetic','--review-initiative','docs/roadmap/2026-10-09-example'],
    ['--serve','--project','synthetic','--review-state-root','synthetic/.claude/plan-review']])
def test_cli_requires_paired_explicit_review_scope(panel, argv):
    with pytest.raises(SystemExit) as error: panel.main(argv)
    assert error.value.code == 2

@pytest.mark.parametrize('gate', [None, 'requested-review', 'plan-ok'])
def test_cli_explicit_gate_selection(panel, monkeypatch, gate):
    calls = []
    monkeypatch.setattr(panel, 'build_inventory', lambda *args, **kwargs: DATA)
    monkeypatch.setattr(panel, '_load_server', lambda: types.SimpleNamespace(
        run=lambda *args, **kwargs: calls.append(kwargs) or 0))
    argv = ['--serve','--project','synthetic','--review-initiative','docs/roadmap/2026-10-09-example',
            '--review-state-root','synthetic/.claude/plan-review']
    if gate is not None: argv += ['--review-gate-key',gate]
    assert panel.main(argv) == 0
    assert calls[0]['review_selection']['gate_key'] == (gate or 'requested-review')

@pytest.mark.parametrize('argv', [['--review-gate-key','arbitrary'], ['--review-gate-key','plan-ok'],
    ['--serve','--project','synthetic','--review-gate-key','plan-ok']])
def test_cli_gate_rejects_arbitrary_or_unselected_scope(panel, argv):
    with pytest.raises(SystemExit) as error: panel.main(argv)
    assert error.value.code == 2

HARNESS = r'''
const assert=require('node:assert/strict');
class Element {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.events={};this.value='';this.hidden=false;this.disabled=false;this.dataset={};this._text='';}
 set textContent(value){this._text=String(value);this.children=[];}
 get textContent(){return this._text+this.children.map(x=>x.textContent).join('');}
 set innerHTML(value){throw Error('Untrusted HTML assignment');}
 append(...nodes){this.children.push(...nodes);}
 replaceChildren(...nodes){this.children=[];this._text='';this.append(...nodes);}
 addEventListener(type,callback){this.events[type]=callback;}
 setAttribute(key,value){this[key]=value;}
 focus(){this.focused=true;}
}
const ids={};for(const id of ['plan-review','review-status','review-sections','review-save','review-approve','review-changes','review-refresh','review-close','review-open','review-version','review-metadata','review-feedback','review-feedback-history','review-original','review-original-box'])ids[id]=new Element();
ids['plan-review'].dataset.reviewId='a'.repeat(64);
const docEvents={};global.document={hidden:false,getElementById:id=>ids[id],createElement:tag=>new Element(tag),addEventListener:(type,callback)=>docEvents[type]=callback};
let seq=0;const timers=new Map();global.setTimeout=(callback,delay)=>{timers.set(++seq,{callback,delay});return seq;};global.clearTimeout=id=>timers.delete(id);
const requests=[];global.fetch=(url,options)=>new Promise((resolve,reject)=>requests.push({url,options,resolve,reject}));
const version={raw_sha256:'b'.repeat(64),view_sha256:'c'.repeat(64),view_version:'plan-text-v1'};
const section={section_id:'d'.repeat(64),title:'<script>alert(1)</script>',level:1,text:'[click](https://evil.test) ![img](x) <img src=x onerror=alert(1)> 🚀'};
const review=(overrides={})=>Object.assign({review_id:'a'.repeat(64),initiative:'docs/roadmap/2026-10-09-example',artifact:'improvement-plan.md',gate_key:'plan-ok',version,current_version:version,revision:0,state:'pendiente',created_at:'2026-10-09T10:00:00Z',observed_at:'2026-10-09T10:00:01Z',consumer_registration:null,draft_comments:[],decision:null,delivery:null,ack:null,validity:'current',complete:true,redacted:false,controls_sanitized:false,sections:[section]},overrides.feedback && overrides.feedback.results.length ? {state:'consumida',decision:{decision_id:'e'.repeat(64),choice:'request_changes',comments:[{comment_id:'one',section_id:'d'.repeat(64),text:'Change scope'}],submitted_at:'2026-10-09T10:00:02Z'},delivery:{delivery_id:'c'.repeat(64),delivered_at:'2026-10-09T10:00:02Z'},ack:{decision_id:'e'.repeat(64),delivery_id:'c'.repeat(64),consumed_at:'2026-10-09T10:00:02Z'}} : {},overrides);
const envelope=(overrides={},status='ok')=>({schema_version:1,status,reason:null,review:review(overrides)});
const settle=async()=>{for(let i=0;i<12;i++)await Promise.resolve();};
const resolve=async(data,index=requests.length-1)=>{requests[index].resolve({ok:true,json:async()=>data});await settle();};
const timer=delay=>{const found=[...timers].find(([,v])=>v.delay===delay);assert.ok(found,'timer '+delay);timers.delete(found[0]);found[1].callback();};
const textarea=()=>ids['review-sections'].children[0].children.find(x=>x.tagName==='textarea');
const feedback=(text='Changed <img src=x onerror=alert(1)> safely')=>({schema_version:1,results:[{result_id:'1111111111111111111111111111111111111111111111111111111111111111',comment_id:'one',section_id:'d'.repeat(64),supersedes_result_id:null,disposition:'addressed',response_text:text,text_flags:{redacted:false,controls_sanitized:false},producer:{caller_id:'owned',runtime:'codex',actor_id:null,identity_basis:'declared'},recorded_at:'2026-10-09T10:00:03Z',artifact_observation:{status:'available',version,observed_at:'2026-10-09T10:00:03Z'}}],verifications:[]});
const oldFeedback=()=>({schema_version:1,complete:true,reviews:[{review_id:'f'.repeat(64),version,created_at:'2026-10-09T10:00:00Z',revision:4,state:'consumida',decision_id:'e'.repeat(64),delivery_id:'c'.repeat(64),consumed_at:'2026-10-09T10:00:02Z',comments:[{comment_id:'one',section_id:'d'.repeat(64),text:'Old comment'}],feedback:feedback('Historical response')}]});
'''

SCENARIOS = {
 'exact_view_is_approved_as_before': "await resolve(envelope({exact:true}));assert.equal(ids['review-approve'].disabled,false);assert.equal(ids['review-original'].hidden,true);",
 'hidden_view_needs_its_original': "await resolve(envelope({exact:false,redacted:true}));assert.equal(ids['review-approve'].disabled,true);assert.equal(ids['review-changes'].disabled,false);assert.equal(ids['review-original'].hidden,false);assert.match(ids['review-status'].textContent,/texto exacto/i);ids['review-original'].events.click();assert.ok(requests[1].url.endsWith('/original'));assert.equal(requests[1].options.cache,'no-store');assert.deepEqual(JSON.parse(requests[1].options.body),{version});const text='token=SECRETO <img src=x>\\nfin';await resolve({schema_version:1,status:'ok',reason:null,review_id:'a'.repeat(64),version,text,receipt:'9'.repeat(64)});const box=ids['review-original-box'];assert.equal(box.hidden,false);assert.equal(box.focused,true);assert.ok(box.children.some(x=>x.tagName==='pre'&&x.textContent===text));assert.match(box.textContent,/puede contener/i);assert.equal(ids['review-approve'].disabled,false);ids['review-approve'].events.click();assert.equal(JSON.parse(requests[2].options.body).receipt,'9'.repeat(64));await resolve(envelope({sections:undefined,exact:undefined,revision:1,decision:{decision_id:'e'.repeat(64),choice:'approve',comments:[],submitted_at:'2026-10-09T10:00:02Z'}}));assert.equal(box.children.length,0);assert.equal(box.hidden,true);",
 'original_leaves_the_page_on_close_and_new_version': "await resolve(envelope({exact:false}));ids['review-original'].events.click();await resolve({schema_version:1,status:'ok',reason:null,review_id:'a'.repeat(64),version,text:'SECRETO',receipt:'9'.repeat(64)});timer(5000);await resolve(envelope({sections:undefined,exact:undefined}));assert.ok(ids['review-original-box'].textContent.includes('SECRETO'),'a poll keeps it');ids['review-close'].events.click();assert.equal(ids['review-original-box'].children.length,0);ids['review-open'].events.click();assert.equal(ids['review-approve'].disabled,true);",
 'original_refused_says_why': "await resolve(envelope({exact:false}));ids['review-original'].events.click();await resolve({schema_version:1,status:'unavailable',reason:'response_budget',review:null});assert.equal(ids['review-approve'].disabled,true);assert.equal(ids['review-changes'].disabled,false);assert.match(ids['review-status'].textContent,/demasiado largo/i);",
 'feedback_readonly_declared': "await resolve(envelope({feedback:feedback(),feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.match(ids['review-feedback'].textContent,/atendido.*declarado|declarado.*atendido/i);assert.ok(ids['review-feedback'].textContent.includes('<img src=x'));assert.match(ids['review-feedback'].textContent,/sin verificación humana/i);assert.match(ids['review-feedback'].textContent,/identidad.*declarada/i);assert.equal(requests.length,1);",
 'feedback_poll_preserves_edit_and_node': "await resolve(envelope({feedback:{schema_version:1,results:[],verifications:[]},feedback_history:oldFeedback()}));const edit=textarea();edit.value='Draft';edit.focus();const node=ids['review-feedback-history'].children[0];assert.ok(node,'result node must exist');timer(5000);await resolve(envelope({sections:undefined,feedback:{schema_version:1,results:[],verifications:[]},feedback_history:oldFeedback()}));assert.equal(textarea(),edit);assert.equal(edit.value,'Draft');assert.equal(ids['review-feedback-history'].children[0],node);",
 'historical_feedback_does_not_attach_current': "await resolve(envelope({feedback:{schema_version:1,results:[],verifications:[]},feedback_history:oldFeedback()}));assert.ok(!ids['review-feedback'].textContent.includes('Historical response'));assert.ok(ids['review-feedback-history'].textContent.includes('Historical response'));assert.ok(ids['review-feedback-history'].textContent.includes('f'.repeat(64)));assert.match(ids['review-feedback-history'].textContent,/versión.*histórica|histórica.*versión/i);",
 'feedback_visible_without_canonical_sections': "await resolve(envelope({validity:'unavailable',complete:false,current_version:null,redacted:null,controls_sanitized:null,sections:[],feedback:feedback(),feedback_history:oldFeedback()},'unavailable'));assert.ok(ids['review-feedback'].textContent.includes('Changed <img'));assert.ok(ids['review-feedback-history'].textContent.includes('Historical response'));assert.equal(ids['review-approve'].disabled,true);",
 'feedback_missing_extension_is_not_verified_empty': "await resolve(envelope());assert.match(ids['review-feedback'].textContent,/resultados no disponibles en este bundle/i);",
 'feedback_invalid_projection_disables_actions': "const f=feedback();f.results[0].producer.identity_basis='native_observed';await resolve(envelope({feedback:f,feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.equal(ids['review-approve'].disabled,true);assert.equal(ids['review-sections'].children.length,0);assert.ok(!ids['review-feedback'].textContent.includes('Changed <img'));",
 'feedback_error_retains_last_snapshot': "await resolve(envelope({feedback:feedback(),feedback_history:oldFeedback()}));timer(5000);requests[1].reject(Error('private'));await settle();assert.ok(ids['review-feedback'].textContent.includes('Changed <img'));assert.ok(ids['review-feedback-history'].textContent.includes('Historical response'));assert.match(ids['review-status'].textContent,/última vista|actualizar/i);",
 'feedback_annotation_optional_not_gate': "const f=feedback();f.verifications=[{verification_id:'4444444444444444444444444444444444444444444444444444444444444444',result_id:'1111111111111111111111111111111111111111111111111111111111111111',comment_id:'one',section_id:'d'.repeat(64),assessment:'confirmed',note:'Previously instructed human check',text_flags:{redacted:false,controls_sanitized:false},basis:'human_instruction_declared',producer:{caller_id:'owned',runtime:'codex',actor_id:null,identity_basis:'declared'},recorded_at:'2026-10-09T10:00:04Z'}];await resolve(envelope({feedback:f,feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.match(ids['review-feedback'].textContent,/confirmada.*declarada|declarada.*confirmada/i);assert.ok(ids['review-feedback'].textContent.includes('Previously instructed human check'));assert.equal(requests.length,1);",
 'close_blocked_during_submit': "await resolve(envelope());ids['review-approve'].events.click();assert.equal(ids['review-close'].disabled,true);ids['review-close'].events.click();assert.equal(ids['review-sections'].hidden,false,'guard must reject close during submitted POST');assert.ok(!/cerrada sin decidir/i.test(ids['review-status'].textContent));assert.equal(requests.length,2);assert.equal(requests[1].options.signal.aborted,false);await resolve(envelope({revision:1,decision:{decision_id:'e'.repeat(64),choice:'approve',comments:[],submitted_at:'2026-10-09T10:00:02Z'}}));assert.equal(ids['review-close'].disabled,false);ids['review-close'].events.click();assert.match(ids['review-status'].textContent,/decisión.*registrada.*aprobación/i);assert.match(ids['review-status'].textContent,/pendiente|pendiente de consumo/i);assert.ok(!/sin decidir/i.test(ids['review-status'].textContent));",
 'close_blocked_during_comments': "await resolve(envelope());textarea().value='Draft';ids['review-save'].events.click();assert.equal(ids['review-close'].disabled,true);ids['review-close'].events.click();assert.equal(ids['review-sections'].hidden,false);assert.equal(requests[1].options.signal.aborted,false);await resolve(envelope({revision:1,draft_comments:[{comment_id:'comment-0',section_id:'d'.repeat(64),text:'Draft'}]}));assert.equal(ids['review-close'].disabled,false);ids['review-close'].events.click();assert.equal(ids['review-sections'].hidden,true);assert.match(ids['review-status'].textContent,/cerrar no crea.*decisión/i);assert.equal(requests.length,2);",
 'close_blocked_during_refresh_post': "await resolve(envelope());ids['review-refresh'].events.click();assert.equal(ids['review-close'].disabled,true);ids['review-close'].events.click();assert.equal(ids['review-sections'].hidden,false);assert.equal(requests.length,2);assert.equal(requests[1].options.signal.aborted,false);",
 'close_preserves_sealed_changes_consumed': "await resolve(envelope({state:'consumida',decision:{decision_id:'e'.repeat(64),choice:'request_changes',comments:[],submitted_at:'2026-10-09T10:00:02Z'}}));ids['review-close'].events.click();assert.match(ids['review-status'].textContent,/decisión.*registrada.*cambios/i);assert.match(ids['review-status'].textContent,/consumida/i);assert.ok(!/sin decidir/i.test(ids['review-status'].textContent));assert.equal(ids['review-close'].textContent,'Cerrar panel');assert.equal(requests.length,1);",
 'close_during_get_preserves_later_known_decision': "await resolve(envelope());timer(5000);assert.equal(ids['review-close'].disabled,false);ids['review-close'].events.click();assert.equal(ids['review-sections'].hidden,true);assert.equal(requests[1].options.signal.aborted,false);await resolve(envelope({sections:undefined,state:'entregada',decision:{decision_id:'e'.repeat(64),choice:'approve',comments:[],submitted_at:'2026-10-09T10:00:02Z'}}));assert.match(ids['review-status'].textContent,/decisión.*registrada.*aprobación/i);assert.match(ids['review-status'].textContent,/entregada/i);assert.equal([...timers.values()].filter(x=>x.delay===5000).length,0);assert.equal(requests.length,2);",
 'unavailable_cannot_enable_current_view': "await resolve(envelope({},'unavailable'));assert.equal(ids['review-approve'].disabled,true);assert.equal(ids['review-sections'].children.length,0);",
 'poll_keeps_comment_editing': "await resolve(envelope());textarea().value='Draft';textarea().focus();timer(5000);assert.equal(textarea().disabled,false,'poll must not blur the active comment every 5s');assert.equal(ids['review-approve'].disabled,true);await resolve(envelope({sections:undefined}));assert.equal(textarea().value,'Draft');",
 'multiple_comments_same_section_preserved': "const comments=[{comment_id:'existing-one',section_id:'d'.repeat(64),text:'Primero'},{comment_id:'existing-two',section_id:'d'.repeat(64),text:'Segundo'}];await resolve(envelope({draft_comments:comments}));ids['review-save'].events.click();assert.deepEqual(JSON.parse(requests[1].options.body).comments,comments);",
 'missing_canonical_history': "await resolve(envelope({validity:'unavailable',complete:false,redacted:null,controls_sanitized:null,current_version:null,sections:[],state:'consumida',decision:{decision_id:'e'.repeat(64),choice:'approve',comments:[],submitted_at:'2026-10-09T10:00:02Z'}},'unavailable'));assert.match(ids['review-status'].textContent,/canónico.*no disponible/i);assert.match(ids['review-status'].textContent,/histórico.*consumida/i);assert.equal(ids['review-approve'].disabled,true);assert.ok(ids['review-version'].textContent.includes('b'.repeat(64)));",
 'relative': "assert.equal(requests[0].url,'api/review/'+ 'a'.repeat(64)+'/view');assert.equal(requests[0].options.credentials,'omit');assert.ok(requests[0].options.signal);",
 'xss_text': "await resolve(envelope());assert.ok(ids['review-sections'].textContent.includes('<img src=x'));assert.ok(ids['review-sections'].textContent.includes('https://evil.test'));assert.equal(requests.length,1);assert.equal(textarea().dataset.sectionId,'d'.repeat(64));",
 'comments_version_cas': "await resolve(envelope());textarea().value='Revisar 🚀';ids['review-save'].events.click();assert.equal(requests[1].url,'api/review/'+ 'a'.repeat(64)+'/comments');const body=JSON.parse(requests[1].options.body);assert.deepEqual(body.version,version);assert.equal(body.expected_revision,0);assert.equal(body.comments[0].section_id,'d'.repeat(64));assert.equal(body.comments[0].text,'Revisar 🚀');",
 'approve': "await resolve(envelope());ids['review-approve'].events.click();assert.equal(JSON.parse(requests[1].options.body).choice,'approve');assert.ok(requests[1].url.endsWith('/submit'));",
 'changes_need_comment': "await resolve(envelope());ids['review-changes'].events.click();assert.equal(requests.length,1);assert.match(ids['review-status'].textContent,/comentario/i);textarea().value='Cambio';ids['review-changes'].events.click();assert.equal(JSON.parse(requests[1].options.body).choice,'request_changes');",
 'close_no_decision': "await resolve(envelope());textarea().value='Draft';ids['review-close'].events.click();assert.equal(requests.length,1);assert.equal(ids['review-sections'].hidden,true);assert.equal([...timers.values()].filter(x=>x.delay===5000).length,0);assert.match(ids['review-status'].textContent,/cerrar no crea.*decisión/i);ids['review-open'].events.click();assert.equal(textarea().value,'Draft');assert.ok(requests[1].url.endsWith('/status'));",
 'cut_text_says_why_and_keeps_the_draft': "await resolve(envelope());textarea().value='Draft';ids['review-save'].events.click();await resolve({schema_version:1,status:'unavailable',reason:'text_would_be_cut',review:null});assert.match(ids['review-status'].textContent,/BEGIN.*PRIVATE KEY/);assert.equal(textarea().value,'Draft');assert.equal(ids['review-save'].disabled,false);assert.equal(ids['review-changes'].disabled,false);",
 'poll_no_overlap': "await resolve(envelope());timer(5000);assert.ok(requests[1].url.endsWith('/status'));ids['review-save'].events.click();assert.equal(requests.length,2);assert.equal([...timers.values()].filter(x=>x.delay===5000).length,0);await resolve(envelope({sections:undefined}));assert.equal([...timers.values()].filter(x=>x.delay===5000).length,1);",
 'hidden_pause': "await resolve(envelope());document.hidden=true;docEvents.visibilitychange();assert.equal([...timers.values()].filter(x=>x.delay===5000).length,0);document.hidden=false;docEvents.visibilitychange();assert.equal(requests.length,2);",
 'abort': "timer(4000);assert.equal(requests[0].options.signal.aborted,true);requests[0].reject(Error('private'));await settle();assert.match(ids['review-status'].textContent,/disponible|actualizar/i);assert.equal(ids['review-approve'].disabled,true);",
 'changed_invalidates': "await resolve(envelope());textarea().value='Old';timer(5000);await resolve(envelope({validity:'version_changed',current_version:{...version,raw_sha256:'e'.repeat(64)},sections:undefined},'version_changed'));assert.equal(ids['review-approve'].disabled,true);assert.equal(textarea().disabled,true);assert.equal(textarea().value,'');assert.match(ids['review-status'].textContent,/versión.*cambi/i);ids['review-refresh'].events.click();assert.deepEqual(JSON.parse(requests[2].options.body),{review_id:'a'.repeat(64)});await resolve(envelope({review_id:'f'.repeat(64),version:{...version,raw_sha256:'e'.repeat(64)},current_version:{...version,raw_sha256:'e'.repeat(64)}}));assert.equal(textarea().value,'');",
 'cas_conflict': "await resolve(envelope());textarea().value='Draft';ids['review-save'].events.click();await resolve({schema_version:1,status:'conflict',reason:'revision_conflict',review:null});assert.equal(ids['review-approve'].disabled,true);assert.match(ids['review-status'].textContent,/conflicto/i);",
 'history_consumed': "await resolve(envelope({state:'consumida',decision:{decision_id:'e'.repeat(64),choice:'approve',comments:[],submitted_at:'2026-10-09T10:00:02Z'},consumer_registration:{caller_id:'dev-cycle',runtime:'codex',registered_at:'2026-10-09T10:00:00Z'}}));assert.match(ids['review-status'].textContent,/consumida/i);assert.match(ids['review-metadata'].textContent,/actividad desconocida/i);assert.equal(ids['review-approve'].disabled,true);assert.equal(requests.length,1);",
 'redaction': "await resolve(envelope({redacted:true,controls_sanitized:true}));assert.match(ids['review-metadata'].textContent,/redactad/i);assert.match(ids['review-metadata'].textContent,/no.*secretos/i);",
 'unicode_comment_limit': "await resolve(envelope());textarea().value='🚀'.repeat(2000);ids['review-save'].events.click();assert.equal(requests.length,2);assert.equal(JSON.parse(requests[1].options.body).comments[0].text.length,4000);",
 'unicode_over_limit': "await resolve(envelope());textarea().value='🚀'.repeat(2001);ids['review-save'].events.click();assert.equal(requests.length,1);assert.match(ids['review-status'].textContent,/límite/i);",
 'bad_projection': "await resolve(envelope({version:{...version,raw_sha256:'../private'}}));assert.equal(ids['review-approve'].disabled,true);assert.equal(ids['review-sections'].children.length,0);",
 'absent_consumer': "await resolve(envelope());assert.match(ids['review-metadata'].textContent,/sin consumidor registrado/i);assert.match(ids['review-metadata'].textContent,/no.*autentic/i);",
 'status_preserves_dom_draft': "await resolve(envelope());textarea().value='Draft';const node=textarea();timer(5000);await resolve(envelope({sections:undefined}));assert.equal(textarea(),node);assert.equal(textarea().value,'Draft');",
 'status_other_tab_decision': "await resolve(envelope());textarea().value='Draft';timer(5000);await resolve(envelope({sections:undefined,revision:1,decision:{decision_id:'e'.repeat(64),choice:'request_changes',comments:[],submitted_at:'2026-10-09T10:00:02Z'}}));assert.equal(ids['review-approve'].disabled,true);assert.match(ids['review-status'].textContent,/cambios/i);",
 'closed_pending_response': "ids['review-close'].events.click();await resolve(envelope());assert.equal(ids['review-sections'].hidden,true);assert.equal(ids['review-approve'].disabled,true);assert.equal([...timers.values()].filter(x=>x.delay===5000).length,0);",
}

SCENARIOS.update({
 'gap_f24_comments_zero_version_changed': "const comments=[{comment_id:'one',section_id:section.section_id,text:'Sealed zero-response comment'}];const decision={decision_id:'e'.repeat(64),choice:'request_changes',comments,submitted_at:'2026-10-09T10:00:02Z'};const common={state:'consumida',decision,feedback:{schema_version:1,results:[],verifications:[]},feedback_history:{schema_version:1,complete:true,reviews:[]}};await resolve(envelope(common));assert.equal(textarea().value,comments[0].text);timer(5000);await resolve(envelope({...common,validity:'version_changed',current_version:{...version,raw_sha256:'e'.repeat(64)},sections:undefined},'version_changed'));assert.ok(ids['review-feedback'].textContent.includes(comments[0].text));assert.match(ids['review-feedback'].textContent,/sin respuesta|sin resultado/i);assert.equal(ids['review-approve'].disabled,true);assert.equal(textarea().value,'');assert.equal(requests.length,2);",
 'gap_f24_comments_zero_unavailable': "const comments=[{comment_id:'one',section_id:section.section_id,text:'Sealed absent-canonical comment'}];const decision={decision_id:'e'.repeat(64),choice:'request_changes',comments,submitted_at:'2026-10-09T10:00:02Z'};await resolve(envelope({state:'consumida',decision,validity:'unavailable',complete:false,current_version:null,redacted:null,controls_sanitized:null,sections:[],feedback:{schema_version:1,results:[],verifications:[]},feedback_history:{schema_version:1,complete:true,reviews:[]}},'unavailable'));assert.ok(ids['review-feedback'].textContent.includes(comments[0].text));assert.equal(ids['review-sections'].children.length,0);assert.equal(ids['review-approve'].disabled,true);assert.equal(requests.length,1);",
 'gap_f24_comments_mixed_results_all_visible': "const comments=[{comment_id:'one',section_id:section.section_id,text:'Sealed answered comment'},{comment_id:'two',section_id:section.section_id,text:'Sealed waiting comment'}];const decision={decision_id:'e'.repeat(64),choice:'request_changes',comments,submitted_at:'2026-10-09T10:00:02Z'};await resolve(envelope({decision,feedback:feedback(),feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.ok(ids['review-feedback'].textContent.includes(comments[0].text));assert.ok(ids['review-feedback'].textContent.includes(comments[1].text));assert.match(ids['review-feedback'].textContent,/sin respuesta|sin resultado/i);assert.equal(ids['review-approve'].disabled,true);assert.equal(requests.length,1);",
 'gap_f24_actor_result_declared': "const f=feedback();f.results[0].producer.actor_id='a'.repeat(64);await resolve(envelope({feedback:f,feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.ok(ids['review-feedback'].textContent.includes('a'.repeat(64)));assert.match(ids['review-feedback'].textContent,/actor declarado/i);assert.match(ids['review-feedback'].textContent,/no acredita una persona/i);assert.equal(requests.length,1);",
 'gap_f24_actor_null_unknown': "await resolve(envelope({feedback:feedback(),feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.match(ids['review-feedback'].textContent,/actor desconocido/i);assert.equal(requests.length,1);",
 'gap_f24_actor_annotation_declared': "const f=feedback();f.verifications=[{verification_id:'4'.repeat(64),result_id:'1'.repeat(64),comment_id:'one',section_id:section.section_id,assessment:'confirmed',note:'Optional declared instruction',text_flags:{redacted:false,controls_sanitized:false},basis:'human_instruction_declared',producer:{caller_id:'annotation-caller',runtime:'opencode',actor_id:'b'.repeat(64),identity_basis:'declared'},recorded_at:'2026-10-09T10:00:04Z'}];await resolve(envelope({feedback:f,feedback_history:{schema_version:1,complete:true,reviews:[]}}));assert.ok(ids['review-feedback'].textContent.includes('b'.repeat(64)));assert.ok(ids['review-feedback'].textContent.includes('annotation-caller'));assert.ok(ids['review-feedback'].textContent.includes('opencode'));assert.match(ids['review-feedback'].textContent,/actor declarado/i);assert.equal(requests.length,1);",
})

@pytest.mark.parametrize('scenario', SCENARIOS)
def test_review_controller(panel, scenario, tmp_path):
    node = shutil.which('node')
    if not node: pytest.skip('Node unavailable for isolated controller test')
    script = (SCRIPT.parents[1] / 'assets/panel-review.js').read_text(encoding='utf8')
    assert 'api/review/' in script
    source = tmp_path / 'review.cjs'
    source.write_text(HARNESS+'\n'+script+'\n(async()=>{'+SCENARIOS[scenario]+'})().catch(error=>{console.error(error);process.exitCode=1;});', encoding='utf8')
    result = subprocess.run([node, str(source)], capture_output=True, text=True, encoding='utf8', errors='replace', timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
