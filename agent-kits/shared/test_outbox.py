#!/usr/bin/env python3
"""Tests de outbox.py (session-end-durable-capture T-01). Ejecutar:
python3 -m pytest -q agent-kits/shared/test_outbox.py

Cola atómica compartida (`agent-kits/shared/outbox.py`, ADR de la spec `session-end-durable-capture`):
`escribir` (idempotente por clave, tmp+rename), `reclamar` (outbox -> processing, exclusivo con dos
procesos), `completar` (-> done/ con manifiesto+hash), `dead_letter` (-> dead-letter/ con causa y
contador de intentos), `estado` (contadores por carpeta) y `purgar` (borrado explícito)."""
import errno
import importlib.util
import json
import os
import shutil
import stat
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "outbox.py")

spec = importlib.util.spec_from_file_location("outbox", SCRIPT)
outbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(outbox)


def _envejecer_reclamado(path, hace_s):
    """Envejece un item YA reclamado (en `processing/`) por `hace_s` segundos: mtime Y el sidecar
    `.claimed_at` (gap 50 de la revisión intento 3 — desde que `reclamar()` escribe ese sidecar como
    respaldo, `_reclamar_huerfanos` lo lee ANTES que el mtime, así que envejecer solo el mtime ya no
    basta para simular un huérfano en los tests)."""
    viejo = time.time() - hace_s
    os.utime(path, (viejo, viejo))
    claimed = path + outbox.CLAIMED_AT_SUFFIX
    if os.path.isfile(claimed):
        with open(claimed, "w", encoding="utf-8") as fh:
            fh.write(str(viejo))


# ------------------------------------------------------------------ escribir

def test_escribir_es_idempotente_por_clave(tmp_path):
    d = tmp_path / "cola"
    p1 = outbox.escribir(str(d), "ev1", {"a": 1})
    p2 = outbox.escribir(str(d), "ev1", {"a": 999})     # payload distinto, MISMA clave
    assert p1 == p2
    with open(p1, encoding="utf-8") as fh:
        assert json.load(fh) == {"a": 1}                # el primero manda; no se reescribe
    assert len([f for f in os.listdir(os.path.join(str(d), "outbox")) if f.endswith(".json")]) == 1


