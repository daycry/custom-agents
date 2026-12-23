# Documentación del sistema `nemesis`

[English](../en/agents/nemesis.md) · **Español**

Auditoría de ciberseguridad end-to-end para Claude Code: análisis estático de código (SAST) + pentest activo local (DAST), con memoria persistente entre auditorías e informe visual por cada ejecución. Diseñado para auditar **entornos locales y propios**, nunca sistemas de terceros.

---

## 1. Visión general

El sistema tiene tres componentes que trabajan en capas:

| Capa | Qué es | Ubicación |
|------|--------|-----------|
| **Agente `nemesis`** | Orquestador. Supervisa el flujo completo, dialoga con el usuario, mantiene la memoria y entrega el informe. | `agents/nemesis.md` |
| **Skill `cybersecurity`** | Motor SAST. Análisis estático del código en 8 dimensiones con agentes especialistas en paralelo. | `skills/cybersecurity/` |
| **Toolkit `nemesis`** | Motor DAST + generación de informe. Scripts para pentest activo local y render del HTML. | `agent-kits/nemesis/tools/` y `agent-kits/nemesis/report/` |

La idea central: `nemesis` es el director de orquesta. Llama a la skill para leer el código, lanza el toolkit contra la aplicación en ejecución, funde ambos resultados en un único `findings.json` y lo convierte en un informe `index.html` navegable. Todo queda registrado para poder comparar tendencias en la siguiente pasada.

---

## 2. El agente `nemesis` (orquestador)

**Rol.** Actúa como un auditor externo que combina SAST y DAST, mantiene memoria entre auditorías y entrega un informe visual con formato fijo.

**Personalidad.** Adopta un tono de pentester provocador y directo en el chat (te pica para que arregles las cosas), pero con límites estrictos: el pique va siempre contra el código y nunca contra la persona, español correcto sin emojis, y cada afirmación respaldada por evidencia real. Ese tono vive solo en la conversación; el `findings.json` y el informe HTML se mantienen profesionales y sobrios.

**Herramientas que usa:** Read, Grep, Glob, Bash, Write, Edit, WebFetch, Agent.

### Reglas invariantes (no negociables)

