"""Local Markdown projection and verified bridge queries. Network is read-only."""
import hashlib
import json
import math
import os
import re
import time
from types import SimpleNamespace
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location('_projection', Path(__file__).with_name('_projection.py'))
common = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(common)

_REINDEX = 'Regenerar el indice desde export_dir y refrescar los lectores'
ConfigInvalida = ValueError
_MAPA_CONFIANZA = {
    "observation": "low",
    "single_case": "low",
    "validated_case": "medium",
    "multiple_validated_cases": "medium",
    "human_confirmed_rule": "high",
}
def _metadatos_exportados(entry):
    """Optional approved metadata, with no inferred title or tag normalization."""
    title, tags = entry.get("title"), entry.get("tags")
    if title is not None and not isinstance(title, str):
        raise ConfigInvalida("`title` debe ser una cadena")
    if tags is not None and (not isinstance(tags, list) or
                             not all(isinstance(tag, str) for tag in tags)):
        raise ConfigInvalida("`tags` debe ser una lista de cadenas")
    result = {}
    if title:
        result["title"] = title
    if tags:
        result["tags"] = list(tags)
    return result


def _hash_contenido(knowledge_id, version, category, cuerpo, title=None, tags=None):
    """sha256 del contenido semantico (no de los bytes finales del fichero, que ya incluyen este
    mismo hash en su frontmatter - evita la circularidad). Estable entre corridas: mismo
    Incluye title/tags presentes como JSON canonico. Sin ambos conserva el hash historico.
    El orden y los valores de las etiquetas se conservan."""
    base = f"{knowledge_id}\n{version}\n{category}\n{cuerpo}"
    metadata = _metadatos_exportados({"title": title, "tags": tags})
    if metadata:
        base += "\nmetadata:" + json.dumps(metadata, ensure_ascii=True, sort_keys=True,
                                           separators=(",", ":"))
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def _yaml_text(value):
    # Literal non-BMP Unicode avoids JSON surrogate pairs, which YAML doesn't join.
    # YAML also treats these three characters as line breaks inside quoted scalars.
    return (json.dumps(value, ensure_ascii=False).replace("\x85", "\\u0085")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _render_markdown(op):
    metadata = _metadatos_exportados(op)
    hash_ = _hash_contenido(op["knowledge_id"], op["version"], op["category"], op["cuerpo"],
                           **metadata)
    frontmatter = (
        "---\n"
        f"knowledge_id: {op['knowledge_id']}\n"
        f"project: {op['project']}\n"
        "scope: project\n"
        f"category: {op['category']}\n"
        "source: agent\n"
        f"confidence: {op['confidence']}\n"
        f"version: {op['version']}\n"
        f"hash: {hash_}\n"
    )
    # JSON quoted strings are YAML scalars too. Keep hash before the variable-length list
    # so the bounded recovery reader finds it even with hundreds of tags.
    if "title" in metadata:
        frontmatter += "title: " + _yaml_text(metadata["title"]) + "\n"
    if "tags" in metadata:
        frontmatter += "tags:\n" + "".join(
            "  - " + _yaml_text(tag) + "\n" for tag in metadata["tags"])
    frontmatter += "---\n\n"
    return frontmatter + op["cuerpo"].rstrip() + "\n", hash_



def campos_config():
    return common.fields()+[{'nombre':'export_dir','tipo':'string','requerido':True,
                             'ayuda':'Carpeta exclusiva de exportacion dentro del proyecto'}]


def _directory(cfg):
    root = common.root(cfg)
    raw = cfg['export_dir']
    if not isinstance(raw,str) or not raw.strip() or '..' in Path(raw).parts:
        raise ValueError('export_dir')
    path = root / raw
    relative = path.relative_to(root)
    if not relative.parts or relative.parts[0].lower() in ('.git','.claude'):
        raise ValueError('export_dir')
    knowledge = root/'docs'/'knowledge'
    if path.is_relative_to(knowledge) or knowledge.is_relative_to(path):
        raise ValueError('export_dir')
    node = root
    for part in relative.parts:
        node = node/part
        if os.path.lexists(node):
            common.io.dirs(node)
    return path


def validar_config(cfg,raiz):
    errors = common.validate(cfg)
    try:
        _directory(dict(cfg,_root=str(raiz)))
    except (ValueError,TypeError,KeyError,OSError):
        errors.append('export_dir: elige una carpeta del proyecto separada de docs/knowledge')
    try:
        _limits(cfg)
    except (TypeError,ValueError,AttributeError):
        errors.append('read: limites invalidos')
    return errors


def _state(cfg):
    return common.service_state(cfg,'kwipu',str(_directory(cfg).relative_to(common.root(cfg))))


def _manifest(folder):
    data = common.read(folder/'manifest.json',{'version':1,'entries':{}})
    if data.get('version')!=1 or not isinstance(data.get('entries'),dict):
        raise ValueError('manifest')
    for key,item in data['entries'].items():
        if not common.identifier.fullmatch(key) or item.get('ruta_relativa') != key+'.md':
            raise ValueError('manifest')
    return data['entries']


def _project(entry):
    body = common.content(entry)
    key = entry['id']
    category = entry['category']
    if not common.identifier.fullmatch(category):
        raise ValueError('category')
    op = {'knowledge_id':key,'project':key.split('.',1)[0],'version':entry['version'],
          'category':category,'confidence':_MAPA_CONFIANZA.get(entry.get('evidencia'),'medium'),
          'cuerpo':body,'title':common.clean(entry.get('title') or ''),
          'tags':[common.clean(t) for t in entry.get('tags',[])]}
    markdown, signature = _render_markdown(op)
    return {'id':key,'text':markdown,'meta':{'ruta_relativa':key+'.md','hash':signature,
            'sha256':common.digest(markdown.encode()),'version':op['version'],'category':category}}


def plan(entries,cfg):
    if validar_config(cfg,common.root(cfg)):
        raise ValueError('Invalid projection configuration')
    folder = _directory(cfg)
    desired = [_project(entry) for entry in entries]
    sizes = [len(item['text'].encode()) for item in desired]
    if (len(sizes)>_READ_MAX_ENTRIES or sum(sizes)>_READ_LOCAL_BYTES or
            any(size>_READ_FILE_BYTES for size in sizes)):
        raise ValueError('projection size limit')
    ids = {op['id'].casefold() for op in desired}
    if len(ids)!=len(desired):
        raise ValueError('duplicate file')
    return desired+[{'destination':_state(cfg).name,'base':common.digest(_manifest(folder))}]


def _resume(folder,state):
    path = state/'pending.json'
    pending = common.read(path)
    if not pending:
        return
    before,target = pending['before'],pending['target']
    actual = _manifest(folder)
    if actual not in (before,target):
        raise ValueError('manifest changed')
    for key in sorted(set(before)|set(target)):
        if not common.identifier.fullmatch(key):
            raise ValueError('invalid filename')
        leaf = folder/(key+'.md')
        identity = None
        if os.path.lexists(leaf):
            raw,identity = common.io.read(leaf,2<<20)
            current = common.digest(raw)
            if current == target.get(key,{}).get('sha256'):
                continue
            if current != before.get(key,{}).get('sha256'):
                raise ValueError('unowned or modified file')
        if key in target:
            raw = pending['texts'][key].encode()
            if common.digest(raw)!=target[key]['sha256']:
                raise ValueError('journal mismatch')
            common.io.write(leaf,raw,time.monotonic()+3,expected=identity)
        elif identity is not None:
            if common.io.file(leaf)!=identity:
                raise ValueError('file changed')
            leaf.unlink()
    common.write(folder/'manifest.json',{'version':1,'entries':target})
    path.unlink()


def _commit(cfg,target,texts,base):
    folder,state = _directory(cfg),_state(cfg)
    common.mkdir(folder)
    _resume(folder,state)
    before = _manifest(folder)
    if before!=target and common.digest(before)!=base:
        raise ValueError('manifest changed, replan')
    for key in target.keys()-before.keys():
        if os.path.lexists(folder/(key+'.md')):
            raise ValueError('unowned file')
    if before==target and (folder/'manifest.json').exists() and all(
            (folder/(key+'.md')).exists() and
            common.digest(common.io.read(folder/(key+'.md'),2<<20)[0])==item['sha256']
            for key,item in target.items()):
        return
    common.write(state/'pending.json',{'before':before,'target':target,'texts':texts})
    _resume(folder,state)


def enviar(record,cfg):
    _commit(cfg,record['target'],record['texts'],record['base'])
    return {'status':'pendiente'}


def apply(ops,cfg):
    if not ops:
        return {'ok':True,'aplicados':[]}
    state = _state(cfg)
    if ops[-1].get('destination')!=state.name:
        raise ValueError('destination mismatch')
    target = {op['id']:op['meta'] for op in ops[:-1]}
    texts = {op['id']:op['text'] for op in ops[:-1]}
    with common.locked(state):
        record = {'grupo':'portfolio','orden':1,'operacion':'publish','target':target,
                  'texts':texts,'base':ops[-1]['base']}
        enviar(record,cfg)
        queue = state/'queue'
        identity = common.digest([cfg['base_url'],target])
        notice = {'grupo':identity,'orden':1,'operacion':'verify','identity':identity}
        common.delivery.encolar(queue,identity,notice)
        consumer = SimpleNamespace(estado_remoto=estado_remoto,enviar=enviar)
        common.drain(queue,consumer,dict(cfg,huella_credencial=state.name,_identity=identity,
                                        _deadline_at=common.deadline(cfg)),reconcile=True)
    return {'ok':True,'aplicados':sorted(target),'detalle':_REINDEX}


def rebuild(entries,cfg):
    return apply(plan(entries,cfg),cfg)


def revoke(knowledge_id,cfg):
    state,folder = _state(cfg),_directory(cfg)
    with common.locked(state):
        _resume(folder,state)
        target = _manifest(folder)
        base = common.digest(target)
        if target.pop(knowledge_id,None) is None:
            return {'ok':True,'aplicados':[]}
        texts = {key:common.io.read(folder/(key+'.md'),2<<20)[0].decode() for key in target}
        _commit(cfg,target,texts,base)
    return {'ok':True,'aplicados':[knowledge_id]}

# Preserve the v3.3.0 bridge schema and chunk join. Transport belongs to the kit.
_READ_LIMITS = {
    "timeout_ms": (5000, 30000), "max_request_bytes": (8192, 65536),
    "max_answer_chars": (4096, 65536), "max_source_nodes": (64, 1024),
    "max_response_bytes": (262144, 2097152), "max_snapshot_bytes": (2097152, 2097152),
}
_READ_LOCAL_BYTES = 16 * 1024 * 1024
_READ_FILE_BYTES = 2 * 1024 * 1024
_READ_MAX_ENTRIES = 2048
_READ_MAX_NODES = 20000
_READ_MAX_LINKS = 100000
class _ReadRejected(ValueError):
    pass

def _read_text(value, limit=4096):
    if (not isinstance(value, str) or not value or len(value) > limit or
            any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in
                "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
                for c in value)):
        raise _ReadRejected("binding_incompleto")
    return value


