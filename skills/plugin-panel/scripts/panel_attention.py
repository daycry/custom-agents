#!/usr/bin/env python3
"""Qué necesita la atención de la persona: las reglas de la portada, para el panel exportado, el servido y la consola.

Funciones puras: reciben lo ya leído y devuelven `{filas, omitidas, fuentes, completa, frase}`. El JavaScript solo lo
pinta. El orden es fijo (`CASOS`) y dentro de cada caso manda, también siempre igual:

1. `sesion`    sesión de la consola que espera una respuesta; antes la que más lleva esperando
2. `bloqueo`   tarea abierta con el campo `Bloqueada`; antes la fecha más antigua, las que no tienen fecha al final
3. `revision`  tarea abierta con 3 rondas de revisión o más y un hallazgo Critical o Important sin cerrar
4. `desvio`    iniciativa con más de un 50 % de horas reales sobre las estimadas (las dos medidas)
5. `decision`  spec en borrador o evaluación en revisión, si aún no ha empezado ninguna tarea

En los tres últimos, y a igualdad en los demás, va antes la iniciativa más nueva. Una iniciativa cerrada o cancelada no
genera filas. «Nada pendiente de ti» solo se dice cuando se ha leído TODO lo que aplica y en la última lectura: cada
fuente dice si se leyó (`leida`), si faltó algo (`parcial`, `no_leida`) o si en esa pantalla no existe (`no_aplica`). Lo
que no se reconoce o no se puede enlazar cuenta como sin leer; nunca se calla.

Los textos que salen de ledgers, specs o sesiones viajan en `titulo`, `tarea_titulo` y `motivo_atencion`. Toda fila se
construye en `_fila`, que les quita los controles (`limpio`); después `panel_data._scrubbed` oculta y recorta. Los destinos son
ids de forma cerrada, nunca rutas ni enlaces.
"""
from decimal import Decimal, InvalidOperation
import re
import sys

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001

CASOS = ('sesion', 'bloqueo', 'revision', 'desvio', 'decision')
RONDAS = 3
DESVIO = Decimal('1.5')
MAX_FILAS = 20
RUNTIMES = {'claude-code': 'Claude Code', 'codex': 'Codex', 'opencode': 'OpenCode'}
SESION_RE = re.compile(r'[a-f0-9]{32}')
TAREA_RE = re.compile(r'T-[0-9]{1,4}')
EMPEZADA = ('en-progreso', 'en-revision', 'completado')         # cancelar una tarea no es empezar
# Estados que dicen algo de la evaluación: los suyos (`build_dashboard.EVAL_STATES`) y los de una spec, que también se usan.
EVALUACIONES = ('borrador', 'en-progreso', 'en-revision', 'completado', 'cancelado', 'aprobada', 'implementada', 'obsoleta')


# Controles, inversión del sentido del texto, separadores de línea Unicode y sustitutos sueltos.
CONTROLES = re.compile('[' + chr(0) + '-' + chr(0x1f) + chr(0x7f) + '-' + chr(0x9f) + chr(0x202a) + '-' + chr(0x202e) + chr(0x2066) + '-' + chr(0x2069) + chr(0x2028) + '-' + chr(0x2029) + chr(0xd800) + '-' + chr(0xdfff) + ']')


def limpio(valor):
    """El texto sin caracteres de control y ENTERO: el único limpiador del panel (`panel_data._limpio` es este). No
    recorta: los topes son `panel_data._CAPS` y se aplican después de ocultar los datos sensibles; antes, el corte podría
    dejar a la vista un trozo de uno."""
    return None if valor is None else CONTROLES.sub('', str(valor))


def _fila(caso, asunto, titulo, motivo, accion, destino, tarea_titulo=None):
    return {'caso': caso, 'asunto': asunto, 'titulo': limpio(titulo), 'tarea_titulo': limpio(tarea_titulo),
            'motivo_atencion': limpio(motivo), 'accion': accion, 'destino': destino}


def _cifra(valor):
    """Decimal exacto de unas horas: `0.45` frente a `0.3` es justo un 50 % más, no un poco más."""
    try:
        numero = Decimal(str(valor))
        return numero if numero.is_finite() else None
    except InvalidOperation:
        return None


def _texto_cifra(numero, decimales='0.01'):
    return format(numero.quantize(Decimal(decimales)).normalize(), 'f').replace('.', ',')


def _bloqueo(iniciativa, tarea):
    b = tarea['bloqueo']
    motivo = (f"Desde el {b['desde']}: " if b['desde'] else '') + (b['motivo'] or 'sin motivo escrito').rstrip('.') + '.'
    if b['desbloquea']:
        motivo += f" La desbloquea: {b['desbloquea'].rstrip('.')}."
    return _fila('bloqueo', 'Tarea bloqueada', iniciativa['titulo'], motivo, 'Ver la tarea',
                 {'lugar': 'tarea', 'plan': iniciativa['id'], 'tarea': tarea['id']}, tarea['titulo'])


