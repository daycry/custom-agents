"""Fase `delegacion` de kairos-it.py: el adaptador `kairos` contra el CLI kairos-mem y el servidor reales.

El hogar, el estado y el proyecto son temporales. La credencial se lee de un fichero, viaja solo en el entorno
del proceso hijo y nunca se imprime."""

import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from uuid import NAMESPACE_URL, uuid5

# Consola Windows y tuberías (GOT-005).
for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)

ENV_DELEGACION = ("KAIROS_IT_URL", "KAIROS_IT_PROJECT", "KAIROS_IT_MEM_BIN", "KAIROS_IT_MEM_KEY_FILE")
SALIDA_INCOMPLETA = 3   # nada ha fallado, pero algo no se pudo comprobar
CREDENCIAL = ("KAIROS_MEM_TOKEN", "KAIROS_MEM_RESOURCE")


class SinComprobar(Exception):
    """El entorno no permite comprobarlo: no es un acierto ni un fallo."""


@contextmanager
def entorno(**valores):
    """Cambia variables del proceso y las repone; None la quita."""
    previo = {nombre: os.environ.get(nombre) for nombre in valores}

    def aplicar(cambios):
        for nombre, valor in cambios.items():
            if valor is None:
                os.environ.pop(nombre, None)
            else:
                os.environ[nombre] = valor

    aplicar(valores)
    try:
        yield
    finally:
        aplicar(previo)


