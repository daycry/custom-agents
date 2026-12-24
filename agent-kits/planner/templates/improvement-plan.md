<!--
  TEMPLATE: improvement-plan.md  · usado por el agente `planner`
  Sustituye todos los {{PLACEHOLDER}}. Borra este comentario y las notas <!-- guía --> al generar.
  Estados válidos: borrador · en-progreso · en-revision · completado · cancelado
  Prioridad: Baja · Media · Alta · Crítica
  El bloque `generacion:` (frontmatter YAML, PRIMERA línea del fichero generado) registra el
  coste real de producir este documento; lo rellena `usage-meter.py close` (kit shared).
  Semántica: fechas = contexto · tokens = medida · horas = tokens × ratio calibrado.
-->
---
design: n/a               # design.md si el agente architect hizo el paso de diseño (regla 7); n/a si no
test-plan: test-plan.md   # con UI: `test-plan.md`. SIN UI: la línea entera es
                          # test-plan: n/a (sin UI)
                          # (literal exacto: lo leen /dev-cycle Fase 3 y qa — ADR-017, hueco E1)
generacion:
  inicio: {{ISO-8601}}
  fin: {{ISO-8601}}
  fuente: medido          # medido | estimado (degradación: nunca bloquea)
  # Si close devuelve fuente_id, ventana_id y revision_medicion, copia los tres
  # campos sin modificarlos. Omítelos si no aparecen; no inventes placeholders.
  # Conserva también medicion_persistida como booleano si aparece, junto con sus avisos.
  tokens_reales: { entrada: {{N}}, salida: {{N}}, cache_creacion: {{N}}, cache_lectura: {{N}} }
  eur: {{N.NN | null}}
  horas_ia: {{N.NN}}
  duracion: {{XhYm}}      # usage-meter.py fmt — 32m · 1h 32m · 18h
  ratio_usado: {{N}}
---

# {{YYYY-MM-DD-slug}}

> {{Título legible del plan — una frase que lo resuma}}

| | |
|---|---|
| **Fecha** | {{YYYY-MM-DD}} |
| **Estado** | borrador |
| **Tipo** | {{Nueva Funcionalidad / Refactor / Bugfix / Infra / Investigación}} |
| **Prioridad** | Media |
| **Solicitante** | {{nombre}} |
| **Responsable** | {{nombre}} |
| **Spec** | {{[`spec.md`](spec.md) — o «n/a»}} |
| **Evaluación** | {{[`evaluation.md`](evaluation.md) — o «n/a»}} |
| **Diseño** | {{[`design.md`](design.md) — opción elegida O<n> — o «n/a» (sin paso de diseño)}} |

---

## Cuadro de mando

| Métrica | Estimado | Real | Confianza |
|--------|---------|------|-----------|
| Tiempo humano | **{{X}}h** ({{X}}h base +20 %) | {{0}}h | {{Alta / Media / Baja}} |
| Tiempo IA (ejecución) | **{{X}}h** (+ {{X}}h supervisión) | {{0}}h | {{Alta / Media / Baja}} |
| Coste total | **{{X}} €** | {{0}} € | {{Alta / Media / Baja}} |
| Tokens IA | **{{X}}** (in {{X}} / out {{X}}) | {{0}} | {{Alta / Media / Baja}} |
| Multiplicador productividad | **×{{X}}** | — | — |
| Tareas | **{{N}}** | {{0}} hechas | — |

<!-- guía: "Confianza" refleja lo firme que es la estimación dado lo que se sabe hoy. -->

---

## Estimación por fase

| Fase | Estimado (h) | Tokens (in / out) | Coste € |
|------|-------------|-------------------|---------|
| {{Fase 1 — nombre}} | {{0.5}} | {{20k}} / {{8k}} | {{X}} |
| {{Fase 2 — nombre}} | {{1.0}} | {{40k}} / {{15k}} | {{X}} |
| {{Fase 3 — nombre}} | {{1.5}} | {{60k}} / {{20k}} | {{X}} |
| {{Fase N — Testing}} | {{0.5}} | {{15k}} / {{5k}} | {{X}} |
| **Total** | **{{X}}h** | **{{X}} / {{X}}** | **{{X}} €** |

