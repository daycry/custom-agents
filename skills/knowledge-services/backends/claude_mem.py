"""Optional worker adapter. Publication state is isolated by project and endpoint."""
from hashlib import sha256
import json
import os
import re
import stat
import time
from types import SimpleNamespace
from urllib.parse import urlencode
from uuid import uuid4

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('_projection', Path(__file__).with_name('_projection.py'))
common = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(common)

observations = common.load('claude_mem_assets/observations.py')


def suggested_port():
    value = os.getenv('CLAUDE_MEM_WORKER_PORT', '')
    if re.fullmatch('[0-9]{1,5}', value) and 1 <= int(value) <= 65535:
        return int(value)
    if hasattr(os, 'getuid'):
        offset = os.getuid()
    else:
        folder = str(Path.home() / '.claude-mem').lower()
        offset = int.from_bytes(sha256(folder.encode()).digest()[:4], 'big')
    return 37700 + offset % 100


def campos_config():
    fields = common.fields()
    fields[0]['ayuda'] = f'Sugerencia local {suggested_port()} (historico Windows 37777). Confirmar el puerto.'
    return fields + [
        {'nombre':'project', 'tipo':'string','requerido':True,'ayuda':'Confirmar el nombre de la carpeta de Git'},
        {'nombre':'token_file','tipo':'string','secreto':True,'ayuda':'Fichero privado fuera del checkout'},
        {'nombre':'max_texto','tipo':'integer','predeterminado':8000,'ayuda':'Caracteres tras redactar'},
        {'nombre':'hitos','tipo':'boolean','predeterminado':False,'ayuda':'Solo hitos, nunca sesiones'}]


def proponer_config(taxonomy, cfg):
    return {'base_url':'http://127.0.0.1:' + str(suggested_port()),
            'project':common.root(cfg).name, 'hitos':False, 'journal':False}


def _token_file(cfg, root):
    path = Path(cfg['token_file']).expanduser()
    if not path.is_absolute() or path.is_symlink() or path.resolve().is_relative_to(root.resolve()):
        raise ValueError
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= 4096:
        raise ValueError
    if os.name != 'nt' and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise ValueError
    return path


def validar_config(cfg, raiz):
    errors = common.validate(cfg)
    project = cfg.get('project')
    if not isinstance(project,str) or not re.fullmatch(r'[\w.-]+(?:/[\w.-]+)*', project) or any(
            x in ('.','..') for x in project.split('/')):
        errors.append('project: nombre de proyecto requerido')
    if 'token_file' in cfg:
        try:
            _token_file(cfg,Path(raiz))
        except (OSError,ValueError,TypeError,RuntimeError):
            errors.append('token_file: fichero privado fuera del proyecto')
    if type(cfg.get('hitos',False)) is not bool:
        errors.append('hitos: booleano requerido')
    if type(cfg.get('max_texto',8000)) is not int or cfg.get('max_texto',8000)<1:
        errors.append('max_texto: entero positivo requerido')
    return errors


def _token(cfg):
    if 'token_file' not in cfg:
        return ''
    path = _token_file(cfg,common.root(cfg))
    value = common.io.read(path,4096)[0].decode('ascii').strip()
    if not re.fullmatch(r'[!-~]+',value):
        raise ValueError('token_file')
    return value


def _request(cfg, path, **kwargs):
    try:
        token = '' if path=='/api/health' else _token(cfg)
        headers = {'X-Claude-Mem-Token':token} if token else {}
        return common.request(cfg,path,headers=headers,**kwargs)
    except (OSError,ValueError,TypeError):
        return {'error':'invalid_config'}


def _remedy(code):
    return {401:'Revisa token_file o el token local de claude-mem',403:'Revisa Host/Origin del worker',
            503:'Worker degradado, reintentar'}.get(code,'Comprueba el worker y su respuesta JSON')