class Delegacion:
    def __init__(self, arnes, raiz, url, proyecto, binario, clave, nonce):
        self.arnes, self.raiz, self.url, self.proyecto = arnes, raiz, url, proyecto
        self.binario, self.clave, self.nonce = binario, clave, nonce
        self.salidas, self.creado = [], []
        ruta = raiz / ".claude/knowledge-services/taxonomy.json"
        ruta.parent.mkdir(parents=True)
        ruta.write_text(json.dumps({
            "version": 1,
            "categories": [{"key": "DECISION", "folder": "adr", "min_evidence": "observation",
                            "routing": {"integracion": True}}],
            "backends": {"integracion": {"type": "kairos", "enabled": True, "config": {
                "base_url": url, "project_id": proyecto, "hitos": True, "read": {"enabled": True},
                "allow_remote": os.environ.get("KAIROS_IT_ALLOW_REMOTE") == "1"}}},
        }), encoding="utf-8")
        self.adaptador, self.cfg = arnes.load_backend(raiz, ruta)

    # --- utilidades ---
    def exigir(self, condicion, motivo, dato=None):
        if not condicion:
            detalle = "" if dato is None else ": " + json.dumps(dato, ensure_ascii=False, default=str)[:600]
            raise self.arnes.CheckFailed("delegacion", motivo + detalle)

    def credencial(self, clave=None, url=None):
        return entorno(KAIROS_MEM_TOKEN=clave or self.clave, KAIROS_MEM_RESOURCE=url or self.url)

    def cli(self, *argumentos):
        con_node = self.binario.suffix in (".mjs", ".cjs", ".js")
        orden = ["node", str(self.binario)] if con_node else [str(self.binario)]
        hecho = subprocess.run([*orden, *argumentos], cwd=self.raiz, stdin=subprocess.DEVNULL, capture_output=True,
                               encoding="utf-8", errors="replace", timeout=60)
        self.salidas.append(hecho.stdout + hecho.stderr)
        self.exigir(hecho.returncode == 0, f"kairos-mem {argumentos[0]} salió con {hecho.returncode}", hecho.stdout)
        return hecho.stdout

    def enlazar(self, url=None):
        self.cli("setup", "--url", url or self.url, "--project", self.proyecto, "--yes")

    def salud(self, **cambios):
        salud = self.adaptador.health({**self.cfg, **cambios})
        self.salidas.append(json.dumps(salud, ensure_ascii=False))
        return salud

    def fila(self, salud, nombre):
        fila = next((fila for fila in salud["capacidades"] if fila["nombre"] == nombre), None)
        self.exigir(fila is not None, f"la salud no trae la fila «{nombre}»", salud)
        return fila

    def cliente(self, cfg=None):
        """Llama a kairos-mem sin la comprobación previa del adaptador: aquí se prueba lo que contesta él."""
        return self.adaptador._cliente_escritura(cfg or self.cfg, comprobar=False)[0]

    def estado(self):
        """`status --online` real; un fallo se informa con su causa."""
        respuesta = self.cliente().status()
        self.exigir("datos" in respuesta, "status no respondió", respuesta)
        return respuesta["datos"]

    def llamar(self, herramienta, argumentos, **opciones):
        respuesta = self.cliente().call_tool(herramienta, argumentos, **opciones)
        self.salidas.append(json.dumps(respuesta, ensure_ascii=False))
        return respuesta

    def hito(self, nombre):
        fecha = datetime.now(timezone.utc).isoformat()
        hito = {"tipo": "hito", "slug": f"kairos-it-{self.nonce}-{nombre}", "origen": "tarea", "tarea": "T-01",
                "estado": "completado", "ocurrencia": 1, "fecha": fecha, "title": "Tarea de integración",
                "content": "Hito de prueba del arnés de delegación.", "relaciones": []}
        evento_id, item_id = self.adaptador._identidades_episodicas(hito, self.proyecto, False)
        return hito, {"project_id": self.proyecto, "event_id": evento_id, "item_id": item_id, "version": 1,
                      "session_id": item_id, "agent_id": "custom-agents", "occurred_at": fecha, "generate": False}

    def entregar(self, hito):
        capturado = self.adaptador.capturar([hito], self.cfg)
        drenaje = self.adaptador.drenar_episodios(self.cfg)
        self.salidas.append(json.dumps([capturado, drenaje], ensure_ascii=False, default=str))
        self.exigir(capturado["ok"], "el adaptador no encoló el hito", capturado)

    def recibo(self, evento):
        plazo = self.arnes.monotonic() + self.arnes.EVENT_STATUS_TIMEOUT
        fila = self.arnes.read_event_status(self.cliente(), evento, deadline=plazo)
        self.exigir(fila is not None, "el servidor no tiene el evento")
        return fila["receipt"]

    def sin_evento(self, evento):
        self.exigir(self.arnes.read_event_status(self.cliente(), evento) is None, "el evento está en el servidor")

    def cola(self):
        cola = self.adaptador._cola_episodica(self.raiz, self.cfg)
        return self.adaptador._motor_entrega().outbox.estado(cola)

    # --- comprobaciones, en el orden de COMPROBACIONES ---
    def negociacion_de_version(self):
        hecho = self.adaptador.negociar_kairos_mem()
        self.salidas.append(json.dumps(hecho, default=str))
        self.exigir(hecho["contratos"] == {"cli": "1", "memory": "1"} and hecho["version"], "contratos inesperados", hecho)
        return f"kairos-mem {hecho['version']}"

    def sin_enlace_se_pide_enlazar_y_el_remedio_funciona(self):
        fila = self.fila(self.salud(), "proyecto")
        orden = re.search(r"`kairos-mem (setup [^`]+)`", fila["remedio"] or "")
        self.exigir(orden, "el remedio no trae la orden de enlace", fila)
        self.exigir("kairos-mem login" in fila["remedio"], "falta el inicio de sesión posterior", fila)
        # Los valores los pone quien ejecuta la orden: el remedio nunca copia los del repositorio.
        orden = shlex.split(orden[1].replace("<URL de Kairos>", self.url).replace("<proyecto>", self.proyecto))
        previa = json.loads(self.cli(*orden))
        self.exigir(previa.get("status") == "preview" and not (self.raiz / ".kairos").exists(),
                    "la orden del remedio cambia algo antes de confirmarlo", previa)
        self.cli(*orden, "--yes")
        self.exigir((self.raiz / ".kairos/project.json").is_file(), "la orden del remedio no creó el enlace")

    def salud_sin_sesion(self):
        fila = self.fila(self.salud(), "sesión")
        self.exigir("kairos-mem login" in fila["remedio"], "sin el remedio de inicio de sesión", fila)

    def salud_con_credencial_invalida(self):
        with self.credencial("credencial-invalida-del-arnes"):
            salud = self.salud()
        fila = self.fila(salud, "sesión")
        self.exigir("caducó" in fila["detalle"] and "kairos-mem login" in fila["remedio"], "no se distingue", salud)

    def salud_con_sesion(self):
        with self.credencial():
            salud, datos = self.salud(), self.estado()
        permisos = datos["permissions"]
        self.exigir(isinstance(permisos, list), "el servidor no declaró permisos", datos)
        for nombre, permiso in self.adaptador._PERMISOS_CAPACIDAD.items():
            sana = self.fila(salud, nombre)["estado"] == "sano"
            self.exigir(sana is (permiso in permisos), f"la fila «{nombre}» no refleja los permisos {permisos}", salud)
        return "permisos " + ", ".join(permisos)

    def caducidad_desde_expires_at(self):
        with self.credencial():
            datos = self.estado()
        if datos["expires_at"] is None:
            raise SinComprobar("la credencial no caduca")
        fin = datetime.fromisoformat(datos["expires_at"].replace("Z", "+00:00"))
        dias = (fin - datetime.now(timezone.utc)).days
        fila = self.adaptador._fila_caducidad(datos)
        if dias >= self.adaptador._AVISO_CADUCIDAD_DIAS:
            self.exigir(fila is None, "avisa antes de tiempo", fila)
        else:
            self.exigir(fila and f"{dias} días" in fila["detalle"], "no avisa de la caducidad", fila)
        return f"caduca en {dias} días"

    def lectura(self):
        with self.credencial():
            leido = self.adaptador.consultar(self.cfg, {"texto": "integración", "limit": 1})
        self.salidas.append(json.dumps(leido, ensure_ascii=False, default=str))
        self.exigir(leido["aciertos"] or not leido["motivo"] or leido.get("motivo_semantico"), "la lectura falló", leido)
        return leido.get("motivo_semantico") and f"capa semántica: {leido['motivo_semantico']}"

    def hito_entregado_y_repetido_sin_duplicar(self):
        hito, evento = self.hito("hito")
        with self.credencial():
            self.sin_evento(evento)
            self.creado.append(evento)
            self.entregar(hito)
            recibo = self.recibo(evento)
            self.entregar(hito)
            repetido = self.recibo(evento)
        self.exigir(repetido == recibo and recibo["version"] == 1, "la repetición cambió el recibo", [recibo, repetido])
        self.exigir(not self.cola()["dead-letter"], "hay entregas rechazadas", self.cola())

    def hito_con_la_captura_de_kairos_mem_apagada(self):
        self.cli("setup", "--capture", "off", "--yes")
        hito, evento = self.hito("captura-apagada")
        with self.credencial():
            self.exigir(self.estado()["capture"] is False, "kairos-mem sigue capturando")
            self.exigir(self.fila(self.salud(), "captura")["estado"] == "sano", "la salud da por perdida la captura")
            self.creado.append(evento)
            self.entregar(hito)
            self.recibo(evento)

    def proyecto_distinto_no_envia_nada(self):
        _, evento = self.hito("otro-proyecto")
        self.creado.append(evento)   # si la protección fallase, hay que retirarlo
        otro = {**self.cfg, "project_id": f"{self.proyecto[:50]}-otro"}
        with self.credencial():
            respuesta = self.cliente(otro).call_tool("remember", {"event": evento}, write=True)
            salud = self.adaptador.health(otro)
            self.salidas.append(json.dumps([respuesta, salud], ensure_ascii=False))
            self.exigir(respuesta.get("error") == "resource_mismatch", "no se detecta", respuesta)
            self.sin_evento(evento)
        self.exigir("kairos-mem setup" in self.fila(salud, "proyecto")["remedio"], "sin remedio", salud)

    def recurso_distinto_no_envia_nada(self):
        _, evento = self.hito("otro-recurso")
        self.creado.append(evento)
        with self.credencial(url="http://127.0.0.1:9"):
            respuesta = self.llamar("remember", {"event": evento}, write=True)
        self.exigir(respuesta.get("error") == "resource_mismatch", "no se detecta", respuesta)
        with self.credencial():
            self.sin_evento(evento)

    def salida_64_nombra_sus_causas(self):
        enlace = self.raiz / ".kairos/project.json"
        previo = enlace.read_bytes()
        with entorno(KAIROS_MEM_TOKEN=self.clave, KAIROS_MEM_RESOURCE=None):
            media = self.llamar("search", {"q": "x"})
        enlace.write_text("{roto", encoding="utf-8")
        try:
            with self.credencial():
                roto = self.llamar("search", {"q": "x"})
        finally:
            enlace.write_bytes(previo)
        for respuesta in (media, roto):
            self.exigir(respuesta.get("error") == "usage" and ".kairos/project.json" in respuesta["causa"]
                        and "KAIROS_MEM_RESOURCE" in respuesta["causa"], "no nombra las causas", respuesta)

    def sesion_que_kairos_mem_no_vio(self):
        """Sin registro de la sesión solo puede decir que no lo sabe; ningún hook ha corrido en este perfil."""
        orden = ("status", "--json", "--session-id", f"kairos-it-{self.nonce}")
        ahora = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        for argumentos in (orden, (*orden, "--session-at", ahora)):
            datos = json.loads(self.cli(*argumentos))
            self.exigir("session_captured" in datos and datos["session_captured"] is None, "no dice que no lo sabe", datos)

    def documento_curado(self):
        slug = f"kairos-it-{self.nonce}"
        documento = str(uuid5(NAMESPACE_URL, f"custom-agents:{self.proyecto}/{slug}#g1"))
        args = {"project_id": self.proyecto, "document_id": documento}
        with self.credencial():
            if "publish" not in self.estado()["permissions"]:
                raise SinComprobar("la credencial de prueba no tiene el permiso `publish`")
            aprobado = self.arnes.prepare_approved(self.raiz, slug)
            try:
                self.arnes.run_sync(self.raiz, "knowledge-sync.py", "publicación", "--json", plazo=120)
                self.creado.append(args)
                primero = self.arnes.document_status(self.cliente(), args)
                self.exigir(primero and primero["version"] == 1 and primero["deleted"] is False, "no se publicó", primero)
                self.arnes.run_sync(self.raiz, "knowledge-sync.py", "publicación", "--json", plazo=120)
                segundo = self.arnes.document_status(self.cliente(), args)
                self.exigir(segundo["source_sha256"] == primero["source_sha256"] and segundo["version"] == 1,
                            "la repetición cambió el documento", segundo)
                verificado = self.adaptador.verify(self.cfg)
                self.exigir(verificado["ok"], "el manifiesto no coincide", verificado)
            finally:
                aprobado.unlink()
                retirado = self.adaptador.revoke(slug, self.cfg)
                self.exigir(retirado["ok"], "no se pudo retirar el documento", retirado)
                self.documento_borrado(args)

    def documento_borrado(self, args):
        plazo = self.arnes.monotonic() + self.arnes.EVENT_STATUS_TIMEOUT
        while True:
            fila = self.arnes.document_status(self.cliente(), args)
            if fila and fila["deleted"] is True:
                return
            if self.arnes.monotonic() >= plazo:
                self.exigir(False, "el servidor no da el documento por borrado", fila)
            sleep(0.5)

    def servidor_caido_conserva_el_sobre(self):
        # El puerto queda reservado sin escuchar: nadie más puede ocuparlo ni recibir la credencial.
        with socket.socket() as reservado:
            reservado.bind(("127.0.0.1", 0))
            caido = f"http://127.0.0.1:{reservado.getsockname()[1]}"
            hito, evento = self.hito("servidor-caido")
            self.creado.append(evento)
            with self.credencial():
                self.exigir(self.adaptador.capturar([hito], self.cfg)["ok"], "no se encoló")
            antes = self.cola()
            self.enlazar(caido)
            try:
                with self.credencial(url=caido):
                    salud = self.salud(base_url=caido)     # si no, avisaría antes de que es otra instancia
                    respuesta = self.llamar("search", {"q": "x"})
                    drenaje = self.adaptador.drenar_episodios(self.cfg)
            finally:
                self.enlazar()
        self.salidas.append(json.dumps(drenaje, ensure_ascii=False, default=str))
        self.exigir(respuesta.get("status") == "transitorio", "no es transitorio", respuesta)
        self.exigir(self.fila(salud, "conexión")["estado"] == "degradado", "la salud no lo dice", salud)
        # Los hitos anteriores también pueden estar: aceptados, a la espera del servidor, o ya entregados.
        cola = self.cola()
        self.exigir(antes["outbox"] and cola["outbox"] == antes["outbox"] and not cola["dead-letter"]
                    and cola["done"] == antes["done"], "el sobre no sigue en la cola", [antes, cola])
        with self.credencial():
            self.sin_evento(evento)
        return f"{cola['outbox']} sobres en la cola, ninguno descartado"

    def la_credencial_no_aparece(self):
        clave = self.clave.encode("utf-8")
        self.exigir(clave not in "\n".join(self.salidas).encode("utf-8"), "la credencial sale en una respuesta")
        con_clave = [ruta.name for ruta in self.raiz.parent.rglob("*") if ruta.is_file() and clave in ruta.read_bytes()]
        self.exigir(not con_clave, "la credencial está en un fichero", con_clave)

    def limpiar(self):
        """Lápida por evento que llegó al servidor; devuelve lo que queda sin retirar.

        `creado` se queda solo con lo que se encontró allí: también se registró lo que no debía enviarse."""
        pendientes, encontrados = [], []
        with self.credencial():
            for evento in self.creado:
                if "event_id" not in evento:
                    encontrados.append(evento)  # el documento se retira en su comprobación
                    continue
                en_el_servidor = False
                try:
                    if self.arnes.read_event_status(self.cliente(), evento) is None:
                        continue
                    en_el_servidor = True
                    self.arnes.cleanup_event(self.cliente(), evento, False)
                except Exception as error:  # noqa: BLE001 — se informa de cada resto y se sigue con los demás
                    situacion = "sigue vigente" if en_el_servidor else "no se pudo comprobar"
                    pendientes.append(f"{situacion} el evento {evento['event_id']} ({type(error).__name__})")
                if en_el_servidor:
                    encontrados.append(evento)
        self.creado = encontrados
        return pendientes