---

## Presupuesto económico

**Coste = (horas × tarifa) + coste de tokens de IA.** Todos los importes en **EUR**.

### Supuestos (ajustables)

| Parámetro | Valor | Nota |
|-----------|-------|------|
| Tarifa de desarrollo | {{50}} €/h | Configurable por proyecto/perfil |
| Modelo IA asumido | {{claude-opus-4-8}} | Modelo previsto para la ejecución |
| Precio input | {{X}} € / 1M tokens | Verificar tarifa vigente antes de fijar el presupuesto |
| Precio output | {{X}} € / 1M tokens | Verificar tarifa vigente |
| Tipo de cambio | {{1 USD = 0.92 €}} | Si la tarifa del proveedor está en USD |
| Margen de contingencia | {{20}} % | Colchón por imprevistos; sobre horas base (humanas e IA) |

### Desglose

| Concepto | Cálculo | Importe |
|----------|---------|---------|
| Desarrollo (humano, base) | {{X}}h × {{50}} €/h | {{X}} € |
| Margen de contingencia | +{{20}} % sobre desarrollo base | {{X}} € |
| Tokens IA (input) | {{X}} tok × precio | {{X}} € |
| Tokens IA (output) | {{X}} tok × precio | {{X}} € |
| **Total estimado (con margen)** | | **{{X}} €** |

<!-- guía: las horas son estimación BASE (sin colchón). El margen de contingencia (+20 % por defecto)
     se aplica sobre las horas base humanas e IA. Muestra base y total con margen.
     Si no hay ejecución por IA, deja el bloque de tokens a 0 y decláralo. -->

---

## Previsión de tokens (por fase)

Estimación del consumo de tokens del modelo por fase. Base: {{modelo}} · precios de la tabla de supuestos.

| Fase | Input (tok) | Output (tok) | Total (tok) | Coste € |
|------|------------|-------------|-------------|---------|
| {{Fase 1}} | {{20k}} | {{8k}} | {{28k}} | {{X}} |
| {{Fase 2}} | {{40k}} | {{15k}} | {{55k}} | {{X}} |
| {{Fase N}} | {{15k}} | {{5k}} | {{20k}} | {{X}} |
| **Total** | **{{X}}** | **{{X}}** | **{{X}}** | **{{X}} €** |

**Método de estimación:** {{breve explicación — p. ej. nº de ficheros a leer × tamaño medio + generación de código/tests}}.

---

## Productividad IA (humano vs. IA)

Compara el esfuerzo **humano** estimado con el tiempo que tardaría un **agente de IA** en ejecutarlo (más la supervisión humana necesaria). Cifras aproximadas; declara los supuestos.

| KPI | Valor |
|-----|-------|
| Horas humanas estimadas | {{X}} h |
| Horas IA (ejecución) | {{X}} h |
| Supervisión humana | {{X}} h |
| **Horas totales (IA + supervisión)** | **{{X}} h** |
| Horas ahorradas | {{X}} h |
| **Ahorro** | **{{X}} %** |
| **Multiplicador de productividad** | **×{{X}}** |
| FTE equivalentes *(opcional)* | {{X}} |

> Horas mostradas **con el margen de contingencia (+20 %)** ya aplicado sobre las horas base (humanas e IA). Indica entre paréntesis las base si ayuda (p. ej. "26,4 h = 22 h base +20 %").

