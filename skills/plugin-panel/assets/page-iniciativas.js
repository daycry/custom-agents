/* Página Iniciativas, de SOLO LECTURA: las abiertas en un kanban por estado de spec, las cerradas y canceladas en un
   desplegable, búsqueda y filtro sobre las dos, y el gráfico de horas (con su tabla).
   Las cifras salen de la cartera (`api/cartera` o el JSON incrustado) y aquí no se recalculan. Una tarjeta enseña lo
   que hay; lo que falta se cuenta una vez, en el resumen, y nunca se pinta como 0. Sin arrastre y sin HTML insertado:
   todo el texto entra por textContent. La tarjeta con tareas o plan es un enlace nativo a `plan-<id16>.html`. */
(function (raiz) {
  'use strict';

  var C = function () { return raiz.PanelCartera; };
  /* Columnas que salen aunque estén vacías; las demás, solo si tienen alguna iniciativa abierta. */
  var ESTADOS_FIJOS = ['borrador', 'aprobada'];
  var vistaPintada = null;
  var fichas = {};            // id -> { nodo, enlace, clave }: una tarjeta que no cambia conserva su nodo
  var columnasVista = [];     // { nodo, titulo, nombre, filas }
  var desplegadaAMano = false;
  var buscando = false;
  var graficosPintados = {};
  var chartjsDisponible = true;
  /* Estado de revisión (solo servido con --review-panel): texto idéntico al de la cabecera del Plan (panel-review.js). */
  var TEXTOS_REVISION = { sin_revision: 'sin revisión', pendiente: 'pendiente', cambios_pedidos: 'cambios pedidos',
    obsoleta: 'obsoleta por cambio de versión', no_disponible: 'no disponible' };
  var resumenRevision = {};
  var lineasRevision = {};
  var pidiendoResumen = false;
  var avisoResumen = false;
  var resumenNoDisponible = false;
  function textoRevision(fila) {
    if (!fila && resumenNoDisponible) { return 'Revisión: no disponible'; }
    if (!fila || typeof fila.estado !== 'string') { return ''; }
    if (fila.estado === 'aprobada') {
      return 'Revisión: aprobada v' + (Number.isSafeInteger(fila.version_ordinal) && fila.version_ordinal > 0 ? fila.version_ordinal : 1);
    }
    return 'Revisión: ' + (Object.prototype.hasOwnProperty.call(TEXTOS_REVISION, fila.estado) ? TEXTOS_REVISION[fila.estado] : 'estado no reconocido');
  }
  function pintarRevisiones() {
    Object.keys(lineasRevision).forEach(function (id) {
      var texto = textoRevision(resumenRevision[id]);
      if (texto && avisoResumen) { texto += ' · no se pudo actualizar; se conserva el último estado'; }
      lineasRevision[id].textContent = texto;
      lineasRevision[id].hidden = !texto;
    });
  }
  function activaRevision() {
    var marca = raiz.document.getElementById('iniciativas-revision');
    return !!marca && marca.getAttribute('data-revision') === 'activa';
  }
  function pedirResumen() {
    if (pidiendoResumen || !activaRevision() || !raiz.PanelReview) { return; }
    pidiendoResumen = true;
    raiz.PanelReview.leerResumen(function (nuevo, motivo) {
      if (nuevo) { resumenRevision = nuevo; avisoResumen = false; resumenNoDisponible = false; }
      else if (Object.keys(resumenRevision).length) { avisoResumen = true; }
      else { resumenNoDisponible = motivo === 'no_disponible'; }
      pintarRevisiones(); pidiendoResumen = false;
    });
  }

  function el(etiqueta, clase, texto) {
    var nodo = raiz.document.createElement(etiqueta);
    if (clase) { nodo.className = clase; }
    if (texto !== undefined) { nodo.textContent = texto; }
    return nodo;
  }
  function pongo(id, texto) {
    var nodo = raiz.document.getElementById(id);
    if (nodo) { nodo.textContent = texto; }
    return nodo;
  }
  function hayDatos(d) { return d && (d.status === 'ok' || d.status === 'partial'); }

  function estadoGeneral(d, motivo) {
    if (!d && motivo === 'calculando') { return 'Calculando la cartera… (reintento en ' + C().REINTENTO_S + ' s)'; }
    if (!d && motivo === 'sin_cartera') {
      return 'Sin datos: esta copia estática no incluye la cartera (se genera con --project).';
    }
    if (!d) { return 'No se pudo leer la cartera. Sin datos de iniciativas; vuelve a intentarlo.'; }
    if (d.status === 'unavailable') { return 'Cartera no disponible: no se pudo leer el roadmap. Sin datos.'; }
    if (d.status === 'not_found') { return 'No se encontró el roadmap del proyecto (docs/roadmap). Sin datos.'; }
    var fecha = ' Lectura obtenida: ' + d.observed_at + '.';
    if (d.status === 'partial' || !d.complete) {
      var recorte = d.recorte && d.recorte.omitidas > 0
        ? ' Se muestran las ' + d.recorte.mostradas + ' más recientes; ' + d.recorte.omitidas
          + ' más antiguas quedan fuera del tope.'
        : '';
      return 'Lectura parcial: se muestran las iniciativas leídas; lo omitido no acredita ausencia.' + recorte + fecha;
    }
    if (!d.iniciativas.length) { return 'El roadmap no tiene iniciativas.' + fecha; }
    return 'Cartera derivada de docs/roadmap.' + fecha;
  }

  /* Cada línea devuelve '' cuando no hay dato: la tarjeta la omite y el resumen (`AUSENCIAS`) la cuenta. */
  function lineaTareas(f) {
    if (f.tareas && !f.tareas.total) { return 'Tareas: todas canceladas'; }
    if (f.tareas) { return 'Tareas: ' + f.tareas.completadas + '/' + f.tareas.total + ' tareas (' + f.tareas.pct + ' %)'; }
    return f.ledger === 'ilegible' || f.ledger === 'sin_lectura' ? 'Tareas: el ledger no se pudo leer' : '';
  }
  function lineaHoras(f) {
    var partes = [];
    if (f.horas.real !== null) { partes.push('real ' + C().horas(f.horas.real)); }
    if (f.horas.est !== null) { partes.push('estimado ' + C().horas(f.horas.est)); }
    return partes.length ? 'Horas (IA + supervisión): ' + partes.join(' · ') : '';
  }
  /* Dos costes de naturaleza distinta, cada uno con su nombre y en su línea: el humano estimado del trabajo y los
     tokens de generar spec, evaluación, plan y ledger. No se comparan ni se restan. */
  function costeEstimado(f) {
    if (f.coste.est_eur !== null) { return C().eur(f.coste.est_eur); }
    return /\d/.test(f.coste.est_texto || '') ? f.coste.est_texto : '';
  }
  function lineaCoste(f) {
    var coste = costeEstimado(f);
    return coste && 'Coste estimado del trabajo: ' + coste;
  }
  function lineaDocumentos(f) {
    var p = f.procedencia, partes = [];
    if (f.coste.real_eur !== null) { partes.push(C().eur(f.coste.real_eur) + (f.coste.real_parcial ? ' (parcial)' : '')); }
    if (p.medidos || p.estimados) {
      partes.push('procedencia: ' + [[p.medidos, 'medidos'], [p.estimados, 'estimados'], [p.desconocidos, 'sin procedencia']]
        .filter(function (o) { return o[0] > 0; }).map(function (o) { return o[0] + ' ' + o[1]; }).join(', '));
    }
    return partes.length ? 'Generar los documentos: ' + partes.join(' · ') : '';
  }
  function cerrada(f) { return f.situacion === 'cerrada' || f.situacion === 'cancelada'; }

  var AUSENCIAS = [
    ['tareas', function (f) { return f.tareas === null; }],
    ['plan', function (f) { return !f.tiene_plan; }],
    ['fecha', function (f) { return !f.fecha; }],
    ['horas reales', function (f) { return f.horas.real === null; }],
    ['horas estimadas', function (f) { return f.horas.est === null; }],
    ['coste estimado del trabajo', function (f) { return !costeEstimado(f); }],
    ['coste de los documentos', function (f) { return f.coste.real_eur === null; }]
  ];
  function resumenAusentes(filas) {
    var faltan = AUSENCIAS.map(function (a) { return [a[0], filas.filter(a[1]).length]; })
      .filter(function (a) { return a[1] > 0; })
      .map(function (a) { return a[0] + ' (' + a[1] + ')'; });
    return faltan.length ? 'Lo que falta, de ' + filas.length + ' iniciativas: ' + faltan.join(', ')
      + '. Un dato que falta no es un cero: la tarjeta lo omite.' : '';
  }

  function ficha(f) {
    var clave = JSON.stringify(f);
    var previa = fichas[f.id];
    if (previa && previa.clave === clave) { return previa; }
    var art = el('article', 'card');
    art.dataset.id = f.id;
    art.setAttribute('id', 'ini-' + f.id);
    art.setAttribute('tabindex', '-1');   // destino de los enlaces de Inicio
    var titulo = el('h3'), enlace = null;
    if (f.tiene_pagina) {
      enlace = el('a', 'enlace-tarjeta', f.slug);
      enlace.setAttribute('href', 'plan-' + f.id + '.html');
      titulo.appendChild(enlace);
    } else {
      titulo.textContent = f.slug;
    }
    art.appendChild(titulo);
    art.appendChild(el('p', 'tarjeta-titulo', f.titulo));
    art.appendChild(el('p', '', 'Spec: ' + C().categoriaTexto(f) + (f.fecha ? ' · ' + f.fecha : '')));
    if (activaRevision()) {
      var texto = textoRevision(resumenRevision[f.id]);
      var rev = el('p', 'revision-estado', texto);
      rev.hidden = !texto;
      lineasRevision[f.id] = rev; art.appendChild(rev);
    }
    art.appendChild(el('p', '', 'Situación: ' + C().SITUACIONES[f.situacion]));
    [lineaTareas(f), lineaHoras(f), lineaCoste(f), lineaDocumentos(f)].forEach(function (linea) {
      if (linea) { art.appendChild(el('p', '', linea)); }
    });
    if (f.alertas.length) {
      var lista = el('ul', 'alertas');
      f.alertas.forEach(function (a) { lista.appendChild(el('li', '', C().alertaTexto(a))); });
      art.appendChild(lista);
    }
    return { nodo: art, enlace: enlace, clave: clave };
  }

  function porId(id) { return raiz.document.getElementById(id); }

  function dibujarKanban(d) {
    var tablero = porId('kanban-iniciativas');
    if (!tablero) { return; }
    var clave = hayDatos(d) ? JSON.stringify(d.iniciativas) : 'sin-datos';
    if (clave === vistaPintada) { return; }
    vistaPintada = clave;
    columnasVista = [];
    var filas = hayDatos(d) ? d.iniciativas : [];
    var enfocada = Object.keys(fichas).filter(function (id) {
      return fichas[id].enlace && fichas[id].enlace === raiz.document.activeElement;
    })[0];
    var nuevas = {};
    filas.forEach(function (f) { nuevas[f.id] = ficha(f); });
    Object.keys(lineasRevision).forEach(function (id) { if (!nuevas[id]) { delete lineasRevision[id]; } });
    fichas = nuevas;
    if (hayDatos(d)) {
      C().CATEGORIAS.forEach(function (c) {
        var suyas = filas.filter(function (f) { return f.categoria === c[0] && !cerrada(f); });
        if (!suyas.length && ESTADOS_FIJOS.indexOf(c[0]) === -1) { return; }
        var seccion = el('section', 'columna'), titulo = el('h2');
        seccion.appendChild(titulo);
        if (!suyas.length) { seccion.appendChild(el('p', 'columna-vacia', 'Ninguna iniciativa abierta.')); }
        suyas.forEach(function (f) { seccion.appendChild(fichas[f.id].nodo); });
        columnasVista.push({ nodo: seccion, titulo: titulo, nombre: c[1], filas: suyas });
      });
    }
    tablero.replaceChildren.apply(tablero, hayDatos(d) ? columnasVista.map(function (c) { return c.nodo; })
      : [el('p', 'ausencia', 'Sin datos: no hay lectura de la cartera.')]);
    pintarCerradas(filas.filter(cerrada));
    var falta = resumenAusentes(filas), resumen = pongo('iniciativas-ausentes', falta);
    if (resumen) { resumen.hidden = !falta; }
    filtrar(false);
    if (enfocada && fichas[enfocada] && fichas[enfocada].enlace) { fichas[enfocada].enlace.focus(); }
  }

  /* El desplegable es un <details> nativo (se abre con teclado); su lista se crea una vez y se rellena aquí. */
  var listaCerradas = null, filasCerradas = [];
  function pintarCerradas(filas) {
    var pliegue = porId('iniciativas-cerradas');
    filasCerradas = filas;
    if (!pliegue) { filasCerradas = []; return; }
    if (!listaCerradas) { listaCerradas = el('div', 'kanban'); pliegue.appendChild(listaCerradas); }
    listaCerradas.replaceChildren.apply(listaCerradas, filas.map(function (f) { return fichas[f.id].nodo; }));
  }

  function llano(texto) { return texto.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }

  /* Oculta lo que no coincide. `consulta` = la persona acaba de cambiar la búsqueda o el filtro: solo entonces se
     despliegan las cerradas (si alguna coincide) o vuelven a como la persona las dejó. */
  function filtrar(consulta) {
    var buscador = porId('iniciativas-buscar'), filtro = porId('iniciativas-filtro'), pliegue = porId('iniciativas-cerradas');
    var palabras = llano(buscador && buscador.value || '').split(/\s+/).filter(Boolean);
    var situacion = filtro && filtro.value || 'todas';
    buscando = palabras.length > 0 || situacion !== 'todas';
    function visibles(filas) {
      return filas.filter(function (f) {
        var texto = llano(f.slug + ' ' + f.titulo);
        var si = (situacion === 'todas' || f.situacion === situacion)
          && palabras.every(function (p) { return texto.indexOf(p) !== -1; });
        fichas[f.id].nodo.hidden = !si;
        return si;
      }).length;
    }
    var total = filasCerradas.length, vistas = visibles(filasCerradas), encontradas = vistas;
    columnasVista.forEach(function (c) {
      var n = visibles(c.filas);
      encontradas += n; total += c.filas.length;
      c.nodo.hidden = buscando && !n;
      c.titulo.textContent = c.nombre + ' (' + n + ')';
    });
    if (pliegue) {
      pliegue.hidden = !vistas;
      pongo('iniciativas-cerradas-titulo', 'Cerradas y canceladas (' + vistas + ')');
      if (consulta) { pliegue.open = buscando ? vistas > 0 : desplegadaAMano; }
    }
    var controles = porId('iniciativas-controles');
    if (controles) { controles.hidden = !total; }
    var texto = !buscando || !total ? '' : (encontradas || 'Ninguna') + ' de ' + total + ' iniciativas.';
    var resultado = porId('iniciativas-resultado');
    if (resultado && resultado.textContent !== texto) { resultado.textContent = texto; }
  }

  function prepararControles() {
    var pliegue = porId('iniciativas-cerradas');
    [['iniciativas-buscar', 'input'], ['iniciativas-filtro', 'change']].forEach(function (c) {
      var control = porId(c[0]);
      if (control) { control.addEventListener(c[1], function () { filtrar(true); }); }
    });
    if (pliegue) { pliegue.addEventListener('toggle', function () { if (!buscando) { desplegadaAMano = pliegue.open; } }); }
  }

  /* Un gráfico real frente a estimado por iniciativa. `leer(fila)` devuelve [real, est] (null si falta). Las
     iniciativas sin ningún valor no entran: las cuenta el resumen. Un valor ausente nunca se pinta como 0. */
  function dibujarPareja(id, d, def) {
    var contenedor = raiz.document.getElementById(id);
    if (!contenedor || !raiz.PanelCharts) { return; }
    var etiquetas = [], reales = [], estimados = [];
    if (hayDatos(d)) {
      d.iniciativas.forEach(function (f) {
        var par = def.leer(f);
        if (par[0] === null && par[1] === null) { return; }
        etiquetas.push(f.slug); reales.push(par[0]); estimados.push(par[1]);
      });
    }
    var clave = hayDatos(d) ? JSON.stringify([etiquetas, reales, estimados]) : 'sin-datos';
    if (graficosPintados[id] === clave) { return; }
    graficosPintados[id] = clave;
    var pliegue = contenedor.querySelector && contenedor.querySelector('details');
    var desplegada = !!pliegue && pliegue.open;
    contenedor.replaceChildren();
    raiz.PanelCharts.dibujar(contenedor, {
      id: def.id, titulo: def.titulo, descripcion: def.descripcion, tipo: 'bar', categoria: 'Iniciativa',
      unidad: def.unidad, origen: 'api/cartera (build_dashboard.py --json y progress-report.py)',
      etiquetas: etiquetas, tablaPlegada: true,
      series: [{ nombre: def.real, valores: reales }, { nombre: def.est, valores: estimados }]
    }, { chartDisponible: chartjsDisponible });
    if (desplegada && contenedor.querySelector('details')) { contenedor.querySelector('details').open = true; }
  }

  function dibujarGraficos(d) {
    dibujarPareja('grafico-horas', d, {
      id: 'grafico-horas-iniciativa', titulo: 'Horas por iniciativa: real frente a estimado',
      descripcion: 'Horas de IA más supervisión, reales y estimadas, de cada iniciativa que declara alguna.',
      unidad: 'h', real: 'Real (h)', est: 'Estimado (h)',
      leer: function (f) { return [f.horas.real, f.horas.est]; } });
  }

  /* `iniciativas.html#ini-<id>`: las tarjetas se pintan después de cargar, así que el salto se hace aquí, una vez. */
  var anclaPendiente = true;
  function irAlAncla() {
    var m = /^#ini-([a-f0-9]{16})$/.exec((raiz.location && raiz.location.hash) || '');
    var f = m && fichas[m[1]];
    anclaPendiente = false;
    if (!f) { return; }
    var plegadas = raiz.document.getElementById('iniciativas-cerradas');
    if (plegadas && plegadas.contains && plegadas.contains(f.nodo)) { plegadas.open = true; }
    f.nodo.focus();
    if (f.nodo.scrollIntoView) { f.nodo.scrollIntoView(); }
  }
  function dibujar(d, motivo) {
    pongo('cartera-estado', estadoGeneral(d, motivo));
    dibujarKanban(d);
    if (anclaPendiente && hayDatos(d)) { irAlAncla(); }
    dibujarGraficos(d);
    pedirResumen();
  }

  function iniciar() {
    var nodo = raiz.document.getElementById('panel-data');
    try { chartjsDisponible = JSON.parse(nodo.textContent).chartjs_disponible !== false; } catch (e) { chartjsDisponible = false; }
    var previo = null;
    prepararControles();
    C().iniciar(function (cartera) { previo = cartera; dibujar(cartera); },
      function (hayPrevio, motivo) {
        if (hayPrevio && previo) {
          pongo('cartera-estado', 'No se pudo actualizar. Se conserva la última vista y su fecha ('
            + previo.observed_at + '); no se acredita su vigencia.');
        } else { dibujar(null, motivo); }
      });
  }

  raiz.PanelIniciativas = { iniciar: iniciar, dibujar: dibujar, el: el, hayDatos: hayDatos };
  if (raiz.document && raiz.document.getElementById && raiz.document.getElementById('kanban-iniciativas')) { iniciar(); }
})(typeof window !== 'undefined' ? window : globalThis);