COMPROBACIONES = (
    "negociacion_de_version", "sin_enlace_se_pide_enlazar_y_el_remedio_funciona", "salud_sin_sesion",
    "salud_con_credencial_invalida", "salud_con_sesion", "caducidad_desde_expires_at", "lectura",
    "hito_entregado_y_repetido_sin_duplicar", "hito_con_la_captura_de_kairos_mem_apagada",
    "proyecto_distinto_no_envia_nada", "recurso_distinto_no_envia_nada", "salida_64_nombra_sus_causas",
    "sesion_que_kairos_mem_no_vio",
    "documento_curado", "servidor_caido_conserva_el_sobre", "la_credencial_no_aparece",
)


def comprobar(fase, decir):
    """Ejecuta todas las comprobaciones aunque alguna falle: (correctas, fallos, sin comprobar)."""
    cuenta = {"OK": 0, "FALLO": 0, "SIN COMPROBAR": 0}
    for nombre in COMPROBACIONES:
        try:
            detalle = getattr(fase, nombre)()
            resultado = "OK"
        except SinComprobar as motivo:
            resultado, detalle = "SIN COMPROBAR", str(motivo)
        except fase.arnes.CheckFailed as error:
            resultado, detalle = "FALLO", str(error)
        except Exception as error:  # noqa: BLE001 — su texto puede llevar rutas o valores privados
            resultado, detalle = "FALLO", type(error).__name__
        cuenta[resultado] += 1
        decir(f"kairos-it: delegacion {nombre}: {resultado}" + (f" ({detalle})" if detalle else ""))
    return tuple(cuenta.values())