def _revision(iniciativa, tarea, rondas, graves):
    hallazgos = '1 hallazgo grave sigue abierto' if graves == 1 else f'{graves} hallazgos graves siguen abiertos'
    return _fila('revision', 'Revisión que no se cierra', iniciativa['titulo'],
                 f'Lleva {rondas} rondas de revisión y {hallazgos}. Hace falta decidir cómo seguir.', 'Ver los hallazgos',
                 {'lugar': 'tarea', 'plan': iniciativa['id'], 'tarea': tarea['id']}, tarea['titulo'])


def _desvio(iniciativa):
    real, est = (_cifra(iniciativa['horas'][k]) if iniciativa['horas'][k] is not None else None for k in ('real', 'est'))
    if real is None or est is None or est <= 0 or real <= est * DESVIO:
        return None
    return _fila('desvio', 'Más horas de las previstas', iniciativa['titulo'],
                 f'Lleva {_texto_cifra(real)} h y se estimaron {_texto_cifra(est)} h: '
                 f"un {_texto_cifra((real / est - 1) * 100, '0.1')} % más.", 'Ver el plan',
                 {'lugar': 'plan', 'plan': iniciativa['id']})


def _decision(iniciativa, evaluacion):
    if iniciativa['categoria'] == 'borrador':
        documento, asunto, motivo = 'spec', 'Spec por aprobar', 'La spec está en borrador: hace falta aprobarla o descartarla.'
    elif evaluacion == 'en-revision':
        documento, asunto = 'evaluation', 'Evaluación por decidir'
        motivo = 'La evaluación está en revisión: hace falta decir si se sigue adelante o no.'
    else:
        return None
    return _fila('decision', asunto, iniciativa['titulo'], motivo, 'Ver la spec' if documento == 'spec' else 'Ver la evaluación',
                 {'lugar': 'documento', 'plan': iniciativa['id'], 'documento': documento})


def de_iniciativa(iniciativa, registro, tareas, rondas):
    """`(filas, entera)` de una iniciativa abierta; `entera` es falso si algo no se leyó, no se reconoce o no se puede
    enlazar. `iniciativa` es su fila de la cartera; `registro`, el de `build_dashboard`; `tareas` y `rondas`, lo que
    `ledger-view` saca de su ledger."""
    if registro is None or iniciativa['situacion'] == 'sin_datos' or iniciativa['ledger'] not in ('ok', 'sin_ledger'):
        return [], False
    filas, entera = [], True
    for tarea in tareas:
        if tarea['estado'] in ('completado', 'cancelado'):
            continue
        suyas = []
        if tarea['bloqueo']:
            suyas.append(_bloqueo(iniciativa, tarea) | {'_orden': tarea['bloqueo']['desde'] or '9999'})
        n, graves = rondas.get(tarea['id'], (0, 0))
        if n >= RONDAS and graves:
            suyas.append(_revision(iniciativa, tarea, n, graves))
        if suyas and not TAREA_RE.fullmatch(tarea['id']):      # ninguna página abre ese id: no se puede enlazar
            suyas, entera = [], False
        if tarea['estado'] is None and tarea.get('literal'):   # un estado que no se reconoce puede ser cualquiera
            entera = False
        filas += suyas
    desvio = _desvio(iniciativa)
    filas += [desvio] if desvio else []
    if not any(t['estado'] in EMPEZADA for t in tareas):
        evaluacion = next(iter(re.findall(r'[a-z-]+', (registro.get('eval_estado') or '').lower())), None)
        decision = _decision(iniciativa, evaluacion)
        filas += [decision] if decision else []
        if iniciativa['categoria'] in ('ilegible', 'no_reconocido') or registro.get('has_eval') and evaluacion not in EVALUACIONES:
            entera = False                                     # no se sabe si espera una decisión
    return filas, entera


def _plural(n, uno, varios):
    return f'{n} {uno if n == 1 else varios}'


def _resumen(filas, omitidas, fuentes):
    faltan = [f['detalle'] for f in fuentes if f['lectura'] in ('parcial', 'no_leida')]
    completa = not faltan and any(f['lectura'] == 'leida' for f in fuentes)
    total = len(filas) + omitidas
    if total:
        frase = _plural(total, 'asunto espera', 'asuntos esperan') + ' algo de ti.'
        frase += (f' Se muestran los {len(filas)} primeros.' if omitidas else '') + (' Puede haber más: falta algo por leer.' if faltan else '')
    elif completa:
        frase = 'Nada pendiente de ti.'
    else:
        frase = 'No se puede decir si hay algo pendiente de ti: ' + ('falta algo por leer.' if faltan else 'no hay nada que leer.')
    return {'filas': filas, 'omitidas': omitidas, 'fuentes': fuentes, 'completa': completa, 'frase': frase}