<!-- Fórmulas (calcula y sustituye):
  Horas totales     = Horas IA + Supervisión humana
  Horas ahorradas   = Horas humanas − Horas totales
  Ahorro %          = (Horas humanas − Horas totales) / Horas humanas × 100
  Multiplicador     = Horas humanas / Horas totales           (p. ej. ×12)
  FTE equivalentes  = Horas ahorradas / 160  (h por empleado-mes; útil sobre todo en agregados/mensuales)
  "Horas IA" es una estimación aproximada del tiempo de ejecución del/los agente(s); márcala como supuesto.
  "Supervisión humana" = tiempo realista de revisión/validación (default ≈ 20-30 % de las horas IA). -->

---

## Resumen ejecutivo

{{2-4 frases: qué se va a hacer, para quién y por qué. Sin jerga innecesaria.}}

### Objetivos

- {{Objetivo 1 — medible}}
- {{Objetivo 2}}
- {{Objetivo 3}}

---

## Datos necesarios para un informe completo

<!-- guía: checklist de insumos que el plan necesita para estar completo y ser ejecutable.
     Marca [x] lo que ya tienes; lo que quede en [ ] es un bloqueante a resolver. -->

- [ ] **Requisitos funcionales** confirmados por el solicitante
- [ ] **Alcance** cerrado (qué entra y qué NO entra en esta iteración)
- [ ] **Criterios de éxito / métricas** acordados
- [ ] **Accesos y credenciales** necesarios (entornos, APIs, repos)
- [ ] **Entornos** disponibles (local / staging / prod) y datos de prueba
- [ ] **Stakeholders** identificados y disponibilidad para validar
- [ ] **Dependencias externas** (equipos, proveedores, librerías) mapeadas
- [ ] **Restricciones** conocidas (deadline, presupuesto, compliance, técnicas)
- [ ] **Tarifa/hora y supuestos de coste** confirmados

---

## Análisis de impacto

<!-- guía: qué zonas del sistema toca. Rutas/módulos reales. -->

- **`{{ruta/módulo}}`** — {{qué cambia}}
- **`{{ruta/módulo}}`** — {{qué cambia}}

---

## Cambios arquitectónicos

- {{Decisión de diseño 1 y su porqué}}
- {{Decisión de diseño 2}}

---

## Archivos a crear/modificar

| Archivo | Acción | Propósito |
|---------|--------|-----------|
| `{{ruta}}` | Crear | {{para qué}} |
| `{{ruta}}` | Modificar | {{qué cambia}} |

---

## Dependencias y prerequisitos

- {{Depende de X / Requiere que Y esté hecho antes}}
- {{Bloqueado por Z (si aplica)}}

---

## Criterios de aceptación (global)

- [ ] {{Criterio verificable 1}}
- [ ] {{Criterio verificable 2}}
- [ ] {{Criterio verificable 3}}

---

## Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| {{Riesgo 1}} | {{Media}} | {{Alto}} | {{Cómo se reduce}} |
| {{Riesgo 2}} | {{Baja}} | {{Medio}} | {{Cómo se reduce}} |

---

## Métricas de éxito

- {{KPI 1 — cómo se medirá que el plan cumplió su objetivo}}
- {{KPI 2 — métrica observable tras la implementación}}

---

## Changelog del plan

<!-- Replanificación: una fila por cambio (insertar, dividir, reordenar, omitir, cancelar o
re-estimar) con el motivo y su efecto en dependencias: «Cancela T-04 (decisión del usuario,
<fecha>); T-06 deja de depender de T-04». -->

| Fecha | Cambio | Autor |
|-------|--------|-------|
| {{YYYY-MM-DD}} | Creación del plan | {{planner}} |

---

## Siguiente paso

Con el **OK del plan** del usuario (puerta de control), el agente **`implementer`** lo ejecuta fase a fase sobre una rama, con `tasks.md` como **ledger canónico** (checkbox + estado por tarea; con brief lo escribe el orquestador). Al terminar, handoff a `qa` y cierre con `documenter`; con `test-plan: n/a (sin UI)` en el frontmatter, `qa` corre sus puertas deterministas y sale limpio sin pedir test-plan (ADR-017).