def health(cfg):
    row = common.capability
    if validar_config(cfg,common.root(cfg)):
        return common.health([row('worker','Configuracion incompleta','Revisa base_url, project y token_file')])
    end = common.deadline(cfg)
    params = urlencode(dict(project=cfg['project'],type='observations',format='json',limit=1))
    rows = []
    for name,path in [('worker','/api/health'),('credencial y proyecto','/api/projects?includeCheckoutPaths=true'),
                      ('lectura','/api/search?' + params)]:
        response = _request(cfg,path,deadline_at=end)
        try:
            data = common.json_response(response)
            if not isinstance(data,(dict,list)):
                raise ValueError
            detail = 'Disponible'
            if name == 'credencial y proyecto':
                projects = data.get('projects',[]) if isinstance(data,dict) else data
                if not isinstance(projects,list):
                    raise ValueError
                if cfg['project'] not in projects:
                    detail = 'Se creara con la primera nota'
                hints = data.get('checkoutPathsByProject',{}) if isinstance(data,dict) else {}
                matches = [key for key,paths in hints.items() if isinstance(paths,list)
                           and str(common.root(cfg)) in paths and common.identifier.fullmatch(key)]
                if len(matches)==1 and matches[0]!=cfg['project']:
                    detail += '. Proyecto sugerido: ' + matches[0]
            rows.append(row(name,detail))
        except (TypeError,AttributeError,ValueError,KeyError):
            rows.append(row(name,'Sonda no disponible',_remedy(response.get('status'))))
    rows.append(row('exclusion','Comprobada en cada guardado' if common.loopback(cfg['base_url'])
                    else 'Exclusion por checkout no comprobable en remoto'))
    rows.append(row('escritura y borrado','No verificable sin escribir'))
    return common.health(rows)


def puede_leer(cfg):
    allowed = common.authorized(cfg) and not validar_config(cfg,common.root(cfg))
    return {'puede':allowed,'razon':'' if allowed else 'Revisa read.intents y la configuracion del worker'}


def consultar(cfg, consulta):
    if not puede_leer(cfg)['puede'] or not common.authorized(cfg,consulta.get('intent','')):
        return common.failure('Intent no autorizado')
    try:
        result = observations.search(cfg['project'],common.clean(consulta['texto']),min(consulta.get('limit') or 100,500),
            request=lambda path,**kw:_request(cfg,path,**kw),deadline_at=common.deadline(cfg))
        for hit in result['aciertos']:
            hit['titular'] = common.clean(hit['titular'])
        return result
    except (TypeError,ValueError,KeyError,OSError):
        return common.failure('Lectura no disponible')


def _folder(cfg):
    return common.service_state(cfg,'claude_mem',[cfg['base_url'].rstrip('/'),cfg['project']])


def _mapping(cfg):
    folder = _folder(cfg)
    data = common.read(folder/'map.json',{'destination':folder.name,'entries':{}})
    if data['destination'] != folder.name or not isinstance(data['entries'],dict):
        raise ValueError('destination mismatch')
    return data


def _note(key, version, title, text, cfg):
    text = common.clean(text)
    fingerprint = common.digest([cfg['project'],key,version,common.digest(text.encode())])
    payload = {'project':cfg['project'],'text':text,'title':common.clean(title),
               'metadata':{'sourceFingerprint':fingerprint}}
    return {'operacion':'save','grupo':key,'orden':version,'fingerprint':fingerprint,'payload':payload}


def _body(record,cfg):
    payload = dict(record['payload'])
    if common.loopback(cfg['base_url']):
        payload['cwd'] = str(common.root(cfg))
    if not payload['text'] or len(payload['text']) > cfg.get('max_texto',8000):
        raise ValueError('max_texto')
    raw = common.encode(payload)
    if len(raw)>262144:
        raise ValueError('request_too_large')
    return raw