def del_roadmap(filas, *, leido, existe=True, sin_leer=0, omitidas=0, completo=True):
    """Atención del panel sin consola. `filas` van en el orden de la cartera; el orden de casos se aplica aquí.
    `sin_leer` = abiertas (o carpetas) de las que no se sabe todo; `omitidas` = carpetas que no se han mirado."""
    ordenadas = sorted(filas, key=lambda f: (CASOS.index(f['caso']), f.get('_orden', '')))
    visibles = [{k: v for k, v in f.items() if k != '_orden'} for f in ordenadas[:MAX_FILAS]]
    if not existe:
        fuente = ('no_aplica', 'Este proyecto no tiene iniciativas en docs/roadmap.')
    elif not leido:
        fuente = ('no_leida', 'No se pudieron leer las iniciativas.')
    elif sin_leer or omitidas or not completo:
        partes = ([_plural(sin_leer, 'abierta no se pudo leer entera', 'abiertas no se pudieron leer enteras')] if sin_leer else []) \
            + ([_plural(omitidas, 'carpeta no se ha mirado', 'carpetas no se han mirado')] if omitidas else [])
        fuente = ('parcial', 'Iniciativas leídas solo en parte' + (': ' + ' y '.join(partes) if partes else '') + '.')
    else:
        fuente = ('leida', 'Iniciativas leídas.')
    return _resumen(visibles, len(ordenadas) - len(visibles), [
        {'id': 'iniciativas', 'lectura': fuente[0], 'detalle': fuente[1]},
        {'id': 'sesiones', 'lectura': 'no_aplica', 'detalle': 'Las sesiones que esperan respuesta solo se ven en la consola.'}])


def caducada(atencion, *, fallo=True):
    """La misma atención cuando no viene de la última lectura (falló, o se está repitiendo una vieja): conserva las filas
    y deja de valer como completa."""
    detalle = ('La última lectura de las iniciativas falló: se muestra la anterior.' if fallo else
               'Las iniciativas se están volviendo a leer: se muestra una lectura de hace más de un minuto.')
    return _resumen(atencion['filas'], atencion['omitidas'], [
        {**f, 'lectura': 'no_leida', 'detalle': detalle} if f['id'] == 'iniciativas' and f['lectura'] != 'no_leida' else f
        for f in atencion['fuentes']])


def con_una_menos(atencion):
    """La misma atención sin su última fila, que pasa a contarse: para que una respuesta quepa en su presupuesto."""
    return _resumen(atencion['filas'][:-1], atencion['omitidas'] + 1, atencion['fuentes'])


def _sesion(sesion):
    hora = re.match(r'(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})', str(sesion.get('updated_at') or ''))
    return _fila('sesion', 'Una sesión espera tu respuesta', sesion['title'],
                 RUNTIMES.get(sesion.get('runtime'), 'Sesión') + (f' espera desde el {hora[1]} a las {hora[2]} (UTC).' if hora else ' espera tu respuesta.'),
                 'Responder', {'lugar': 'sesion', 'sesion': sesion['id']})


def con_sesiones(atencion, sesiones, *, vigente=True):
    """La atención de la consola: la del roadmap (`None` si no hay ninguna lectura) más sus sesiones (`None` si no se
    pudieron leer). `vigente` = la última lectura del roadmap no falló; sin lectura y vigente, es que está en marcha."""
    base = atencion or del_roadmap([], leido=False)
    if atencion is not None and not vigente:
        base = caducada(base)
    iniciativas = next(f for f in base['fuentes'] if f['id'] == 'iniciativas')
    if atencion is None and vigente:
        iniciativas = {**iniciativas, 'detalle': 'Las iniciativas se están leyendo todavía.'}
    esperan = sorted((s for s in sesiones or () if s.get('status') == 'waiting' and SESION_RE.fullmatch(str(s.get('id')))),
                     key=lambda s: str(s.get('updated_at') or ''))
    filas = [_sesion(s) for s in esperan] + base['filas']
    leidas = sesiones is not None
    return _resumen(filas[:MAX_FILAS], base['omitidas'] + max(0, len(filas) - MAX_FILAS), [
        iniciativas,
        {'id': 'sesiones', 'lectura': 'leida' if leidas else 'no_leida',
         'detalle': 'Sesiones de la consola leídas.' if leidas else 'No se pudieron leer las sesiones de la consola.'},
        {'id': 'sesiones_externas', 'lectura': 'no_aplica',
         'detalle': 'Las sesiones abiertas en otras aplicaciones no dicen si esperan respuesta.'}])