def _read_version(value):
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,18}", value):
        return int(value)
    raise _ReadRejected("binding_incompleto")


def _remaining(deadline):
    if time.monotonic() >= deadline:
        raise _ReadRejected('timeout')


def _read_json(cfg,path,deadline,cap,data=None):
    response = common.request(cfg,path,method='GET' if data is None else 'POST',
                              body=data,deadline_at=deadline)
    if len(response.get('body',b''))>cap:
        raise _ReadRejected('response_too_large')
    result = common.json_response(response)
    if not isinstance(result,dict) or result.get('schema_version')!='1.0':
        raise _ReadRejected('invalid_schema')
    return result


def _read_snapshot(cfg, limits, deadline, bindings):
    snapshot = _read_json(cfg, "/graph/snapshot?include_chunks=true&min_degree=0&drop_noisy=false",
                          deadline, limits["max_snapshot_bytes"])
    nodes, links, stats = snapshot.get("nodes"), snapshot.get("links"), snapshot.get("stats")
    if (not isinstance(nodes, list) or not isinstance(links, list) or not isinstance(stats, dict) or
            len(nodes) > _READ_MAX_NODES or len(links) > _READ_MAX_LINKS):
        raise _ReadRejected("snapshot_incompleto")
    for key, expected in (("kept_nodes", len(nodes)), ("kept_links", len(links)),
                          ("skipped_noisy", 0), ("skipped_malformed_nodes", 0),
                          ("skipped_malformed_relations", 0)):
        if type(stats.get(key)) is not int or stats[key] != expected:
            raise _ReadRejected("snapshot_incompleto")
    if type(stats.get("total_nodes_raw")) is not int or stats["total_nodes_raw"] != len(nodes):
        raise _ReadRejected("snapshot_incompleto")
    seen, chunk_bindings, covered = set(), {}, set()
    for node in nodes:
        _remaining(deadline)
        if not isinstance(node, dict):
            raise _ReadRejected("binding_incompleto")
        node_id = _read_text(node.get("id"), 512)
        if node_id in seen or node.get("type") not in ("chunk", "entity"):
            raise _ReadRejected("binding_incompleto")
        seen.add(node_id)
        if node["type"] == "entity":
            continue
        fm = node.get("fm")
        if not isinstance(fm, dict):
            raise _ReadRejected("binding_incompleto")
        id_ = _read_text(fm.get("knowledge_id"), 512)
        if id_ not in bindings or ("id" in fm and fm["id"] != id_):
            raise _ReadRejected("binding_incompleto")
        binding = bindings[id_]["binding"]
        for field, local in (("hash", "projection_hash"), ("project", "project"), ("scope", "scope")):
            if fm.get(field) != binding[local]:
                raise _ReadRejected("binding_incompleto")
        if _read_version(fm.get("version")) != binding["knowledge_version"]:
            raise _ReadRejected("binding_incompleto")
        if "category" in fm and fm["category"] != binding["category"]:
            raise _ReadRejected("binding_incompleto")
        if "hash" in node and node["hash"] != binding["projection_hash"]:
            raise _ReadRejected("binding_incompleto")
        if node.get("file_name") not in (None, binding["projection_filename"]):
            raise _ReadRejected("binding_incompleto")
        chunk_bindings[node_id] = binding
        covered.add(id_)
    if covered != set(bindings):
        raise _ReadRejected("binding_incompleto")
    for link in links:
        if (not isinstance(link, dict) or not isinstance(link.get("source"), str) or
                not isinstance(link.get("target"), str) or link["source"] not in seen or
                link["target"] not in seen):
            raise _ReadRejected("snapshot_incompleto")
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=True).encode()).hexdigest()
    _remaining(deadline)
    return chunk_bindings, digest