def plan(entries,cfg):
    if validar_config(cfg,common.root(cfg)):
        raise ValueError('Configuracion del worker invalida')
    rows = []
    for entry in entries:
        key,version = entry['id'],entry['version']
        title = f"{entry.get('title') or key} \u00b7 {key} v{version}"
        op = _note(key,version,title,common.content(entry),cfg)
        try:
            _body(op,cfg)
        except ValueError as exc:
            op = {'operacion':'invalid','grupo':key,'orden':version,'causa':str(exc)}
        rows.append(op)
    return rows + [{'operacion':'sync','destination':_folder(cfg).name}]


# codigo guardado en la cola -> texto: lo que haya escrito en el fichero nunca se copia
_CAUSAS = {'credencial':'Revisa token_file y Host/Origin del worker','checkout_excluido':'Checkout excluido en claude-mem',
           'id_compartido':'ID compartido, requiere conciliacion'}


def _failed(response):
    code = response.get('http_status',response.get('status'))
    if response.get('status')=='incierto':
        return {'status':'incierto','causa':'Confirmacion pendiente'}
    if response.get('error') == 'invalid_config' or code in (401,403):
        status = 'configuracion'
    elif code in (400,413,422):
        status = 'permanente'
    else:
        status = 'transitorio'
    return {'status':status,'causa':_remedy(code) if status!='permanente' else f'HTTP {code}',
            **({'codigo':'credencial'} if status=='configuracion' else {})}


def _save(record,cfg):
    try:
        body = _body(record,cfg)
    except ValueError as exc:
        return {'status':'permanente','causa':str(exc)}
    response = _request(cfg,'/api/memory/save',method='POST',body=body,deadline_at=cfg['_deadline_at'])
    if response.get('status') != 200:
        return _failed(response)
    try:
        result = common.json_response(response)
        if isinstance(result,dict) and result.get('skipped') is True:
            return {'status':'configuracion','causa':_CAUSAS['checkout_excluido'],'codigo':'checkout_excluido'}
        if (isinstance(result,dict) and result.get('success') is True and
                type(result.get('id')) is int and result['id']>0):
            return {'status':'completo','id':result['id']}
    except (ValueError,TypeError,KeyError):
        pass
    return {'status':'incierto'}


def _delete(key,row,data,cfg):
    previous = row.get('pending')
    if previous is None:
        return {'status':'completo'}
    if (type(previous) is not int or previous<=0 or previous == row.get('id')
            or any(previous in (item.get('id'),item.get('pending')) for k,item in data['entries'].items() if k!=key)):
        return {'status':'configuracion','causa':_CAUSAS['id_compartido'],'codigo':'id_compartido'}
    response = _request(cfg,f'/api/observation/{previous}',method='DELETE',deadline_at=cfg['_deadline_at'])
    if response.get('status') not in (200,404):
        return _failed(response)
    row.pop('pending')
    if not row.get('id'):
        data['entries'].pop(key)
    common.write(_folder(cfg)/'map.json',data)
    return {'status':'completo'}


def estado_remoto(record,cfg):
    key = record['grupo']
    if (not record.get('ticket') or record.get('destination') != _folder(cfg).name
            or cfg['_wanted'].get(key)!=record.get('ticket')):
        return {'status':'terminal'}
    row = _mapping(cfg)['entries'].get(key,{})
    done = not row if record['operacion']=='remove' else (
        row.get('fingerprint')==record['fingerprint']
        and (not record.get('force') or row.get('confirmed')==record['ticket']))
    return {'status':'completo' if done and not row.get('pending') and not row.get('collision') else 'ausente'}


