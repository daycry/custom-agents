"""Reloj parado para la inspección de la cola que hace `health()`."""
import time
from types import SimpleNamespace


def parar_reloj_de_inspeccion(kairos, monkeypatch):
    """La inspección tiene 0,25 s de reloj real: con la máquina cargada vencen y aparece una fila de más.

    Las pruebas que miden ese plazo inyectan su propio reloj y no llaman aquí."""
    motor = kairos._motor_entrega()
    inspeccionar, ahora = motor.estado, time.monotonic()
    parado = SimpleNamespace(time=time.time, monotonic=lambda: ahora)
    monkeypatch.setattr(motor, "estado", lambda cola, reloj=parado, **opciones: inspeccionar(cola, reloj, **opciones))