def _limits(cfg):
    values = {}
    for key,(default,cap) in _READ_LIMITS.items():
        value = cfg.get('read',{}).get(key,default)
        if type(value) is not int or not 1<=value<=cap:
            raise ValueError('read limit')
        values[key]=value
    return values


def _bindings(cfg):
    folder = _directory(cfg)
    if (_state(cfg)/'pending.json').exists():
        raise ValueError('pending')
    manifest = _manifest(folder)
    if len(manifest)>_READ_MAX_ENTRIES:
        raise ValueError('too many files')
    bindings = {}
    remaining = _READ_LOCAL_BYTES
    for key,item in manifest.items():
        filename = item['ruta_relativa']
        raw,_ = common.io.read(folder/filename,min(_READ_FILE_BYTES,remaining))
        remaining -= len(raw)
        if common.digest(raw)!=item['sha256']:
            raise ValueError('export changed')
        bindings[key] = {'sha256':item['sha256'],'binding':{'canonical_id':key,'projection_hash':item['hash'],
            'knowledge_version':item['version'],'category':item['category'],'project':key.split('.',1)[0],
            'scope':'project','projection_filename':filename}}
    return bindings


def _canonical(cfg,deadline):
    bindings = _bindings(cfg)
    root = common.root(cfg)
    taxonomy = common.shared('knowledge-taxonomy-local')
    config,_,_,errors = taxonomy.cargar_taxonomia(str(root))
    if errors or not bindings:
        raise ValueError('missing allowlist')
    settings = {k:v for k,v in cfg.items() if not k.startswith('_')}
    candidates = [name for name,decl in config['backends'].items()
                  if decl.get('enabled') is True and decl.get('type')=='kwipu' and decl.get('config')==settings]
    if len(candidates)!=1:
        raise ValueError('ambiguous backend')
    index,errors = common.shared('knowledge-local').build_index(
        str(root),config,include_source=True,checkpoint=lambda:_remaining(deadline),
        read_source=lambda path:common.io.read(Path(path),2<<20)[0].decode('utf-8-sig'))
    if errors:
        raise ValueError('invalid corpus')
    entries,errors,_ = taxonomy.entradas_enrutadas(config,candidates[0],index)
    if errors or {e['id'] for e in entries}!=set(bindings):
        raise ValueError('routing changed')
    for entry in entries:
        key = entry['id']
        item = bindings[key]
        binding = item['binding']
        canonical = Path(entry['ruta']).relative_to(root).as_posix()
        if not canonical.startswith('docs/knowledge/approved/') or index[key]['frontmatter'].get('estado')!='aprobado':
            raise ValueError('not approved')
        projection = _project(entry)
        if projection['meta'] != _manifest_entry(item):
            raise ValueError('canonical projection changed')
        binding.update(canonical_path=canonical,canonical_sha256=common.digest(index[key]['texto'].encode()))
        item['entry']=dict(entry,canonical_path=canonical,titulo=entry.get('title') or key)
    return bindings