def enviar(record,cfg):
    state = estado_remoto(record,cfg)
    if state['status'] != 'ausente':
        return state
    data = _mapping(cfg)
    key = record['grupo']
    row = data['entries'].get(key,{})
    if row.get('collision'):
        return {'status':'configuracion','causa':_CAUSAS['id_compartido'],'codigo':'id_compartido'}
    if row.get('pending'):
        result = _delete(key,row,data,cfg)
        if result['status']!='completo' or estado_remoto(record,cfg)['status']=='completo':
            return result
    previous = row.get('id')
    if record['operacion']=='remove':
        replacement = {}
    else:
        result = _save(record,cfg)
        if result['status']!='completo':
            return result
        replacement = {'id':result['id'],'fingerprint':record['fingerprint'],'version':record['orden']}
        replacement['confirmed'] = record['ticket']
        if previous == result['id'] and row.get('fingerprint') == record['fingerprint']:
            previous = None
        elif any(result['id'] in (other.get('id'),other.get('pending')) for other in data['entries'].values()):
            replacement['collision'] = True
    if previous:
        replacement['pending'] = previous
    data['entries'][key] = replacement
    # Commit the new ID and outstanding removal together, before attempting DELETE.
    common.write(_folder(cfg)/'map.json',data)
    if replacement.get('collision'):
        return {'status':'configuracion','causa':_CAUSAS['id_compartido'],'codigo':'id_compartido'}
    return _delete(key,replacement,data,cfg)

def _deliver(ops,cfg,*,full=False,force=False,episodes=False):
    if validar_config(cfg,common.root(cfg)):
        raise ValueError('Configuracion del worker invalida')
    folder = _folder(cfg)
    queue = folder/('episodes' if episodes else 'queue')
    wanted_path = folder/('episode-tickets.json' if episodes else 'wanted.json')
    with common.locked(folder):
        current = _mapping(cfg)['entries']
        previous = common.read(wanted_path,{})
        desired = {op['grupo']:op for op in ops}
        if full:
            for key,row in current.items():
                if key not in desired and not key.startswith('hito:'):
                    desired[key] = {'operacion':'remove','grupo':key,'orden':row.get('version',1)}
        pending = {} if full else previous.copy()
        rejected, batch = [], []
        for key,op in desired.items():
            row = current.get(key,{})
            pending.pop(key,None)
            if op['operacion']=='invalid':
                rejected.append({'id':key,'status':'permanente','causa':op['causa']})
                continue
            signature = common.digest([folder.name,key,op.get('fingerprint'),op['operacion']])
            prior = previous.get(key,{})
            same = prior.get('signature')==signature
            retry_force = same and prior.get('force') is True
            if op['operacion']=='save' and not (force or retry_force) and row.get('fingerprint')==op['fingerprint'] and not (
                    row.get('pending') or row.get('collision')):
                continue
            if op['operacion']=='remove' and not row:
                continue
            ticket = prior['ticket'] if same and not force else uuid4().hex
            pending[key] = {'ticket':ticket,'signature':signature,'force':force or retry_force}
            batch.append((ticket,dict(op,ticket=ticket,destination=folder.name,force=force or retry_force)))
        common.write(wanted_path,pending)
        if batch:
            # The exclusive destination lock excludes live publishers. Only
            # reclaim a crashed DELETE when its receipt is already durable.
            paths = common.delivery.encolar_lote(queue,batch)
            for path,(_,record) in zip(paths,batch):
                row = current.get(record['grupo'],{})
                if Path(path).parent == queue/'processing' and row.get('pending'):
                    common.delivery.outbox.ceder_paso(path,cortesia_s=0)
        failures = []
        def send(record,context):
            reply = enviar(record,context)
            if reply['status']!='completo':
                failures.append({'id':record['grupo'],**reply})
            return reply
        consumer = SimpleNamespace(estado_remoto=estado_remoto,enviar=send)
        context = dict(cfg,_wanted={k:v['ticket'] for k,v in pending.items()},
                       _deadline_at=common.deadline(cfg),huella_credencial=common.digest(_token(cfg)))
        info = common.drain(queue,consumer,context)
        done = _mapping(cfg)['entries']
        missing = [key for key,op in desired.items() if (
            key in done if op['operacion']=='remove' else
            (key not in done or done[key].get('fingerprint')!=op.get('fingerprint')
             or done[key].get('pending') or done[key].get('collision')
             or (pending.get(key,{}).get('force') and done[key].get('confirmed')!=pending[key]['ticket'])))]
        for key in set(desired)-set(missing):
            pending.pop(key,None)
        for key,prior in list(pending.items()):
            row = done.get(key,{})
            if row.get('confirmed')==prior['ticket'] and not row.get('pending') and not row.get('collision'):
                pending.pop(key)
        common.write(wanted_path,pending)
        return {'ok':not (missing or rejected or failures),'aplicados':sorted(set(desired)-set(missing)),
                'pendientes':missing,'fallos':rejected+failures,'entrega':info}


