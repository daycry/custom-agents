/* Página Inicio: lo que necesita la atención de la persona (`cartera.atencion`, ya decidido y ordenado por
   `panel_attention.py`) y, solo en el panel servido, la actividad reciente. Aquí solo se pinta: ni se filtra ni se
   ordena. Todo el texto entra por textContent y los enlaces se forman con ids que valida `page-cartera.js`. */
(function (raiz) {
  'use strict';

  var C = function () { return raiz.PanelCartera; };
  var pintadas = [];   // [{ clave, firma, nodo, enlace }], en el orden de la lista

  function el(etiqueta, clase, texto) {
    var nodo = raiz.document.createElement(etiqueta);
    if (clase) { nodo.className = clase; }
    if (texto !== undefined) { nodo.textContent = texto; }
    return nodo;
  }
  function porId(id) { return raiz.document.getElementById(id); }
  function pongo(id, texto) {
    var nodo = porId(id);
    if (nodo && nodo.textContent !== texto) { nodo.textContent = texto; }   // sin cambio no se anuncia otra vez
  }

  function fecha(iso) { return iso.slice(0, 10) + ' a las ' + iso.slice(11, 16) + ' (UTC)'; }
  function estadoGeneral(d, motivo) {
    if (!d && motivo === 'calculando') { return 'Leyendo el proyecto… (reintento en ' + C().REINTENTO_S + ' s)'; }
    if (!d && motivo === 'sin_cartera') { return 'Esta copia estática no incluye las iniciativas (se genera con --project).'; }
    if (!d || d.status === 'unavailable') { return 'No se pudieron leer las iniciativas del proyecto.'; }
    if (d.status === 'not_found') { return 'No se encontró el roadmap del proyecto (docs/roadmap).'; }
    return 'Lectura obtenida: ' + fecha(d.observed_at) + '.';
  }

  function destino(d) {
    if (d.lugar === 'tarea') { return 'plan-' + d.plan + '.html#' + d.tarea; }
    if (d.lugar === 'plan') { return 'plan-' + d.plan + '.html'; }
    return 'iniciativas.html#ini-' + d.plan;
  }
  function fila(f) {
    var firma = JSON.stringify(f), clave = f.caso + ' ' + destino(f.destino);
    var previa = pintadas.filter(function (p) { return p.clave === clave; })[0];
    if (previa && previa.firma === firma) { return previa; }
    var nodo = el('li', 'atencion-fila'), titulo = el('h3');
    // Aquí no se puede leer la spec ni la evaluación: el enlace lleva a la ficha de su iniciativa, y lo dice.
    var accion = f.destino.lugar === 'documento' ? 'Ver la iniciativa' : f.accion;
    var enlace = el('a', 'atencion-enlace', accion);
    var que = (f.destino.tarea ? f.destino.tarea + ' · ' + f.tarea_titulo + ' · ' : '') + f.titulo;
    titulo.append(el('span', 'atencion-asunto', f.asunto), el('span', '', que));
    enlace.setAttribute('href', destino(f.destino));
    enlace.setAttribute('aria-label', accion + ': ' + que);
    nodo.append(titulo, el('p', '', f.motivo_atencion), enlace);
    return { clave: clave, firma: firma, nodo: nodo, enlace: enlace };
  }
  /* Repinta solo lo que cambia. Si la fila con el foco desaparece, el foco pasa a la que ocupa su sitio y, sin
     ninguna, al título. */
  function dibujarFilas(filas) {
    var lista = porId('atencion-lista');
    if (!lista) { return; }
    var nuevas = filas.map(fila), activo = raiz.document.activeElement, posicion = -1;
    if (nuevas.length === pintadas.length && nuevas.every(function (n, i) { return n === pintadas[i]; })) { return; }
    pintadas.forEach(function (p, i) { if (p.enlace === activo) { posicion = i; } });
    var clave = posicion < 0 ? null : pintadas[posicion].clave;
    pintadas = nuevas;
    lista.replaceChildren.apply(lista, nuevas.map(function (n) { return n.nodo; }));
    if (posicion < 0) { return; }
    var suya = nuevas.filter(function (n) { return n.clave === clave; })[0] || nuevas[Math.min(posicion, nuevas.length - 1)];
    (suya ? suya.enlace : porId('atencion-titulo')).focus();
  }

  function dibujar(d, motivo) {
    var a = d && d.atencion;
    pongo('cartera-estado', estadoGeneral(d, motivo));
    pongo('atencion-frase', a ? a.frase : 'No se puede decir si hay algo pendiente de ti: faltan las iniciativas por leer.');
    pongo('atencion-fuentes', a ? a.fuentes.map(function (f) { return f.detalle; }).join(' ') : '');
    dibujarFilas(a ? a.filas : []);
  }

  function iniciar() {
    if (C().leerDatos().modo === 'servido') { iniciarActividad(); }
    var previo = null;
    C().iniciar(function (cartera) { previo = cartera; dibujar(cartera); },
      function (hayPrevio, motivo) {
        if (!hayPrevio || !previo) { dibujar(null, motivo); return; }
        pongo('cartera-estado', 'No se pudo actualizar: la última lectura es de ' + fecha(previo.observed_at) + '.');
        pongo('atencion-frase', 'No se pudo actualizar: la lista puede haber cambiado desde la última lectura.');
      });
  }

  /* Actividad reciente (panel-redesign T-50, CA-04): los últimos eventos de `api/actividad-runs` (solo servido),
     con enlace a Agentes en vivo. Todo por textContent. */
  var ACTIVAR = 'Para activarla, define "sesion": {"actividad": true} en .claude/dev.json.';
  var RUNTIMES = { claude: 'Claude Code', codex: 'Codex', opencode: 'OpenCode' };
  var ROLES = ['analyst', 'evaluator', 'architect', 'planner', 'implementer', 'reviewer', 'qa', 'documenter',
    'knowledge-curator', 'nemesis', 'other'];
  var CLAVES_RECIENTE = ['key16', 'runtime', 'role', 'scope', 'tool', 'tarea', 'resultado', 'observed_at', 'edad_s'];

  function forma(v, claves) {
    return v !== null && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length === claves.length
      && claves.every(function (k) { return Object.prototype.hasOwnProperty.call(v, k); });
  }
  function cifra(v) { return typeof v === 'number' && isFinite(v) && v >= 0 && v <= Number.MAX_SAFE_INTEGER; }
  function recienteValido(e) {
    return forma(e, CLAVES_RECIENTE) && typeof e.key16 === 'string' && /^[a-f0-9]{16}$/.test(e.key16)
      && Object.prototype.hasOwnProperty.call(RUNTIMES, e.runtime) && (e.role === null || ROLES.indexOf(e.role) >= 0)
      && (e.scope === null || e.scope === 'subagent' || e.scope === 'session')
      && typeof e.tool === 'string' && e.tool.length <= 64 && (e.tarea === null || (typeof e.tarea === 'string' && e.tarea.length <= 200))
      && (e.resultado === null || e.resultado === 'ok' || e.resultado === 'error')
      && cifra(e.observed_at) && (e.edad_s === null || cifra(e.edad_s));
  }
  function actividadValida(d) {
    if (d === null || typeof d !== 'object' || d.schema_version !== 1 || d.collection_complete !== false) { return false; }
    if (d.status === 'unavailable') { return typeof d.reason === 'string' && /^[a-z_]{1,40}$/.test(d.reason); }
    return d.status === 'ok' && d.reason === null && Array.isArray(d.recientes) && d.recientes.length <= 10
      && d.recientes.every(recienteValido);
  }
  function haceCuanto(s) {
    if (s === null) { return 'hace: sin datos'; }
    if (s < 60) { return 'hace ' + Math.round(s) + ' s'; }
    if (s < 3600) { return 'hace ' + Math.floor(s / 60) + ' min'; }
    return 'hace ' + Math.floor(s / 3600) + ' h';
  }

  function seccionActividad() {
    var main = raiz.document.getElementById('main');
    if (!main) { return null; }
    var seccion = el('section'); seccion.id = 'inicio-actividad'; seccion.setAttribute('id', 'inicio-actividad');
    var estado = el('p', 'filter-note', 'Leyendo la actividad…');
    estado.setAttribute('role', 'status'); estado.setAttribute('aria-live', 'polite');
    var lista = el('ul');
    var enlace = el('a', '', 'Ver Agentes en vivo'); enlace.setAttribute('href', 'agentes.html');
    var nota = el('p', 'filter-note', 'Captura informativa: puede tener huecos.');
    seccion.append(el('h2', '', 'Actividad reciente'), estado, lista, nota, enlace);
    main.append(seccion);
    return { estado: estado, lista: lista };
  }

  function pintarActividad(partes, d) {
    if (d.status !== 'ok') {
      partes.lista.replaceChildren();
      partes.estado.textContent = d.reason === 'disabled' || d.reason === 'invalid_config'
        ? 'Actividad desactivada. ' + ACTIVAR
        : d.reason === 'state_missing' ? 'Aún no hay actividad registrada.' : 'Actividad no disponible (' + d.reason + ').';
      return;
    }
    partes.estado.textContent = d.recientes.length ? 'Últimos eventos de herramienta (orden de recepción).'
      : 'Aún sin eventos registrados en las últimas 24 h.';
    partes.lista.replaceChildren.apply(partes.lista, d.recientes.map(function (e) {
      var quien = e.scope === 'session' || e.role === null ? 'sesión' : e.role;
      return el('li', '', quien + ' · ' + RUNTIMES[e.runtime] + ' · ' + e.tool + ' · tarea: '
        + (e.tarea === null ? 'sin atribuir' : e.tarea) + ' · ' + haceCuanto(e.edad_s));
    }));
  }

  function iniciarActividad() {
    var partes = seccionActividad();
    if (!partes) { return; }
    var temporizador = null, ocupado = false;
    function leer() {
      if (ocupado || raiz.document.hidden) { return; }
      ocupado = true; clearTimeout(temporizador);
      var control = new AbortController();
      var plazo = setTimeout(function () { control.abort(); }, 4000);
      raiz.fetch('api/actividad-runs', { method: 'GET', credentials: 'omit', cache: 'no-store', signal: control.signal })
        .then(function (r) { if (!r.ok) { throw Error('unavailable'); } return r.json(); })
        .then(function (d) { if (!actividadValida(d)) { throw Error('invalid'); } pintarActividad(partes, d); })
        .catch(function () {
          partes.lista.replaceChildren();
          partes.estado.textContent = 'No se pudo leer la actividad; se reintenta en 5 s.';
        })
        .then(function () {
          clearTimeout(plazo); ocupado = false;
          if (!raiz.document.hidden) { temporizador = setTimeout(leer, 5000); }
        });
    }
    // T-50 fix1 (B1): hidden pauses the polling; visible again resumes it (as page-agentes.js does).
    raiz.document.addEventListener('visibilitychange', function () {
      clearTimeout(temporizador); temporizador = null;
      if (!raiz.document.hidden) { leer(); }
    });
    leer();
  }

  var Inicio = { iniciar: iniciar, dibujar: dibujar };
  raiz.PanelInicio = Inicio;
  if (raiz.document && raiz.document.getElementById && raiz.document.getElementById('cartera-estado')) { iniciar(); }
})(typeof window !== 'undefined' ? window : globalThis);
