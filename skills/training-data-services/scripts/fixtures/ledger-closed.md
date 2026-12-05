---
tasks: demo
estado: completado
creado: 2026-10-01
verificacion: obligatoria
---

# Demo sintética

## Fase 1 — Núcleo

### T-01 — Parser de fechas

- **Descripción**: Añadir un parser de fechas ISO con zona. Clave de prueba: token=abc123def456ghi789
- **Estado**: completado
- **Archivos**: `src/fechas.py`, `tests/test_fechas.py`
- **Verificación**:
  - `pytest -q tests/test_fechas.py` → verde

**Criterios de aceptación**
- [x] Una fecha con zona se normaliza a UTC.
- [x] Una fecha inválida da error con el texto recibido.

### T-02 — Lector de configuración

- **Descripción**: Leer la configuración desde un JSON local.
- **Estado**: completado
- **Archivos**: `src/config.py`
- **Verificación**:
  - `pytest -q tests/test_config.py` → verde

**Criterios de aceptación**
- [x] Una clave desconocida se rechaza.

### T-03 — Exportador de informes

- **Descripción**: Exportar el informe a CSV.
- **Estado**: completado
- **Archivos**: `src/informe.py`
- **Verificación**:
  - `pytest -q tests/test_informe.py` → verde

**Criterios de aceptación**
- [x] El CSV conserva el orden de columnas.

### T-04 — Ayuda de la línea de órdenes

- **Descripción**: Texto de ayuda de la CLI.
- **Estado**: completado
- **Archivos**: `src/cli.py`
- **Verificación**:
  - `pytest -q tests/test_cli.py` → verde

**Criterios de aceptación**
- [x] `--help` lista todas las órdenes.

### T-05 — Idea aplazada

- **Descripción**: Algo que no se hizo.
- **Estado**: cancelado
- **Archivos**: `src/otra.py`

**Criterios de aceptación**
- [ ] Nada.

## Revisión de dos lentes — intento 1: Fase 1 (T-01, T-02)

| # | Grado | Gap | Tarea | Corrección | Evidencia |
|---|---|---|---|---|---|
| 1 | Important | La zona horaria negativa se pierde | T-01 | corregido (fix1, abc1234; test test_zona_negativa) | `src/fechas.py:12` |
| 2 | Minor | Mensaje de error sin la clave | T-02 | descartado (rebatido: el mensaje ya la cita) | `src/config.py:30` |
