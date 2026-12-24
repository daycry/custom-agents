# Bucle de corrección: arreglos que rompen, hallazgos menores y revisión incremental

Fuente única de estas reglas. Quien orquesta lo lee al fusionar una ronda con algún hallazgo (§5 de
`SKILL.md`) y antes de despachar qa (sección 3). El `implementer` lee solo la sección 1, y solo
si un gap trae una de sus dos marcas. El `reviewer` no lo abre: su parte le llega en el prompt.

El motivo es una medida de este repositorio, clasificada a mano: del segundo intento en adelante, 29 de
48 hallazgos Critical o Important los introdujo un arreglo, y otros 9 eran el mismo defecto a medio cerrar.

No cambia nada de esto: un Critical o Important solo se da por corregido en una revisión posterior, el
tope de rondas es el de §5 y rebatir con evidencia no consume intento.

## 1. Si el arreglo rompió algo, el siguiente declara antes una garantía

Desde el intento 2, el texto (`gap`) de cada Critical o Important empieza por una marca. La propone el
revisor, y quien fusiona la comprueba con `git log -L` o `git blame` y la conserva en `record`:

| Marca | Cuándo |
|---|---|
| `[introducido por el arreglo]` | El comportamiento erróneo no existía antes de una corrección de esta iniciativa |
| `[misma clase]` | Es otra forma de un defecto ya señalado en esa tarea, o su arreglo se quedó corto |
| `[ya estaba]` | Ninguna de las dos: el defecto es anterior o viene de trabajo nuevo |

Con una de las dos primeras no vale otro parche del caso citado. Antes de editar, el `implementer`
declara una línea `**Garantía (fixN)**: <tipo> — <qué cubre y qué queda fuera>`: en las notas de la
tarea o, con brief, como primera línea de su informe (la registra el orquestador). Tipos admitidos:

- **Lista blanca.** Se enumera lo que se acepta y todo lo demás se rechaza u omite con aviso. Añadir un
  caso a una lista de prohibidos no es una garantía.
- **Propiedad contra la versión anterior.** Una prueba compara el código nuevo con el anterior sobre
  entradas generadas o un corpus: nada que funcionaba cambia, salvo lo que el gap pide.
- **Retirar la función.** Se quita lo que no se puede asegurar. Si un criterio de aceptación o la spec lo
  pide, decide antes el usuario.

La garantía cubre la clase entera, y su prueba va en la `Verificación` o en la suite de la tarea. Si no
encaja ninguna, no hay arreglo que intentar: `BLOCKED` o parada, y el orquestador propone re-planificar.
En la ronda siguiente las lentes reciben la garantía declarada e intentan romperla.

## 2. Una tarea limpia no se reabre por hallazgos menores

- Un Minor no devuelve la tarea a implementación ni abre otra ronda. Se registra con `estado: "deuda"` y
  su destino al inicio de `correccion`: `T-YY` (la tarea de deuda) o `aceptada: <motivo>`. No se deja
  `pendiente`: así nadie lo recoge y su fase no se puede archivar.
- La deuda va **agrupada**: una sola tarea por iniciativa, creada con el primer Minor que lo merezca, y no
  una por hallazgo. Se hace antes de qa o se pasa a otra iniciativa que se nombra.
- Si la tarea ya vuelve por un Critical o Important, un Minor viaja en ese arreglo solo si toca las mismas
  líneas. Se registra `corregido` cuando la revisión siguiente lo comprueba.
- Un Critical o Important nunca entra por aquí: aceptarlo como deuda es la decisión del usuario al
  llegar al tope (§5).

## 3. Pasada de menores de seguridad, antes de qa

Con la revisión limpia y antes de despachar qa (o del cierre, si el usuario la omitió), reúne todos los Minor
de seguridad de la iniciativa: los de la Lente C, los que citan un CWE y los que afectan a secretos, permisos,
entrada no confiable o rutas. Cuentan también los ya archivados y los que se quedaron `pendiente`:

```bash
grep -nE '^\| *[0-9]+ *\| *Minor\b' docs/roadmap/<fecha>-<slug>/{tasks,execution-history}.md
```

Es una sola pasada y ninguno sale sin destino:

- se corrige en la tarea de deuda agrupada, que se revisa con A + B + C; o
- se pasa a otra iniciativa que se nombra; o
- se acepta con el OK del usuario citado. Quien orquesta no lo acepta por su cuenta.

Un Critical o Important que salga de esa revisión sigue el bucle normal. Si una revisión posterior deja otro
Minor de seguridad, dale destino antes de repetir qa.

Deja una línea en las notas del ledger con el recuento y los destinos, también si no había ninguno.

### Del código que prueba qa al cierre

Ningún código llega al cierre sin una revisión posterior a su último cambio, y con qa tampoco sin probar.
Vale también para el arreglo de un rojo de qa. Lo comprueba un script, con el código ya comiteado:

```bash
python3 "$SHAREDKIT/scope-check.py" docs/roadmap/<fecha>-<slug> --marca-qa   # justo antes de cada despacho de qa
python3 "$SHAREDKIT/scope-check.py" docs/roadmap/<fecha>-<slug> --marca-qa --sin-qa   # si el usuario omitió qa: tras la revisión limpia
python3 "$SHAREDKIT/scope-check.py" docs/roadmap/<fecha>-<slug> --desde-qa   # al cerrar, con los commits hechos
```

La marca queda en la cabecera del ledger: el commit y, si había algo sin comitear, su huella sin rutas.
`--desde-qa` compara contenidos con las mismas exclusiones que la puerta de alcance. La documentación, los
artefactos de la iniciativa y lo ajeno que no entra en la rama no bloquean. Su exit code decide:

| Exit | Qué haces |
|---|---|
| 0 | Sigue. Si nombra ficheros sin comitear, comitéalos antes de cerrar |
| 1 | Cambió el código que nombra: reabre su tarea y repite revisión, esta pasada, la marca y qa |
| 2 | Corrige lo que dice el mensaje y repite la orden |
| 3 | No hay con qué comparar. `sin-git`: no repitas nada, confirma con el usuario que el código no cambió tras la última revisión y dilo en el resumen. `sin-marca` o `marca-inalcanzable`: marca y despacha qa una sola vez o, si el usuario la omitió, marca tras una revisión limpia |

## 4. Desde el intento 2 se revisa el diff que aún no se ha visto

`<revisado>` es el extremo final del rango (`seleccion.rango`) que registró la última revisión de esa
tarea. Por eso `record` solo admite SHA en el rango.

- **Qué leen las lentes:** lo que fija la línea de contrato de `lens-prompts.md`, con `<revisado>` como
  `<desde>`. Juzgan todo ese diff, no solo las líneas de los gaps, y comprueban cada gap pendiente. Pueden
  abrir cualquier fichero y siguen a quien llama a lo que cambió.
- **Cuándo se lee el rango completo:** la lente no revisó esa tarea en la ronda anterior (tarea nueva en
  el grupo, lente recién activada, `no-ejecutada` o `fallida`), `<revisado>` no es antepasado de `HEAD`
  (`git merge-base --is-ancestor`) o se integró la rama base desde entonces. En la duda, el completo.
- **Qué lentes corren:** C y D se deciden siempre sobre el rango completo de la iniciativa. Ejecuta
  `review-lens-select.py` con la misma base que en el intento 1, nunca con `<revisado>`, y registra ese
  rango completo en `seleccion`. La puerta de alcance tampoco cambia de base.