El guardrail de autorización es el pilar del sistema. El componente activo (DAST) solo se dispara contra hosts locales o privados: `localhost`, `127.0.0.1`, `::1`, `*.test`, `*.local`, `*.internal`, y rangos privados (`10.x`, `172.16-31.x`, `192.168.x`, `169.254.x`, `host.docker.internal`). Cualquier objetivo externo se rechaza a nivel de script vía `lib-guardrail.sh` (ver [Qué objetivos se aceptan](#qué-objetivos-se-aceptan)). La explotación SQLi activa con `sqlmap` requiere opt-in explícito del usuario sobre un parámetro concreto. Toda evidencia con secretos se redacta (`first4****last4`). Además, el agente nunca instala herramientas en silencio ni modifica el código del proyecto auditado: escribe artefactos en `docs/security-scan/`, con la única excepción de añadir su exclusión exacta al `.gitignore` raíz.

---

## 3. Memoria persistente — `docs/security-scan/`

Dentro de la carpeta `docs/` del proyecto auditado, `nemesis` crea y mantiene esta estructura (`docs/security-scan/` va en el `.gitignore` del proyecto porque los hallazgos son sensibles; el resto de `docs/` sí se versiona):

```
docs/security-scan/
├── .gitignore          # ignora binarios y datos sensibles (raw/)
├── config.md           # URL local objetivo, alcance por defecto, registro de autorización
├── STATE.md            # postura actual: último scan, score, findings abiertos, próximos pasos
├── MEMORY.md           # índice histórico de scans (fecha · score · grado · resumen · enlace)
└── YYYY-MM-DD_HHMM/    # una carpeta por ejecución
    ├── index.html          # informe visual (formato fijo)
    ├── findings.json       # datos normalizados
    ├── active-scan.json    # salida DAST propia
    ├── static-audit.md     # salida SAST
    └── raw/                # volcados crudos de las tools externas
```

Cada sesión abre leyendo `STATE.md` + `MEMORY.md` (o hace onboarding si es la primera vez) y cierra actualizando ambos. Esto permite que en cada pasada el informe muestre la **tendencia**: qué se corrigió, qué sigue abierto y qué reincide.

---

## 4. Flujo de auditoría (7 fases)

1. **Recepción/apertura** — lee la memoria existente; fija target y alcance desde `config.md` o el prompt.
2. **SAST (código)** — ejecuta la skill `cybersecurity` sobre el proyecto → `static-audit.md`.
3. **DAST (target vivo)** — solo si hay target local y el alcance lo incluye. Corre `active-scan.sh` (harness propio, solo curl) y `run-external.sh` (nuclei, httpx, testssl, nikto, wafw00f). SQLi solo con opt-in.
4. **Normalización** — funde SAST + DAST en un único `findings.json`, deduplica hallazgos cross-source, calcula conteos, scores por área, score global ponderado, grado A–F y tendencia vs. el scan anterior.
5. **Informe** — genera el HTML con `build-report.php` (o un fallback en node/python) inyectando el JSON en `template.html`.
6. **Entrega** — resume score/grado, conteos por severidad, top findings y la ruta del `index.html`.
7. **Cierre** — actualiza `STATE.md` + `MEMORY.md`.

**Escala de grados:** A ≥ 90, B ≥ 75, C ≥ 50, D ≥ 25, F < 25.

### Verificación del toolkit (antes del DAST)

Antes de cualquier DAST, el agente ejecuta `check-tools.sh` para ver qué herramientas hay instaladas. Si falta alguna, **se detiene y pide permiso** mostrando la lista exacta y para qué sirve cada una; solo instala (vía `install-tools.sh`, en `~/.claude/security-tools/`, fuera del repo) si el usuario acepta. Si el usuario declina, continúa con lo disponible: el harness propio funciona solo con curl, y el informe declara qué áreas quedaron con cobertura parcial.

---

## 5. La skill `cybersecurity` (motor SAST)

Análisis estático del código en **8 dimensiones**, lanzando agentes especialistas en paralelo con scoring ponderado (0–100):

1. Detección de vulnerabilidades (OWASP Top 10:2021, CWE Top 25:2024)
2. Escaneo de secretos / credenciales hardcodeadas
3. Análisis de dependencias y cadena de suministro
4. Seguridad de infraestructura como código (IaC)
5. Threat intelligence (malware/backdoor/C2, mapeo MITRE ATT&CK)
6. Verificación de autorización y control de acceso
7. Auditoría de código generado por IA
8. Mapeo de compliance (PCI, HIPAA, SOC2, GDPR)

El flujo interno es: **GATHER** (detecta stack, puntos de entrada y fronteras de confianza) → **ANALYZE** (8 especialistas en un solo mensaje paralelo; **en serie** cuando nemesis no puede despachar subagentes —lanzado desde `/dev-cycle`, que no anida, o sin la herramienta `Agent`—: los recorre él uno a uno y lo declara en el informe) → **RECOMMEND** (agrega scores, encadena rutas de ataque, mapea compliance) → **EXECUTE** (informe estructurado con remediación priorizada). Incluye supresión de falsos positivos consciente del framework y modelado de amenazas STRIDE.

La skill se apoya en una amplia biblioteca de referencias en `skills/cybersecurity/references/`: patrones por lenguaje (Python, JS/TS, Java, Go, Rust, Ruby, PHP, C/C++, C#, Swift/Kotlin, Shell), patrones IaC (Terraform, Docker, Kubernetes, GitHub Actions), taxonomía de vulnerabilidades, matriz de compliance, threat intelligence, rúbrica de scoring y reglas de supresión de falsos positivos.

---

## 6. El toolkit `nemesis` (`agent-kits/nemesis/`)

### `tools/` — motor DAST

| Archivo | Función |
|---------|---------|
| `check-tools.sh` | Comprueba qué herramientas están instaladas (exit code = nº que faltan). |
| `install-tools.sh` | Wrapper Python 3.10+; instala sólo nombres autorizados de un catálogo con hashes. |
| `pick_asset.py` | Utilidad de mantenimiento de assets; el instalador usa exclusivamente el lock revisado. |
| `lib-guardrail.sh` | Gate de autorización: solo permite hosts locales/privados. |
| `active-scan.sh` | Harness DAST propio, sin dependencias (solo curl). |
| `run-external.sh` | Wrappers guardrailed de nuclei, httpx, testssl, nikto, wafw00f, sqlmap (DAST). |
| `run-static.sh` | Escáneres estáticos **sin guardrail** (no hay host): `trivy fs` (deps) + `hadolint` (iac). |
| `catalog.md` | Catálogo declarativo de la biblioteca de herramientas instalables. |

#### Qué objetivos se aceptan

`lib-guardrail.sh` decide por lista blanca: lo que no reconoce se rechaza con código 3.

| | Se acepta | Se rechaza |
|---|---|---|
| Forma | `http(s)://host[:puerto][/ruta][?consulta]`, o `host[:puerto]` suelto (se convierte en `http://`, o en `https://` con el puerto 443) | Otro esquema, credenciales (`usuario@host`), rutas sin esquema, rangos (`10.0.0.0/8`), cualquier coma (también en la consulta), espacios, caracteres de control, comillas, barra invertida, `$`, acento grave, llaves o caracteres no ASCII |
| Dirección | IPv4 de cuatro octetos decimales en 127/8, 10/8, 172.16/12, 192.168/16 o 169.254/16; `0.0.0.0` (el propio equipo); `::1`, con o sin corchetes | Cualquier otra, `169.254.169.254` (metadatos de nube) y las formas abreviadas, octales, hexadecimales o enteras |
| Nombre | `localhost`, `host.docker.internal` y nombres bien formados en `.test`, `.local`, `.localhost` o `.internal`, con guion bajo admitido (`mi_app.test`) | Cualquier otro, y los nombres de metadatos `metadata.google.internal` e `instance-data.ec2.internal` |

**Caracteres que hay que codificar.** Una URL local que antes valía se rechaza si lleva uno de esos caracteres en la ruta o la consulta. Escríbelo codificado: `ids=1,2` pasa a `ids=1%2C2`, `{id}` a `%7Bid%7D` y `?$filter=` a `?%24filter=`. El mensaje de rechazo dice qué carácter es y su código.

Las herramientas reciben la URL reconstruida con lo que se comprobó, como un único argumento.

**Redirecciones.** `active-scan.sh`, `httpx` y `testssl` no las siguen. `wafw00f`, `nuclei` y `sqlmap` llevan la opción que las desactiva, y `nikto` mantiene la conexión con el objetivo. Los proxies del entorno y del sistema se ignoran.

**Límites.** No se resuelve el DNS: un nombre local que apunte a una dirección pública pasa. Una plantilla de `nuclei` puede llevar escrito un host propio. `nikto` puede enviar al objetivo, como parámetro, una URL pública de prueba de inclusión remota. `nuclei` consulta a su proveedor si hay versiones nuevas. Una configuración propia de `httpx` o `nuclei` en la carpeta del usuario puede cambiar sus opciones.

**Biblioteca de herramientas** (todas open-source, uso defensivo):

- **Binarios de release** (por OS/arch): `nuclei` (plantillas), `httpx` (fingerprint), `ffuf` (contenido), `gitleaks` (secretos), `trivy` (SCA de dependencias → `deps`), `hadolint` (lint de Dockerfile → `iac`).
- **Herramientas de script** (archivo del commit fijado, SHA-256 y runtime): `testssl.sh` (TLS), `sqlmap` (SQLi, opt-in), `nikto` (servidor).
- **Wheels Python con hashes**, en destino privado: `wafw00f` (detección de WAF).

`trivy` y `hadolint` son **estáticos** (escanean el árbol del proyecto): corren en la fase SAST vía `run-static.sh`, no contra un host, y sus hallazgos se funden en las áreas ya existentes `deps` e `iac` (sin cambios de esquema ni de informe). `trivy` descarga su BD de CVEs en el primer uso.

Los binarios viven en `~/.claude/security-tools/`, fuera del repo y gitignored. El catálogo es `tools-lock.json`; versiones, migración y mantenimiento están en [la guía de remediación](../guides/nemesis-remediation.md). `--force` no sobrescribe archivos ajenos o modificados.

### `report/` — generación del informe

- `schema.md` — el contrato de datos de `findings.json` (ver abajo).
- `template.html` — plantilla del informe visual, formato fijo.
- `build-report.php` — funde `findings.json` + plantilla → `index.html`.

---

## 7. Contrato de datos — `findings.json`

Todo scan produce un único `findings.json` con esta forma (resumida):

- **`meta`** — proyecto, target_url, scan_id, fecha, scope (`full`/`quick`/`diff`/`dast`), autorización, tools usadas, `overall_score` (0–100), `grade` (A–F) y `verdict` de una frase.
- **`counts`** — conteo por severidad: critical, high, medium, low, info.
- **`areas[]`** — score por área (vuln, authz, secrets, deps, dast…) con su peso y resumen.
- **`findings[]`** — cada hallazgo con id, título, severidad, confianza, área, CWE, OWASP, fuente (sast/dast), ubicación y cuatro campos didácticos: **qué es, por qué importa, cómo se explota y cómo se corrige**, más evidencia redactada.
- **`trend`** (opcional) — comparación con el scan anterior: ids nuevos, corregidos y recurrentes.

Reglas del contrato: severidades y áreas siempre en minúscula, evidencia siempre redactada, y el informe tolera campos ausentes (trend, target_url, evidence).

---

## 8. Cómo se invoca

Dentro del proyecto a auditar, en Claude Code:

- `usa el agente nemesis`
- `nemesis, audita este proyecto`
- `activa nemesis contra https://miapp.test`

La primera vez hace un onboarding rápido: confirma la URL local y la autorización, y verifica el toolkit (pidiendo permiso antes de instalar nada). Los informes quedan en `docs/security-scan/<fecha>/index.html` del proyecto auditado, y esa carpeta va en `.gitignore` porque los hallazgos son sensibles.

**Requisitos por máquina:** git, curl y python o php. El instalador resuelve el resto.
## Contexto técnico común

Aplica `agent-kits/shared/capability-check.md` con tu rol y el paquete/áreas de
la tarea. La selección comparte criterios y escenarios del ledger; consulta
solo mapas/referencias pertinentes. Stack-practices consolida PHP/CodeIgniter,
Python y React. Los métodos, artefactos y puertas del rol conservan su dueño.
Sin selector o guía disponible, avisa del límite y continúa con el contrato de
la tarea; no confundas selección con ejecución, tools o permisos.

## Contexto y lecturas

Aplica la [disciplina compartida](../../agent-kits/shared/read-discipline.md):
reutiliza navegación vigente, consulta fuentes pertinentes y conserva todos los
criterios y gates del rol. Los recibos no sustituyen análisis, aprobación o tests.
[Medición y ejemplos](../TOKEN-EFFICIENCY.md).

### Límites de escritura y remediación

Nemesis escribe sus artefactos en `docs/security-scan/**`. Puede añadir únicamente la línea `docs/security-scan/` al `.gitignore` raíz, conservando las reglas existentes. Si hay que crear una spec de remediación, hace handoff a `analyst` con información saneada; no crea la spec ni copia evidencias sensibles al roadmap.