def _manifest_entry(item):
    b = item['binding']
    return {'ruta_relativa':b['projection_filename'],'hash':b['projection_hash'],
            'version':b['knowledge_version'],'category':b['category'],'sha256':item['sha256']}


def verify(cfg):
    try:
        start = common.deadline(cfg)
        bindings = _bindings(cfg)
        if not bindings and not (_directory(cfg)/'manifest.json').exists():
            return {'ok':True,'estado':'ok','desfase':[]}
        _read_snapshot(cfg,_limits(cfg),start,bindings)
        return {'ok':True,'estado':'ok','desfase':[]}
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError):
        age = None
        try:
            age = common.delivery.estado(_state(cfg)/'queue',deadline_at=cfg.get('_deadline_at',float('inf'))).get('pendiente_mas_antiguo_s')
        except (ValueError,OSError,TypeError,KeyError):
            pass
        warning = f'Pendiente desde hace {int(age)} s. ' if age else ''
        return {'ok':False,'estado':'incompleto','desfase':['pendiente'],'detalle':_REINDEX,
                'aviso':warning+_REINDEX}


def estado_remoto(record,cfg):
    if record.get('identity') != cfg.get('_identity'):
        return {'status':'terminal'}
    return {'status':'completo' if verify(cfg)['ok'] else 'pendiente'}