def fase_delegacion(arnes, nonce):
    url, proyecto, binario, fichero = (os.environ[nombre].strip() for nombre in ENV_DELEGACION)
    try:
        clave = Path(fichero).read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        clave = ""
    if not clave:
        print("kairos-it: FALLO requisito: KAIROS_IT_MEM_KEY_FILE no se puede leer o está vacío")
        return 1

    def decir(texto):
        print(" ".join(texto.replace(clave, "[REDACTADO]").split()), flush=True)

    propias = ("KAIROS_IT_ALLOW_REMOTE", "KAIROS_IT_DEBUG", "KAIROS_IT_WORKER", "KAIROS_MEM_LANG")
    aislado = {nombre: None for nombre in os.environ if nombre.startswith("KAIROS_") and nombre not in propias}
    aislado.update(dict.fromkeys(CREDENCIAL))
    with tempfile.TemporaryDirectory(prefix="kairos-it-", ignore_cleanup_errors=True) as temporal:
        base = Path(temporal).resolve()
        raiz = base / "project"
        (raiz / ".git").mkdir(parents=True)
        for carpeta in ("home", "local", "state"):
            (base / carpeta).mkdir()
        aislado.update(HOME=str(base / "home"), USERPROFILE=str(base / "home"), LOCALAPPDATA=str(base / "local"),
                       XDG_STATE_HOME=str(base / "state"), CLAUDE_CONFIG_DIR=str(base / "home/.claude"),
                       KAIROS_MEM_BIN=binario)
        with entorno(**aislado):
            fase = Delegacion(arnes, raiz, url, proyecto, Path(binario), clave, nonce)
            try:
                fase.adaptador._validar_url(url, fase.cfg["allow_remote"])
            except ValueError as error:
                decir(f"kairos-it: FALLO requisito: {error}")
                return 1
            correctas = fallos = sin_comprobar = 0
            try:
                correctas, fallos, sin_comprobar = comprobar(fase, decir)
            finally:
                restos = fase.limpiar()
                for creado in fase.creado:
                    ids = {campo: creado[campo] for campo in ("event_id", "item_id", "document_id") if campo in creado}
                    decir("kairos-it: creado en el servidor (se retira con una lápida): " + json.dumps(ids))
                for resto in restos:
                    decir(f"kairos-it: FALLO limpieza: {resto}")
    fallos += len(restos)
    resultado = "FALLO" if fallos else "INCOMPLETO" if sin_comprobar else "OK"
    decir(f"kairos-it: {resultado} {correctas} comprobaciones, {fallos} fallos, "
          f"{sin_comprobar} sin comprobar")
    return 1 if fallos else SALIDA_INCOMPLETA if sin_comprobar else 0