def apply(ops,cfg):
    if not ops:
        return {'ok':True,'aplicados':[]}
    if ops[-1] != {'operacion':'sync','destination':_folder(cfg).name}:
        raise ValueError('Instantanea de otro destino')
    return _deliver(ops[:-1],cfg,full=True)


def rebuild(entries,cfg):
    return _deliver(plan(entries,cfg)[:-1],cfg,full=True,force=True)


def revoke(knowledge_id,cfg):
    return _deliver([{'operacion':'remove','grupo':knowledge_id,'orden':1}],cfg)


def verify(cfg):
    try:
        if validar_config(cfg,common.root(cfg)):
            raise ValueError
        records = _mapping(cfg)['entries']
        end = common.deadline(cfg)
        missing = [k for k,r in records.items() if r.get('pending') or r.get('collision')]
        items = [(k,r) for k,r in records.items() if r.get('id')]
        for pos in range(0,len(items),100):
            batch = items[pos:pos+100]
            body = common.encode({'project':cfg['project'],'ids':[r['id'] for _,r in batch]})
            rows = common.json_response(_request(cfg,'/api/observations/batch',method='POST',body=body,deadline_at=end))
            if not isinstance(rows,list):
                raise ValueError
            found = {(r['id'],r.get('metadata',{}).get('sourceFingerprint')) for r in rows
                     if observations._observation(r,cfg['project'])}
            missing += [key for key,row in batch if (row['id'],row['fingerprint']) not in found]
        missing.extend(common.read(_folder(cfg)/'wanted.json',{}))
        missing.extend(common.read(_folder(cfg)/'episode-tickets.json',{}))
        return {'ok':not missing,'estado':'desfase' if missing else 'ok','desfase':sorted(set(missing)),
                'aviso':'Falta en remoto o entrega pendiente. Revisa la cola y usa --rebuild' if missing else '',
                'detalle':'Falta en remoto o entrega pendiente. Revisa la cola y usa --rebuild' if missing else 'Verificado'}
    except (ValueError,OSError,AttributeError,TypeError,KeyError):
        return {'ok':False,'estado':'no_verificable','desfase':[],'detalle':'Revisa el worker y el mapa local'}


def politica_captura(cfg):
    return {'permitida':cfg.get('hitos') is True,'conciliar':False,
            'detalle':'sesiones: las captura claude-mem. Activa hitos para enviar solo cierres y decisiones'}


def capturar(episodios,cfg):
    if cfg.get('hitos') is not True:
        return {'ok':True,'encolados':[],'fallos':[]}
    ops = []
    for item in episodios:
        if item.get('tipo')!='hito':
            continue
        n = item['ocurrencia']
        name = item.get('tarea') or item['artefacto']
        key = 'hito:' + common.digest([item['slug'],item['origen'],name,n])
        title = f"{item.get('title') or item['origen']} \u00b7 {item['slug']} \u00b7 {name} #{n}"
        ops.append(_note(key,n,title,item['content'],cfg))
    result = _deliver(ops,cfg,episodes=True)
    return dict(result,encolados=[op['grupo'] for op in ops],detalle='sesiones: las captura claude-mem')


def drenar_episodios(cfg,*,solo_conciliar=False):
    if solo_conciliar or cfg.get('hitos') is not True:
        return {}
    return _deliver([],cfg,episodes=True)['entrega']


def estado_episodico(cfg,*,deadline_at=float('inf')):
    state = common.delivery.estado(_folder(cfg)/'episodes',deadline_at=deadline_at)
    return {**state,'causa':_CAUSAS.get(state['codigo'])}