def test_escribir_no_deja_temporal_a_medias(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    nombres = os.listdir(os.path.join(str(d), "outbox"))
    assert nombres == ["ev1.json"]                      # ningún .tmp-* residual tras un write normal


def test_escribir_solo_stdlib_sin_red():
    src = open(SCRIPT, encoding="utf-8").read()
    for prohibido in ("import requests", "import urllib.request", "socket.connect", "import httpx"):
        assert prohibido not in src


# ------------------------------------------------------------------ reclamar

def test_reclamar_mueve_a_processing_y_devuelve_el_item(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    assert item is not None
    assert item["clave"] == "ev1" and item["payload"] == {"a": 1}
    assert os.path.isfile(item["path"])
    assert "processing" in item["path"].replace("\\", "/")
    assert not os.path.exists(os.path.join(str(d), "outbox", "ev1.json"))


def test_reclamar_sin_pendientes_devuelve_none(tmp_path):
    d = tmp_path / "cola"
    assert outbox.reclamar(str(d)) is None


def test_dos_reclamar_concurrentes_uno_gana_otro_none(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    with ThreadPoolExecutor(max_workers=2) as ex:
        futuros = [ex.submit(outbox.reclamar, str(d)) for _ in range(2)]
        resultados = [f.result() for f in futuros]
    ganadores = [r for r in resultados if r is not None]
    perdedores = [r for r in resultados if r is None]
    assert len(ganadores) == 1 and len(perdedores) == 1
    assert ganadores[0]["clave"] == "ev1"


def test_reclamacion_exclusiva_bajo_contencion_repetida(tmp_path):
    """Un rename concurrente no constituye un cerrojo de propiedad en todos los filesystems."""
    with ThreadPoolExecutor(max_workers=2) as ex:
        for i in range(100):
            d = tmp_path / str(i)
            outbox.escribir(str(d), "ev1", {"a": i})
            futuros = [ex.submit(outbox.reclamar, str(d)) for _ in range(2)]
            resultados = [f.result() for f in futuros]
            assert sum(r is not None for r in resultados) == 1, (i, resultados)


def test_reclamar_sin_cerrojo_disponible_conserva_pendiente(tmp_path, monkeypatch):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    real_open = os.open
    def fail_lock(path, *args, **kwargs):
        if os.path.basename(path) == ".claim.lock":
            raise PermissionError("cerrojo no escribible")
        return real_open(path, *args, **kwargs)
    monkeypatch.setattr(outbox.os, "open", fail_lock)
    assert outbox.reclamar(str(d)) is None
    assert (d / "outbox" / "ev1.json").is_file()


def test_reclamar_error_de_transaccion_no_parece_cola_vacia(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    (d / "processing").write_text("carpeta dañada", encoding="utf-8")
    with pytest.raises(OSError):
        outbox.reclamar(str(d))
    assert (d / "outbox" / "ev1.json").is_file()
    (d / "processing").unlink()
    assert outbox.reclamar(str(d))["clave"] == "ev1"


def test_reclamar_rechaza_cerrojo_enlace_sin_abrirlo(tmp_path, monkeypatch):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    externo = tmp_path / "externo"
    externo.write_text("contenido ajeno", encoding="utf-8")
    try:
        (d / ".claim.lock").symlink_to(externo)
    except OSError:
        pytest.skip("El sistema no permite crear enlaces simbólicos")
    real_open = os.open
    def no_abrir_enlace(path, *args, **kwargs):
        assert os.path.basename(path) != ".claim.lock", "se abrió un enlace ajeno"
        return real_open(path, *args, **kwargs)
    monkeypatch.setattr(outbox.os, "open", no_abrir_enlace)
    assert outbox.reclamar(str(d)) is None
    assert (d / "outbox" / "ev1.json").is_file()
    assert externo.read_text(encoding="utf-8") == "contenido ajeno"


def test_reclamar_rechaza_cerrojo_sustituido_antes_de_abrir(tmp_path, monkeypatch):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    (d / ".claim.lock").touch()
    externo = tmp_path / "externo"
    externo.write_text("contenido ajeno", encoding="utf-8")
    real_open = os.open
    def sustituir(path, *args, **kwargs):
        if os.path.basename(path) == ".claim.lock":
            # Simula que la ruta cambia mientras open entrega otro objeto.
            return real_open(externo, *args, **kwargs)
        return real_open(path, *args, **kwargs)
    monkeypatch.setattr(outbox.os, "open", sustituir)
    assert outbox.reclamar(str(d)) is None
    assert (d / "outbox" / "ev1.json").is_file()
    assert externo.read_text(encoding="utf-8") == "contenido ajeno"


# ------------------------------------------------------------------ completar / dead_letter

def test_completar_mueve_a_done_con_manifiesto_y_hash(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    dst = outbox.completar(item, {"cierre": "materializado"})
    assert os.path.isfile(dst) and "done" in dst.replace("\\", "/")
    manifiesto = json.load(open(dst + ".manifest.json", encoding="utf-8"))
    assert manifiesto["cierre"] == "materializado"
    assert len(manifiesto["hash"]) == 64                # sha256 hexdigest


def test_dead_letter_mueve_con_causa_y_cuenta_intentos(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    dst = outbox.dead_letter(item, "envelope venenoso: JSON inválido")
    assert os.path.isfile(dst) and "dead-letter" in dst.replace("\\", "/")
    causa = json.load(open(dst + ".causa.json", encoding="utf-8"))
    assert causa["causa"] == "envelope venenoso: JSON inválido"
    assert causa["intentos"] == 1


def test_dead_letter_no_bloquea_al_resto_de_la_cola(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "malo", {"x": 1})
    outbox.escribir(str(d), "bueno", {"x": 2})
    item1 = outbox.reclamar(str(d))
    outbox.dead_letter(item1, "corrupto")
    item2 = outbox.reclamar(str(d))
    assert item2 is not None
    assert outbox.completar(item2, {}) is not None


# ------------------------------------------------------------------ estado / purgar

def test_estado_cuenta_por_carpeta(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    outbox.escribir(str(d), "ev2", {"a": 2})
    item = outbox.reclamar(str(d))
    outbox.completar(item, {})
    st = outbox.estado(str(d))
    assert st["outbox"] == 1 and st["processing"] == 0 and st["done"] == 1 and st["dead-letter"] == 0
    assert st["durabilidad"] == "ok"


def test_estado_sin_cola_todo_cero(tmp_path):
    d = tmp_path / "no-existe"
    st = outbox.estado(str(d))
    assert st == {"outbox": 0, "processing": 0, "done": 0, "dead-letter": 0, "durabilidad": "ok",
                  "permisos": "ok", "reclamacion": "ok", "en_backoff": 0, "recuperados_claiming": 0}


def test_purgar_sin_confirmar_no_borra(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    assert outbox.purgar(str(d), confirmar=False) is False
    assert os.path.isdir(str(d))


def test_purgar_confirmado_borra_todo(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    assert outbox.purgar(str(d), confirmar=True) is True
    assert not os.path.exists(str(d))


# ------------------------------------------------------------------ revisión intento 1 (gaps 1, 3, 9, 21, 22, 23)

def test_escribir_valida_clave_y_rechaza_escape(tmp_path):
    """Gap 23 (C4 · CWE-22): sin validar `clave`, `../../ESCAPE` crea fuera de la cola."""
    d = tmp_path / "cola"
    with pytest.raises(ValueError):
        outbox.escribir(str(d), "../../ESCAPE", {"a": 1})
    with pytest.raises(ValueError):
        outbox.escribir(str(d), "con espacios", {"a": 1})
    assert not os.path.exists(str(tmp_path / "ESCAPE.json"))


def test_reclamar_reencola_processing_huerfano_por_ttl(tmp_path):
    """Gap 1 (Critical): un item reclamado y nunca completado (corte, excepción) queda en
    `processing/` para siempre hoy; `reclamar` debe barrerlo tras `processing_ttl_s`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    assert item is not None
    # simula que el item lleva más de la TTL en processing/ (proceso interrumpido)
    _envejecer_reclamado(item["path"], 700)
    item2 = outbox.reclamar(str(d), processing_ttl_s=600)
    assert item2 is not None and item2["clave"] == "ev1"
    assert os.path.isfile(os.path.join(str(d), "processing", "ev1.json.intentos"))


def test_reclamar_huerfano_agota_intentos_y_va_a_dead_letter(tmp_path):
    """Gap 1/22: tras MAX_INTENTOS reencolados sin completar, el item va a dead-letter (no se
    pierde silenciosamente, y libera al resto de la cola)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    for _ in range(outbox.MAX_INTENTOS):
        item = outbox.reclamar(str(d), processing_ttl_s=0)
        assert item is not None
        viejo = time.time() - 1
        os.utime(item["path"], (viejo, viejo))
    # una reclamación más: ya alcanzó MAX_INTENTOS → dead-letter, no vuelve a outbox/processing
    assert outbox.reclamar(str(d), processing_ttl_s=0) is None
    st = outbox.estado(str(d))
    assert st["dead-letter"] == 1 and st["outbox"] == 0 and st["processing"] == 0
    causa = json.load(open(os.path.join(str(d), "dead-letter", "ev1.json.causa.json"), encoding="utf-8"))
    assert "reintentos agotados" in causa["causa"]


def test_escribir_no_deja_tmp_a_medias_tras_fallo_a_mitad(tmp_path, monkeypatch):
    """Gap 3 (CA-04): un corte a mitad de la escritura no debe dejar el destino a medias ni un
    `.tmp-*` que nadie limpie."""
    d = tmp_path / "cola"

    real_replace = os.replace

    def publicar_que_falla(a, b):
        raise OSError(errno.ENOSPC, "disco lleno simulado")

    # La publicación es `os.link` (exclusiva); `os.replace` es la vía con E/S delegada.
    monkeypatch.setattr(os, "link", publicar_que_falla)
    monkeypatch.setattr(os, "replace", publicar_que_falla)
    with pytest.raises(OSError):
        outbox.escribir(str(d), "ev1", {"a": 1})
    monkeypatch.setattr(os, "replace", real_replace)
    assert not os.path.exists(os.path.join(str(d), "outbox", "ev1.json"))
    restantes = [f for f in os.listdir(os.path.join(str(d), "outbox")) if ".tmp-" in f]
    assert restantes == []                              # el tmp se limpia aunque `os.replace` falle


def test_limpiar_tmp_huerfanos_borra_planted_y_respeta_ttl(tmp_path):
    """Gap 3/13/21: un `.tmp-<pid>` plantado en outbox/ (o dejado por un corte real) se ignora en
    listados y `replay`/`limpiar_tmp_huerfanos` lo borra al superar la TTL."""
    d = tmp_path / "cola"
    outbox_dir = d / "outbox"
    outbox_dir.mkdir(parents=True)
    plantado = outbox_dir / ".tmp-ev1-999.json"      # prefijo `.tmp-` AL INICIO (gap 35: no basta con "contener" .tmp-)
    plantado.write_text("{incompleto", encoding="utf-8")
    viejo = time.time() - 700
    os.utime(str(plantado), (viejo, viejo))
    assert outbox.reclamar(str(d)) is None              # el .tmp-* no es un candidato válido
    assert outbox.estado(str(d))["outbox"] == 0
    borrados = outbox.limpiar_tmp_huerfanos(str(d), ttl_s=600)
    assert borrados == 1 and not plantado.exists()


def test_purgar_antiguos_borra_done_pero_no_dead_letter(tmp_path):
    """Gap 22: `done/`/`dead-letter/` crecían para siempre; `purgar_antiguos` los acota (lo invoca
    `journal.py replay` sobre `done/`, nunca sobre `dead-letter/`). Gap 33: el filtro es
    `completado_en` del manifiesto, no el mtime del envelope (por eso aquí se reescribe el
    `completado_en` a viejo en vez de tocar solo el mtime del fichero)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "viejo", {"a": 1})
    item = outbox.reclamar(str(d))
    dst = outbox.completar(item, {})
    viejo_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 40 * 86400))
    man = json.load(open(dst + ".manifest.json", encoding="utf-8"))
    man["completado_en"] = viejo_iso
    json.dump(man, open(dst + ".manifest.json", "w", encoding="utf-8"))
    borrados = outbox.purgar_antiguos(str(d), "done", dias=30)
    assert borrados == 1
    assert outbox.estado(str(d))["done"] == 0
    assert not os.path.exists(dst) and not os.path.exists(dst + ".manifest.json")


def test_purgar_antiguos_no_purga_sin_completado_en_ni_por_mtime_viejo(tmp_path):
    """Gap 33 (B6): un envelope que esperó 40 días en la outbox y se materializa HOY no debe
    borrarse en la misma pasada solo porque el fichero (heredado de `outbox/`) tenga mtime viejo;
    lo que manda es `completado_en` (hoy, recién escrito por `completar`)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "viejo-en-outbox", {"a": 1})
    p = os.path.join(str(d), "outbox", "viejo-en-outbox.json")
    viejo = time.time() - 40 * 86400
    os.utime(p, (viejo, viejo))                    # el envelope ES viejo (esperó en outbox/)
    item = outbox.reclamar(str(d))
    dst = outbox.completar(item, {})               # pero se materializa AHORA
    borrados = outbox.purgar_antiguos(str(d), "done", dias=30)
    assert borrados == 0
    assert outbox.estado(str(d))["done"] == 1
    assert os.path.isfile(dst) and os.path.isfile(dst + ".manifest.json")


def test_purgar_antiguos_sin_manifiesto_o_sin_completado_en_no_purga(tmp_path):
    """Gap 33: sin `completado_en` legible, NO se purga (mejor conservar de más)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "sin-manifiesto", {"a": 1})
    item = outbox.reclamar(str(d))
    dst = outbox.completar(item, {})
    viejo = time.time() - 40 * 86400
    os.remove(dst + ".manifest.json")               # manifiesto perdido/inexistente
    os.utime(dst, (viejo, viejo))
    assert outbox.purgar_antiguos(str(d), "done", dias=30) == 0
    assert os.path.isfile(dst)


@pytest.mark.skipif(os.name == "nt", reason="bits de permisos POSIX; Windows requiere comprobación de ACL")
def test_directorios_y_ficheros_de_la_cola_son_privados(tmp_path):
    """Gap 9 (B5/C1 · CWE-538/732): la cola no debe ser world-readable ni sembrarse en git status
    sin control."""
    d = tmp_path / "cola"
    p = outbox.escribir(str(d), "ev1", {"a": 1})
    assert stat.S_IMODE(os.stat(os.path.dirname(p)).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(p).st_mode) & 0o077 == 0


def test_dead_letter_no_fuga_el_handle_de_causa_json(tmp_path):
    """Gap 23 (B15): `dead_letter` abría `causa.json` sin cerrarlo (fuga de fd en Windows, donde un
    handle abierto bloquea el `os.replace` siguiente). Aquí se fuerza un segundo `dead_letter` de
    la MISMA clave (reencolando a mano) para que la lectura+reescritura de `causa.json` ocurra dos
    veces seguidas sin excepción ni fichero bloqueado."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    dst = outbox.dead_letter(item, "primer intento")
    # reencola a mano la misma clave (simula un replay que recapturó y volvió a fallar)
    os.replace(dst, os.path.join(str(d), "outbox", "ev1.json"))
    item2 = outbox.reclamar(str(d))
    dst2 = outbox.dead_letter(item2, "segundo intento")
    with open(dst2 + ".causa.json", encoding="utf-8") as fh:
        assert json.load(fh)["intentos"] == 2


# ------------------------------------------------------------------ revisión intento 2 (gaps 25/26/31/33/40/43/46)

def test_reclamar_refresca_mtime_al_reclamar_no_al_crear(tmp_path):
    """Gap 25 (Critical): el TTL de huérfanos se medía sobre el mtime del envelope (creación), no
    sobre la reclamación. Un envelope que esperó 20 min en `outbox/` (el caso normal: `replay`
    horas después) se entregaba a DOS trabajadores: el segundo `reclamar()` volvía a verlo «viejo»
    en `processing/` nada más reclamarlo y lo re-encolaba mientras el primero seguía trabajando."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    p = os.path.join(str(d), "outbox", "ev1.json")
    viejo = time.time() - 20 * 60          # 20 minutos esperando en outbox/ (> processing_ttl_s=600)
    os.utime(p, (viejo, viejo))
    item = outbox.reclamar(str(d), processing_ttl_s=600)
    assert item is not None
    # un segundo `reclamar()` INMEDIATO no debe ver el item recién reclamado como huérfano
    assert outbox.reclamar(str(d), processing_ttl_s=600) is None
    assert outbox.estado(str(d))["processing"] == 1 and outbox.estado(str(d))["outbox"] == 0
    # ni siquiera 10s después (muy por debajo de la TTL desde la reclamación)
    reciente = time.time() - 10
    os.utime(item["path"], (reciente, reciente))
    assert outbox.reclamar(str(d), processing_ttl_s=600) is None
    assert outbox.estado(str(d))["processing"] == 1


def test_reencolar_con_backoff_no_se_reclama_hasta_pasado_el_no_antes_de(tmp_path):
    """Gap 26 (Critical): un fallo TRANSITORIO agotaba los 3 intentos en milisegundos (el bucle de
    `replay` reclamaba de inmediato el reencolado). Con backoff, el item reencolado no es
    reclamable hasta `no_antes_de`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    resultado = outbox.reencolar_o_dead_letter(item, "fallo transitorio", intentos_max=3, backoff=True)
    assert resultado == outbox.REENCOLADO
    # el item sigue en outbox/ (no en dead-letter) pero no es reclamable todavía: backoff pendiente
    assert outbox.estado(str(d))["outbox"] == 1 and outbox.estado(str(d))["dead-letter"] == 0
    assert outbox.reclamar(str(d)) is None
    sidecar = outbox._leer_sidecar(os.path.join(str(d), "outbox", "ev1.json" + outbox.INTENTOS_SUFFIX))
    assert sidecar["intentos"] == 1 and sidecar["no_antes_de"] > time.time()


def test_reencolar_huerfano_sin_backoff_es_reclamable_de_inmediato(tmp_path):
    """Gap 26: la recuperación de huérfanos de `processing/` (worker muerto, no un fallo del
    código) NO debe llevar backoff — si lo llevara, `test_reclamar_huerfano_agota_intentos_...`
    tardaría minutos en converger y un worker muerto tardaría en recuperarse sin motivo."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    outbox.reencolar_o_dead_letter(item, "huérfano", backoff=False)
    assert outbox.reclamar(str(d)) is not None          # reclamable YA, sin esperar backoff


def test_replay_permanente_tres_pasadas_agota_intentos_y_dead_letter_recuperable(tmp_path, monkeypatch):
    """Gap 26: un fallo PERMANENTE necesita 3 PASADAS separadas (con tiempo simulado entre ellas,
    respetando el backoff) para llegar a dead-letter — no una sola pasada instantánea. Y
    `reintentar_dead_letter` lo recupera a `outbox/` con el contador a 0."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    reloj = [time.time()]
    monkeypatch.setattr(outbox.time, "time", lambda: reloj[0])
    for intento_esperado in (1, 2):
        item = outbox.reclamar(str(d))
        assert item is not None, f"debería poder reclamarse en la pasada {intento_esperado}"
        resultado = outbox.reencolar_o_dead_letter(item, "fallo permanente", intentos_max=3, backoff=True)
        assert resultado == outbox.REENCOLADO
        assert outbox.estado(str(d))["dead-letter"] == 0
        reloj[0] += outbox.BACKOFF_S * intento_esperado + 1      # avanza el reloj más allá del backoff
    item = outbox.reclamar(str(d))
    assert item is not None
    resultado = outbox.reencolar_o_dead_letter(item, "fallo permanente", intentos_max=3, backoff=True)
    assert resultado == outbox.DEAD_LETTER
    st = outbox.estado(str(d))
    assert st["dead-letter"] == 1 and st["outbox"] == 0
    causa = json.load(open(os.path.join(str(d), "dead-letter", "ev1.json.causa.json"), encoding="utf-8"))
    assert causa["intentos"] == 3                       # gap 43: el contador REAL, no 1
    recuperados = outbox.reintentar_dead_letter(str(d))
    assert recuperados == 1
    st2 = outbox.estado(str(d))
    assert st2["dead-letter"] == 0 and st2["outbox"] == 1
    sidecar = outbox._leer_sidecar(os.path.join(str(d), "outbox", "ev1.json" + outbox.INTENTOS_SUFFIX))
    assert sidecar["intentos"] == 0                      # contador a 0 tras el reintento manual


def test_reclamar_con_dead_letter_inutilizable_no_aborta_el_barrido(tmp_path):
    """Gap 31 (B4): el barrido de huérfanos de `processing/` no debe abortar `reclamar()` si
    `dead-letter/` es inutilizable (aquí, un fichero en vez de una carpeta)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    outbox.escribir(str(d), "ev2", {"a": 2})
    item1 = outbox.reclamar(str(d))
    for _ in range(outbox.MAX_INTENTOS - 1):
        _envejecer_reclamado(item1["path"], 700)
        outbox.reclamar(str(d), processing_ttl_s=600)
        item1["path"] = os.path.join(str(d), "processing", "ev1.json")
    _envejecer_reclamado(item1["path"], 700)
    (d / "dead-letter").mkdir(parents=True, exist_ok=True)
    shutil.rmtree(str(d / "dead-letter"))
    (d / "dead-letter").write_text("no soy una carpeta", encoding="utf-8")
    # el siguiente reclamar() intentará mandar ev1 a dead-letter (agotó intentos) y fallará al
    # crear la carpeta; no debe lanzar, y ev2 (independiente) debe seguir siendo reclamable.
    errores = outbox._reclamar_huerfanos(str(d), 600)
    assert errores and errores[0]["clave"] == "ev1"
    item2 = outbox.reclamar(str(d))
    assert item2 is not None and item2["clave"] == "ev2"


def test_estado_durabilidad_degradada_cuando_fsync_falla(tmp_path, monkeypatch):
    """Gap 40: `durabilidad: degradada` no tenía un test que ejercitara la rama (mutante: fijar
    `"ok"` a fuego seguía en verde). Aquí se fuerza que `os.fsync` falle en la escritura."""
    d = tmp_path / "cola"

    def fsync_que_falla(_fd):
        raise OSError("fsync no soportado en este FS simulado")

    monkeypatch.setattr(os, "fsync", fsync_que_falla)
    outbox.escribir(str(d), "ev1", {"a": 1})
    assert outbox.estado(str(d))["durabilidad"] == "degradada"


def test_estado_permisos_degradados_cuando_chmod_falla(tmp_path, monkeypatch):
    """Gap 46: un `chmod 0700/0600` que falla se tragaba sin ninguna señal (mutante: sin marcar
    nada, el test de arriba no lo detectaría)."""
    d = tmp_path / "cola"

    def chmod_que_falla(*a, **k):
        raise OSError("chmod no soportado en este FS simulado")

    monkeypatch.setattr(os, "chmod", chmod_que_falla)
    outbox.escribir(str(d), "ev1", {"a": 1})
    assert outbox.estado(str(d))["permisos"] == "degradados"


def test_dead_letter_propaga_el_intentos_real_no_uno_fijo(tmp_path):
    """Gap 43 (B9): `causa.json` declaraba `intentos: 1` tras 3 reintentos porque no leía el
    sidecar `.intentos`; aquí se fuerza `intentos=5` explícito (como haría `reencolar_o_dead_letter`
    tras agotar los reintentos) y se comprueba que NO se recalcula a 1."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    dst = outbox.dead_letter(item, "agotado", intentos=5)
    causa = json.load(open(dst + ".causa.json", encoding="utf-8"))
    assert causa["intentos"] == 5


# ------------------------------------------------------------------ revisión intento 3 (gaps 50/51/52/58/59)

def test_reclamar_con_utime_roto_no_reclama_nunca_dos_veces(tmp_path, monkeypatch):
    """Gap 50 (B-49): si `os.utime` falla al reclamar (SMB/FUSE/FS sin `utime`), el item NO debe
    quedar visible en `processing/` con un mtime heredado de `outbox/` (eso arriesgaba doble
    entrega, gap 25). Con dos workers concurrentes y `utime` siempre roto, a lo sumo UNO obtiene el
    item — nunca dos — y `estado()["reclamacion"]` queda «degradada»."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})

    def utime_que_falla(*a, **k):
        raise OSError("utime no soportado en este FS simulado")

    monkeypatch.setattr(os, "utime", utime_que_falla)
    with ThreadPoolExecutor(max_workers=2) as ex:
        futuros = [ex.submit(outbox.reclamar, str(d)) for _ in range(2)]
        resultados = [f.result() for f in futuros]
    ganadores = [r for r in resultados if r is not None]
    assert len(ganadores) <= 1, "utime roto no debe permitir doble entrega"
    monkeypatch.undo()
    # el item nunca llegó a reclamarse "de verdad": sigue en outbox/, no perdido, no duplicado
    st = outbox.estado(str(d))
    assert st["outbox"] == 1 and st["processing"] == 0
    assert st["reclamacion"] == "degradada"
    assert not any(f.endswith(".claiming") for f in os.listdir(os.path.join(str(d), "processing")))


def test_reclamar_deja_sidecar_claimed_at_como_respaldo_del_ttl(tmp_path):
    """Gap 50: además del mtime, `reclamar` escribe `<clave>.json.claimed_at`; `_reclamar_huerfanos`
    lo usa como fuente de la edad (mutante: si `reclamar` deja de escribirlo, este test no puede
    comprobar que el barrido lo LEE — así que se verifica también que envejecer SOLO el sidecar,
    dejando el mtime real reciente, sigue disparando el barrido)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    claimed_path = item["path"] + outbox.CLAIMED_AT_SUFFIX
    assert os.path.isfile(claimed_path)
    # mtime real queda "reciente" (no se toca), pero el sidecar dice que se reclamó hace 700 s
    with open(claimed_path, "w", encoding="utf-8") as fh:
        fh.write(str(time.time() - 700))
    item2 = outbox.reclamar(str(d), processing_ttl_s=600)
    assert item2 is not None and item2["clave"] == "ev1"


def test_no_antes_de_con_salto_de_reloj_de_365_dias_es_reclamable(tmp_path):
    """Gap 51 (B-50): un `no_antes_de` corrupto o resultado de un salto de reloj hacia delante (aquí,
    +365 días) no debe dejar el item inalcanzable para siempre — se trata como reclamable."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    sidecar_path = os.path.join(str(d), "outbox", "ev1.json" + outbox.INTENTOS_SUFFIX)
    outbox._escribir_sidecar(sidecar_path, 1, time.time() + 365 * 86400, dir_raiz=str(d))
    assert outbox.reclamar(str(d)) is not None


def test_reencolar_o_dead_letter_topa_no_antes_de_a_backoff_max(tmp_path, monkeypatch):
    """Gap 51: el `no_antes_de` que ESCRIBE `reencolar_o_dead_letter` nunca debe superar
    `BACKOFF_MAX_S` desde ahora, aunque `BACKOFF_S × intentos` fuera mucho mayor."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    monkeypatch.setattr(outbox, "BACKOFF_S", 10_000_000)   # backoff base absurdamente grande
    outbox.reencolar_o_dead_letter(item, "fallo transitorio", intentos_max=99, backoff=True)
    sidecar = outbox._leer_sidecar(os.path.join(str(d), "outbox", "ev1.json" + outbox.INTENTOS_SUFFIX))
    assert sidecar["no_antes_de"] <= time.time() + outbox.BACKOFF_MAX_S + 1


def test_estado_en_backoff_cuenta_items_pendientes(tmp_path):
    """Gap 51: `estado()["en_backoff"]` refleja los items de `outbox/` con backoff pendiente ahora
    mismo (antes esta señal no existía y `replay` no podía distinguir "vacío" de "en backoff")."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    outbox.reencolar_o_dead_letter(item, "fallo transitorio", intentos_max=5, backoff=True)
    assert outbox.estado(str(d))["en_backoff"] == 1


def test_reintentar_ahora_libera_todo_el_backoff_de_outbox(tmp_path):
    """Gap 51: `--reintentar-ahora` (journal.py) usa `outbox.reintentar_ahora`, complementario a
    `reintentar_dead_letter` — pone `no_antes_de` a 0 en TODO `outbox/`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    outbox.reencolar_o_dead_letter(item, "fallo transitorio", intentos_max=5, backoff=True)
    assert outbox.reclamar(str(d)) is None                 # backoff pendiente: no reclamable
    liberados = outbox.reintentar_ahora(str(d))
    assert liberados == 1
    assert outbox.reclamar(str(d)) is not None             # ahora sí


def test_reclamar_recoge_errores_del_barrido_de_huerfanos(tmp_path):
    """Gap 52 (B-51): `_reclamar_huerfanos` calculaba `errores` y `reclamar` los tiraba — un
    envelope atascado en `processing/` (dead-letter/ inutilizable) era invisible para el llamador.
    Con el parámetro `errores=lista`, `reclamar` debe rellenarla."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    outbox.escribir(str(d), "ev2", {"a": 2})
    item1 = outbox.reclamar(str(d))
    for _ in range(outbox.MAX_INTENTOS - 1):
        _envejecer_reclamado(item1["path"], 700)
        outbox.reclamar(str(d), processing_ttl_s=600)
        item1["path"] = os.path.join(str(d), "processing", "ev1.json")
    _envejecer_reclamado(item1["path"], 700)
    (d / "dead-letter").mkdir(parents=True, exist_ok=True)
    shutil.rmtree(str(d / "dead-letter"))
    (d / "dead-letter").write_text("no soy una carpeta", encoding="utf-8")
    errores = []
    item2 = outbox.reclamar(str(d), errores=errores)
    assert errores and errores[0]["clave"] == "ev1"
    assert item2 is not None and item2["clave"] == "ev2"


def test_reclamar_barrido_con_listdir_roto_devuelve_none_sin_lanzar(tmp_path, monkeypatch):
    """Gap 58 (A-54, parte outbox): el `try/except OSError` alrededor del `os.listdir(processing/)`
    del barrido de huérfanos se declaraba "con dientes" sin un test que lo ejercitara de verdad
    (mutante: quitarlo hace que `reclamar()` LANCE en vez de degradar). Aquí se rompe `os.listdir`
    SOLO para `processing/`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    proc_dir = os.path.join(str(d), "processing")
    os.makedirs(proc_dir, exist_ok=True)
    real_listdir = os.listdir

    def listdir_que_rompe_processing(path):
        if os.path.abspath(path) == os.path.abspath(proc_dir):
            raise OSError("processing/ ilegible (simulado)")
        return real_listdir(path)

    monkeypatch.setattr(os, "listdir", listdir_que_rompe_processing)
    item = outbox.reclamar(str(d))                          # nunca lanza: degrada el barrido, sigue reclamando
    assert item is not None and item["clave"] == "ev1"


def test_completar_escribe_manifiesto_antes_de_mover_a_done(tmp_path, monkeypatch):
    """Gap 59 (B-53): si escribir el manifiesto falla (ENOSPC simulado), el envelope debe seguir en
    `processing/` (se reencolará) en vez de quedar materializado en `done/` sin manifiesto ni
    `completado_en` — nunca lo purgaría `purgar_antiguos` ni lo contaría `replay`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    real_escribir_atomico = outbox._escribir_atomico

    def escribir_atomico_que_rompe_el_manifiesto(destino, contenido, dir_raiz=None):
        if destino.endswith(".manifest.json"):
            raise OSError(28, "No space left on device")
        return real_escribir_atomico(destino, contenido, dir_raiz=dir_raiz)

    monkeypatch.setattr(outbox, "_escribir_atomico", escribir_atomico_que_rompe_el_manifiesto)
    with pytest.raises(OSError):
        outbox.completar(item, {"cierre": "materializado"})
    monkeypatch.undo()
    st = outbox.estado(str(d))
    assert st["processing"] == 1 and st["done"] == 0
    assert os.path.isfile(item["path"])                    # el envelope NUNCA se movió a done/
    # tras el "arreglo" del disco, un segundo intento de completar SÍ funciona
    dst = outbox.completar(item, {"cierre": "materializado"})
    assert os.path.isfile(dst) and os.path.isfile(dst + ".manifest.json")


# ------------------------------------------------------------------ micro-pasada T-fix3b (lente fresca sobre el delta de T-fix3): N-1/N-2/N-4

def test_reclamar_recupera_claiming_huerfano_plantado_y_lo_reclama(tmp_path):
    """N-1 (Critical): un `.claiming` huérfano en `processing/` (proceso muerto entre el `os.replace`
    a `.claiming` y el rename final) NO lo ve ningún barrido hoy (`_reclamar_huerfanos`, `estado()`,
    `_localizar` filtran por `endswith('.json')`, y `.claiming` no casa). Plantado y envejecido más de
    `CLAIMING_TTL_S`, `reclamar()` debe devolverlo a `outbox/` y reclamarlo en la misma pasada."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    proc_dir = os.path.join(str(d), "processing")
    outbox._mkdir_privado(proc_dir, dir_raiz=str(d))
    claiming = os.path.join(proc_dir, "ev1.json.claiming")
    os.replace(os.path.join(str(d), "outbox", "ev1.json"), claiming)     # simula el corte a medias
    viejo = time.time() - outbox.CLAIMING_TTL_S - 5
    os.utime(claiming, (viejo, viejo))
    item = outbox.reclamar(str(d))
    assert item is not None and item["clave"] == "ev1"
    assert not os.path.isfile(claiming)
    st = outbox.estado(str(d))
    assert st["recuperados_claiming"] == 1


def test_reclamar_no_recupera_claiming_reciente_bajo_ttl(tmp_path):
    """Mutante de guarda: un `.claiming` con menos de `CLAIMING_TTL_S` de edad es una reclamación EN
    CURSO legítima (otro `reclamar()` a mitad de sus tres pasos) — no debe tocarse todavía."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    proc_dir = os.path.join(str(d), "processing")
    outbox._mkdir_privado(proc_dir, dir_raiz=str(d))
    claiming = os.path.join(proc_dir, "ev1.json.claiming")
    os.replace(os.path.join(str(d), "outbox", "ev1.json"), claiming)
    assert outbox.reclamar(str(d)) is None                 # nada más pendiente; el claiming es reciente
    assert os.path.isfile(claiming)
    assert outbox.estado(str(d))["recuperados_claiming"] == 0


def test_reclamar_sigkill_real_deja_claiming_huerfano_y_se_recupera(tmp_path):
    """N-1: reproducción con SIGKILL REAL dentro de `os.utime` (no monkeypatch): un subproceso mueve
    el envelope a `.claiming` y se suicida antes del rename final. El `.claiming` queda huérfano;
    envejecido, el siguiente `reclamar()` en el proceso de test lo recupera."""
    import signal
    import subprocess
    import sys
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    script = (
        "import os, sys, signal, importlib.util\n"
        f"spec = importlib.util.spec_from_file_location('outbox', {SCRIPT!r})\n"
        "outbox = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(outbox)\n"
        f"d = {str(d)!r}\n"
        "proc_dir = os.path.join(d, 'processing')\n"
        "outbox._mkdir_privado(proc_dir, dir_raiz=d)\n"
        "src = os.path.join(d, 'outbox', 'ev1.json')\n"
        "claiming = os.path.join(proc_dir, 'ev1.json.claiming')\n"
        "os.replace(src, claiming)\n"
        "os.kill(os.getpid(), signal.SIGKILL)\n"          # muere ANTES del os.utime/rename final
    )
    proc = subprocess.run([sys.executable, "-c", script], timeout=10)
    if os.name != "nt":
        assert proc.returncode == -signal.SIGKILL
    claiming = os.path.join(str(d), "processing", "ev1.json.claiming")
    assert os.path.isfile(claiming)                        # el SIGKILL real dejó el huérfano
    assert not os.path.isfile(os.path.join(str(d), "outbox", "ev1.json"))
    viejo = time.time() - outbox.CLAIMING_TTL_S - 5
    os.utime(claiming, (viejo, viejo))
    item = outbox.reclamar(str(d))
    assert item is not None and item["clave"] == "ev1"


def test_reclamar_revierte_claiming_a_outbox_si_falla_el_rename_final(tmp_path, monkeypatch):
    """N-1 (d): si el `os.replace(claiming, dst)` final falla, el item debe deshacerse — volver a
    `outbox/` — en vez de un `continue` a secas que deja el `.claiming` varado en `processing/`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    real_replace = os.replace
    llamadas = {"n": 0}

    def replace_que_rompe_solo_el_rename_final(src, dst, *a, **k):
        if str(src).endswith(".claiming") and not str(dst).endswith(".claiming"):
            llamadas["n"] += 1
            if llamadas["n"] == 1:            # el rename final (claiming -> dst): se rompe UNA vez
                raise OSError("rename final simulado roto")
        return real_replace(src, dst, *a, **k)   # el revert (claiming -> src) sí debe funcionar

    monkeypatch.setattr(os, "replace", replace_que_rompe_solo_el_rename_final)
    item = outbox.reclamar(str(d))
    monkeypatch.undo()
    assert item is None
    st = outbox.estado(str(d))
    assert st["outbox"] == 1 and st["processing"] == 0
    assert not any(f.endswith(".claiming") for f in os.listdir(os.path.join(str(d), "processing")))
    assert outbox.reclamar(str(d)) is not None              # tras deshacerse, vuelve a ser reclamable


def test_escribir_no_reescribe_si_ya_hay_un_claiming_huerfano_con_esa_clave(tmp_path):
    """N-1 (c): `_localizar` debe considerar un `.claiming` en `processing/` como "existe" — sin
    esto, `escribir()` con la MISMA clave de un envelope reclamándose (o huérfano) crea un segundo
    envelope en `outbox/`, rompiendo la idempotencia por clave (CA-03)."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    proc_dir = os.path.join(str(d), "processing")
    outbox._mkdir_privado(proc_dir, dir_raiz=str(d))
    claiming = os.path.join(proc_dir, "ev1.json.claiming")
    os.replace(os.path.join(str(d), "outbox", "ev1.json"), claiming)
    p = outbox.escribir(str(d), "ev1", {"a": 999})
    assert p == claiming
    assert not os.path.isfile(os.path.join(str(d), "outbox", "ev1.json"))


def test_manifiesto_huerfano_en_done_no_es_envelope_ni_se_reclama(tmp_path):
    """N-2: el manifiesto se escribe DIRECTAMENTE en `done/<clave>.json.manifest.json` (destino
    final) ANTES de mover el envelope — nunca pasa por `processing/` con un nombre que casa
    `endswith('.json')`. Un manifiesto huérfano en `done/` (sin su envelope) no debe contarse como
    envelope ni ser devuelto por `reclamar()`."""
    d = tmp_path / "cola"
    done_dir = os.path.join(str(d), "done")
    outbox._mkdir_privado(done_dir, dir_raiz=str(d))
    manifest_path = os.path.join(done_dir, "ev1.json.manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump({"hash": "x", "completado_en": outbox._iso_now()}, fh)
    assert outbox.reclamar(str(d)) is None
    st = outbox.estado(str(d))
    assert st["done"] == 0


def test_purgar_antiguos_purga_manifiesto_huerfano_por_su_completado_en(tmp_path):
    """N-2: un manifiesto huérfano en `done/` (corte entre escribirlo y mover el envelope) es
    inofensivo — `purgar_antiguos` lo purga por su propio `completado_en`, igual que un par
    completo, en vez de dejarlo crecer para siempre."""
    d = tmp_path / "cola"
    done_dir = os.path.join(str(d), "done")
    outbox._mkdir_privado(done_dir, dir_raiz=str(d))
    manifest_path = os.path.join(done_dir, "ev1.json.manifest.json")
    hace_40_dias = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 40 * 86400))
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump({"hash": "x", "completado_en": hace_40_dias}, fh)
    borrados = outbox.purgar_antiguos(str(d), "done", 30)
    assert borrados == 1
    assert not os.path.isfile(manifest_path)


def test_completar_no_escribe_manifiesto_temporal_en_processing(tmp_path):
    """N-2: elimina cualquier `*.json.manifest.json` en `processing/` — el manifiesto va directo a
    `done/`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    outbox.completar(item, {"cierre": "materializado"})
    proc_dir = os.path.join(str(d), "processing")
    assert not any(f.endswith(".manifest.json") for f in os.listdir(proc_dir))


def test_completar_corte_entre_manifiesto_y_envelope_es_recuperable(tmp_path, monkeypatch):
    """N-2: corte simulado ENTRE escribir el manifiesto en `done/` y mover el envelope — el envelope
    sigue en `processing/`, y un segundo `completar()` sobrescribe el manifiesto sin error (write
    idempotente) y termina en `done/`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    real_mover = outbox._mover_desde_processing
    llamadas = {"n": 0}

    def mover_que_rompe_la_primera_vez(item_, subdir):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            raise OSError("corte simulado tras escribir el manifiesto en done/")
        return real_mover(item_, subdir)

    monkeypatch.setattr(outbox, "_mover_desde_processing", mover_que_rompe_la_primera_vez)
    with pytest.raises(OSError):
        outbox.completar(item, {"cierre": "materializado"})
    monkeypatch.undo()
    st = outbox.estado(str(d))
    assert st["processing"] == 1 and st["done"] == 0
    manifest_path = os.path.join(str(d), "done", "ev1.json.manifest.json")
    assert os.path.isfile(manifest_path)                    # el manifiesto YA está en done/
    dst = outbox.completar(item, {"cierre": "materializado"})   # segundo intento: idempotente, sin error
    assert os.path.isfile(dst) and os.path.isfile(dst + ".manifest.json")


# ------------------------------------------------------------------ ceder_paso (gap 128/139,
# knowledge-services T-07-fix3: primitiva unica del formato de sidecars — antes reimplementada a
# mano en knowledge-sync.py)

def test_ceder_paso_devuelve_a_outbox_sin_incrementar_intentos(tmp_path, monkeypatch):
    """Reloj simulado (`outbox.time.time`), NUNCA `time.sleep` real: en una corrida de la suite
    completa (150+ tests, ~30s) un margen de milisegundos reales es demasiado fragil (LES-Windows:
    comparar tiempos de reloj real entre asserts consecutivos es flaky bajo carga de CI/antivirus)."""
    reloj = [1_000_000.0]
    monkeypatch.setattr(outbox.time, "time", lambda: reloj[0])
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ajeno", {"a": 1})
    item = outbox.reclamar(str(d))
    assert item is not None
    ok = outbox.ceder_paso(item, cortesia_s=5.0)
    assert ok is True
    st = outbox.estado(str(d))
    assert st["outbox"] == 1 and st["processing"] == 0
    sidecar = outbox._leer_sidecar(os.path.join(str(d), "outbox", "ajeno.json" + outbox.INTENTOS_SUFFIX))
    assert sidecar["intentos"] == 0            # NUNCA se incrementa (no es un fallo suyo)
    assert sidecar["no_antes_de"] > reloj[0]
    assert outbox.reclamar(str(d)) is None     # cortesia vigente: no reclamable de inmediato
    reloj[0] += 5.1                            # avanza el reloj simulado, sin sleep real
    assert outbox.reclamar(str(d)) is not None  # pasada la cortesia, vuelve a ser reclamable


def test_ceder_paso_preserva_intentos_previos_de_un_reencolado_anterior(tmp_path):
    """Un envelope que YA fallo una vez (intentos=1 por un `reencolar_o_dead_letter` previo) y que
    ahora es "ajeno" para esta corrida no debe perder ni ganar intentos al cederle el paso."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    outbox.reencolar_o_dead_letter(item, "fallo transitorio previo", backoff=False)
    item2 = outbox.reclamar(str(d))
    assert item2 is not None
    outbox.ceder_paso(item2, cortesia_s=0.05)
    sidecar = outbox._leer_sidecar(os.path.join(str(d), "outbox", "ev1.json" + outbox.INTENTOS_SUFFIX))
    assert sidecar["intentos"] == 1            # el 1 previo se conserva TAL CUAL, no sube a 2


def test_ceder_paso_ruta_inexistente_devuelve_false_sin_lanzar(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))
    os.remove(item["path"])  # recogido por otro proceso entre medias
    assert outbox.ceder_paso(item) is False


# ------------------------------------------------------------------ T-05 (auditoria-astra): creación exclusiva

def test_creacion_exclusiva_escribir_no_pisa_un_sobre_publicado_entre_la_comprobacion_y_la_escritura(tmp_path, monkeypatch):
    """Dos productores comprueban la clave a la vez (ninguno ve el sobre del otro) y publican:
    el primero manda. Con `os.replace`, el segundo pisaba el sobre ya publicado."""
    d = tmp_path / "cola"
    monkeypatch.setattr(outbox, "_localizar", lambda dir_, clave: None)   # ventana TOCTOU forzada
    p1 = outbox.escribir(str(d), "ev1", {"lote": "A"})
    p2 = outbox.escribir(str(d), "ev1", {"lote": "B"})
    assert p1 == p2
    with open(p1, encoding="utf-8") as fh:
        assert json.load(fh) == {"lote": "A"}, "el segundo productor sobrescribió el sobre publicado"
    assert [f for f in os.listdir(os.path.join(str(d), "outbox"))] == ["ev1.json"]


def test_creacion_exclusiva_crear_con_el_mismo_lote_es_idempotente(tmp_path):
    d = tmp_path / "cola"
    crear = getattr(outbox, "crear", None)
    assert crear is not None, "outbox no ofrece creación exclusiva (`crear`)"
    p1 = crear(str(d), "sync-1", {"ops": [1, 2]})
    p2 = crear(str(d), "sync-1", {"ops": [1, 2]})
    assert p1 == p2
    item = outbox.reclamar(str(d))
    outbox.completar(item)
    assert crear(str(d), "sync-1", {"ops": [1, 2]}).endswith(os.path.join("done", "sync-1.json"))


def test_creacion_exclusiva_crear_con_otro_lote_falla_de_forma_explicita(tmp_path, monkeypatch):
    d = tmp_path / "cola"
    crear = getattr(outbox, "crear", None)
    assert crear is not None, "outbox no ofrece creación exclusiva (`crear`)"
    crear(str(d), "sync-1", {"ops": ["A"]})
    with pytest.raises(getattr(outbox, "ClaveOcupada", FileExistsError)):
        crear(str(d), "sync-1", {"ops": ["B"]})
    monkeypatch.setattr(outbox, "_localizar", lambda dir_, clave: None)   # también en la carrera
    with pytest.raises(FileExistsError):
        crear(str(d), "sync-1", {"ops": ["B"]})
    with open(os.path.join(str(d), "outbox", "sync-1.json"), encoding="utf-8") as fh:
        assert json.load(fh) == {"ops": ["A"]}
    assert sorted(os.listdir(os.path.join(str(d), "outbox"))) == ["sync-1.json"]


def test_creacion_exclusiva_reclamar_por_clave_ignora_los_demas_pendientes(tmp_path):
    d = tmp_path / "cola"
    outbox.escribir(str(d), "a-primero", {"x": 1})
    outbox.escribir(str(d), "b-mio", {"x": 2})
    try:
        item = outbox.reclamar(str(d), clave="b-mio")
    except TypeError:
        item = None
    assert item is not None and item["clave"] == "b-mio" and item["payload"] == {"x": 2}
    assert outbox.estado(str(d))["outbox"] == 1      # el ajeno sigue en la cola, sin cortesía
    assert outbox._leer_sidecar(os.path.join(str(d), "outbox", "a-primero.json" + outbox.INTENTOS_SUFFIX))["no_antes_de"] == 0.0


# ------------------------------------------------------------------ T-05 fix1 (auditoria-astra)

def test_escribir_atomico_limpia_el_temporal_si_falla_el_reemplazo(tmp_path, monkeypatch):
    """Fila 4 del intento 1: `_escribir_atomico` (manifiestos, `.causa.json`, sidecars) no deja un
    `.tmp-*` si el `os.replace` final falla; el item sigue en `processing/`."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    item = outbox.reclamar(str(d))

    def replace_que_falla(a, b):
        raise OSError(errno.ENOSPC, "disco lleno simulado")
    monkeypatch.setattr(outbox.os, "replace", replace_que_falla)
    with pytest.raises(OSError):
        outbox.completar(item)
    monkeypatch.undo()
    assert [f for f in os.listdir(os.path.join(str(d), "done")) if f.startswith(".tmp-")] == []
    assert os.path.isfile(item["path"])


def _sin_enlaces(monkeypatch, numero=errno.EPERM):
    def link(a, b):
        raise OSError(numero, "Operation not permitted")
    monkeypatch.setattr(outbox.os, "link", link)
    monkeypatch.setattr(outbox, "_RENAME_NO_PISA", False, raising=False)   # vfat/exFAT/FUSE en POSIX


@pytest.mark.parametrize("numero", [errno.EPERM, errno.EACCES, errno.EINVAL])
def test_creacion_exclusiva_sin_enlaces_duros_en_posix_sigue_publicando(tmp_path, monkeypatch, numero):
    """Fila 3: sin enlaces duros (vfat, exFAT, FUSE; SMB con EACCES) se publica con O_EXCL del
    destino y luego el contenido; nunca sobrescribe ni deja temporales."""
    d = tmp_path / "cola"
    _sin_enlaces(monkeypatch, numero)
    p = outbox.crear(str(d), "sync-1", {"ops": ["A"]})
    assert outbox.crear(str(d), "sync-1", {"ops": ["A"]}) == p
    with pytest.raises(outbox.ClaveOcupada):
        outbox.crear(str(d), "sync-1", {"ops": ["B"]})
    monkeypatch.setattr(outbox, "_localizar", lambda dir_, clave: None)   # carrera
    with pytest.raises(FileExistsError):
        outbox.crear(str(d), "sync-1", {"ops": ["B"]})
    assert outbox.escribir(str(d), "sync-1", {"ops": ["C"]}) == p
    with open(p, encoding="utf-8") as fh:
        assert json.load(fh) == {"ops": ["A"]}
    assert sorted(os.listdir(os.path.join(str(d), "outbox"))) == ["sync-1.json"]


def test_reclamar_ignora_un_sobre_a_medio_escribir_y_recoge_el_abandonado(tmp_path):
    """Fila 3: el destino reservado con O_EXCL existe vacío hasta que llega el contenido; un lector
    no lo reclama mientras es reciente y lo entrega como ilegible cuando quedó abandonado."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "otro", {"x": 1})
    reservado = d / "outbox" / "a-medias.json"
    reservado.write_bytes(b"")
    assert outbox.reclamar(str(d), clave="a-medias") is None
    assert reservado.is_file()
    viejo = time.time() - outbox.CLAIMING_TTL_S - 5
    os.utime(reservado, (viejo, viejo))
    item = outbox.reclamar(str(d), clave="a-medias")
    assert item is not None and item["payload"] is None


class _Cerrojo:
    """Mantiene `.claim.lock` bloqueado desde otro descriptor, como otra corrida."""

    def __init__(self, d):
        self.path = os.path.join(str(d), ".claim.lock")

    def __enter__(self):
        self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return self

    def __exit__(self, *exc):
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)
        os.close(self.fd)


def _motivo_de(d, clave):
    """Último motivo que `reclamar(..., motivo=[])` da para no entregar (None si no lo informa)."""
    motivo = []
    try:
        item = outbox.reclamar(str(d), clave=clave, motivo=motivo)
    except TypeError:
        item = None
    assert item is None
    return motivo[-1] if motivo else {"motivo": None}


def test_reclamar_informa_el_motivo_cuando_no_entrega(tmp_path):
    """Fila 2: `reclamar(..., motivo=[])` distingue cerrojo ocupado, cerrojo no usable, backoff y
    nada pendiente."""
    d = tmp_path / "cola"
    outbox.escribir(str(d), "ev1", {"a": 1})
    with _Cerrojo(d):
        assert _motivo_de(d, "ev1")["motivo"] == "cerrojo_ocupado"
    item = outbox.reclamar(str(d), clave="ev1")
    outbox.reencolar_o_dead_letter(item, "fallo", backoff=True)
    motivo = _motivo_de(d, "ev1")
    assert motivo["motivo"] == "backoff" and motivo["intentos"] == 1
    assert motivo["no_antes_de"].endswith("Z")
    assert _motivo_de(d, "otro")["motivo"] == "sin_pendientes"
    os.remove(os.path.join(str(d), ".claim.lock"))
    os.mkdir(os.path.join(str(d), ".claim.lock"))
    assert _motivo_de(d, "ev1")["motivo"] == "cerrojo_inutilizable"