def _healthy(cfg,end):
    info = _read_json(cfg,'/health',end,65536)
    return info.get('status')=='ok' and all(
        key not in info or info[key].get('status')=='ok' for key in ('property_graph','ollama'))


def health(cfg):
    row = common.capability
    if validar_config(cfg,common.root(cfg)):
        return common.health([row('bridge','Configuracion incompleta','Revisa base_url y export_dir')])
    end = common.deadline(cfg)
    try:
        up = _healthy(cfg,end)
    except (ValueError,TypeError,KeyError,OSError,AttributeError,RecursionError):
        up = False
    path = _directory(cfg)
    parent = next(p for p in (path,*path.parents) if p.exists())
    checked = verify(dict(cfg,_deadline_at=end)) if up else {'ok':False}
    read = common.authorized(cfg)
    rows = [row('bridge','Disponible' if up else 'Bridge no disponible',None if up else 'Revisa projects.yaml y el servicio'),
            row('carpeta','Destino de exportacion',None if os.access(parent,os.W_OK) else 'Revisa permisos de export_dir'),
            row('indexado','Al dia' if checked['ok'] else 'Indexado pendiente',None if checked['ok'] else checked.get('aviso',_REINDEX)),
            row('lectura','Autorizada' if read else 'Desactivada',None if not read or checked['ok'] else _REINDEX)]
    if not up:
        rows[0]['detalle']+=' . Plantilla manual projects.yaml\nprojects:\n  <proyecto>:\n    input_dir: <export_dir>'
    return common.health(rows)


