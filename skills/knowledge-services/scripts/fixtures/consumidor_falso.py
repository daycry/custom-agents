"""Almacén en memoria con respuestas programadas para el motor de entrega."""

import json
from collections import deque


def identidad(registro):
    return f"{registro['grupo']}@v{registro['orden']}#{registro['operacion']}"


class ConsumidorFalso:
    def __init__(self, *, confirmar_incierto=False):
        self.llamadas = []
        self.cuerpos_enviados = []
        self.confirmaciones = []
        self.registros = {}
        self.confirmar_incierto = confirmar_incierto
        self._respuestas = {}

    def programar(self, metodo, clave, *respuestas):
        self._respuestas[metodo, clave] = deque(respuestas)

    def _llamar(self, metodo, registro, cfg):
        clave = identidad(registro)
        self.llamadas.append((metodo, clave, cfg["huella_credencial"]))
        respuestas = self._respuestas.get((metodo, clave))
        return respuestas.popleft() if respuestas else None

    def estado_remoto(self, registro, cfg):
        respuesta = self._llamar("estado", registro, cfg)
        if respuesta is not None:
            return respuesta
        clave = identidad(registro)
        if clave in self.registros:
            return {"status": "completo", "recibo": {"id": clave}}
        return {"status": "ausente"}

    def enviar(self, registro, cfg):
        respuesta = self._llamar("enviar", registro, cfg)
        clave = identidad(registro)
        cuerpo = json.dumps(registro, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.cuerpos_enviados.append(cuerpo)
        if respuesta is not None:
            if respuesta["status"] != "incierto" or not self.confirmar_incierto:
                return respuesta
        if clave in self.registros and self.registros[clave] != cuerpo:
            return {"status": "incierto", "error_code": "conflict"}
        if clave not in self.registros:
            self.registros[clave] = cuerpo
            self.confirmaciones.append(clave)
        return respuesta or {"status": "completo", "recibo": {"id": clave}}