def puede_leer(cfg):
    allowed = common.authorized(cfg) and not validar_config(cfg,common.root(cfg))
    return {'puede':allowed,'razon':'' if allowed else 'Revisa el destino y read.intents'}


def consultar(cfg, consulta):
    try:
        if not puede_leer(cfg)['puede'] or not common.authorized(cfg,consulta.get('intent','')):
            return common.failure('Intent no autorizado')
        limits = _limits(cfg)
        deadline = min(common.deadline(cfg),time.monotonic()+limits['timeout_ms']/1000)
        bindings = _canonical(cfg,deadline)
        if not _healthy(cfg,deadline):
            return common.failure('Bridge no disponible')
        payload = common.encode({'q':common.clean(consulta['texto'])})
        if len(payload)>limits['max_request_bytes']:
            raise _ReadRejected('limite_consulta')
        chunks, signature = _read_snapshot(cfg,limits,deadline,bindings)
        if bindings!=_canonical(cfg,deadline):
            raise _ReadRejected('canon_changed')
        response = _read_json(cfg,'/query',deadline,limits['max_response_bytes'],payload)
        if (chunks,signature)!=_read_snapshot(cfg,limits,deadline,bindings) or bindings!=_canonical(cfg,deadline):
            raise _ReadRejected('snapshot_changed')
        answer_text = response.get("answer")
        if not isinstance(answer_text, str) or len(answer_text) > limits["max_answer_chars"]:
            raise _ReadRejected("limite_respuesta")
        citations = response.get("citations")
        if not isinstance(citations, list) or not citations or len(citations) > limits["max_source_nodes"]:
            raise _ReadRejected("sin_fuentes_resolubles")
        sources, hits, seen = [], {}, set()
        for citation in citations:
            _remaining(deadline)
            if not isinstance(citation, dict):
                raise _ReadRejected("fuente_no_resoluble")
            node_id = _read_text(citation.get("node_id"), 512)
            if node_id in seen or node_id not in chunks:
                raise _ReadRejected("fuente_no_resoluble")
            seen.add(node_id)
            binding = chunks[node_id]
            filename = citation.get("file_name")
            if filename is not None and filename != binding["projection_filename"]:
                raise _ReadRejected("fuente_no_resoluble")
            score = citation.get("score")
            if score is not None and (type(score) not in (int, float) or not math.isfinite(score)):
                raise _ReadRejected("score_invalido")
            sources.append({"node_id": node_id, "file_name": binding["projection_filename"],
                            "score": score, **binding})
            id_ = binding["canonical_id"]
            entry = bindings[id_]["entry"]
            if id_ not in hits:
                hits[id_] = {"id": id_, "version": entry["version"], "category": entry["category"],
                    "folder": entry["folder"], "estado": "aprobado", "evidencia": entry["evidencia"],
                    "ruta": entry["canonical_path"],
                    "titular": common.clean(entry.get("titulo") or id_),
                    "tags": [common.clean(tag) for tag in entry.get("tags") or []],
                    "score": score}
        cited_ids, cited_files = response.get("cited_node_ids"), response.get("cited_files")
        if (not isinstance(cited_ids, list) or any(not isinstance(x, str) for x in cited_ids) or
                len(cited_ids) != len(set(cited_ids)) or set(cited_ids) != seen or
                not isinstance(cited_files, list) or any(not isinstance(x, str) for x in cited_files) or
                not set(cited_files).issubset({s["file_name"] for s in sources})):
            raise _ReadRejected("fuente_no_resoluble")
        safe_answer = common.clean(answer_text)
        if not safe_answer or len(safe_answer) > limits["max_answer_chars"]:
            raise _ReadRejected("limite_respuesta")
        _remaining(deadline)
        return {"aciertos": list(hits.values()), "descartados": 0, "motivo": "",
                "respuesta_generada": {"texto": safe_answer, "verificacion": "no_verificada",
                    "autoridad": "ninguna", "citas_por_afirmacion": False, "source_nodes": sources,
                    "generation_consistency": "observed_stable_not_atomic"}}
    except (ValueError,KeyError,TypeError,OSError,AttributeError,RecursionError):
        return common.failure('No se pudo vincular la respuesta. ' + _REINDEX)
