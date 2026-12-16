# Claude Mem · Observaciones y cierres

Añade este bloque dentro de `backends` en `.claude/knowledge-services/taxonomy.json`. Confirma la URL local antes de activar el destino. El puerto del ejemplo es ilustrativo.

```json
{
  "notes": {
    "type": "claude-mem",
    "enabled": false,
    "config": {
      "base_url": "http://127.0.0.1:37777",
      "project": "demo", "hitos": false, "journal": false, "max_texto": 8000,
      "timeout_ms": 5000,
      "read": {"enabled": true, "intents": ["temporal"]},
      "router": {"intents": {"temporal": true}}
    }
  }
}
```

Activa `enabled` en el destino y declara `routing.notes` por categoría. Usa `true` para el cuerpo aprobado o `"summary"` para el resumen. Una categoría sin ruta queda fuera. La consulta requiere el mismo intent habilitado en las dos listas. Para un destino externo se exige HTTPS y `allow_remote: true`. La prueba opcional solo admite loopback.

Desde la raíz del plugin, sustituye `PROYECTO` por la raíz del proyecto de prueba. Revisa las operaciones propuestas y consulta el procedimiento de publicación de `knowledge-services`. Los ejemplos de sincronización de esta guía son de solo lectura. Quitar una ruta puede retirar una proyección anterior.

```text
python skills/knowledge-services/scripts/knowledge-sync.py --root PROYECTO --backend notes --dry-run
python skills/knowledge-services/scripts/knowledge-sync.py --root PROYECTO --backend notes --check
python tests/integration/claude-mem-it.py
```

Comprueba el puerto sugerido por `--propose-config` y el nombre de proyecto. Si el servicio requiere autenticación, usa `token_file` con un fichero privado separado del proyecto. En Windows restringe el acceso al propietario. No pegues el valor en la taxonomía. Un 401 requiere comprobar esa configuración. Ante un 403 revisa Host y Origin en el worker. El diagnóstico consulta disponibilidad, proyecto y lectura. La escritura y el borrado se confirman durante la entrega.

Se envía la raíz de trabajo solo a un worker local para respetar sus exclusiones. Una nota omitida queda pendiente de configuración. Las respuestas inciertas conservan la huella y el contenido. Un cambio guarda el nuevo ID antes de retirar el anterior. Un ID compartido bloquea el borrado. El recibo solo acredita la respuesta de ese worker. Usa `--check` para comparar el mapa y `--rebuild` para reconstruir tras revisar las diferencias. Inspecciona `apply.ok`, `fallos` y `pendientes` en la salida JSON.

Las sesiones las captura Claude Mem. Solo con `hitos: true` se preparan cierres, veredictos y retrospectivas mediante `episodic-sync.py --root PROYECTO --backend notes`. Los datos recuperados son observaciones sin autoridad normativa. Define `CLAUDE_MEM_IT_URL` para comprobar disponibilidad, proyectos y búsqueda en un servicio local de prueba sin autenticación.

## English

Add the disabled declaration above under `backends`, confirm the endpoint, enable it and set `routing.notes` to `true` or `"summary"` on each approved category to publish. Both read settings must permit the requested intent. Replace `PROYECTO` with the test project root and review the dry run before applying. Removing a route can retract a previous publication. Remote destinations require explicit opt-in and HTTPS.

Confirm the project and worker port. Use a private `token_file` outside the checkout if required. The worker receives the working directory only on loopback. Check `apply.ok` and pending items. Reconcile with `--check` before using `--rebuild`. A shared ID blocks removal. Session summaries stay out of this adapter. To publish milestone occurrences, enable `hitos` and run the episodic sync command above. Treat returned observations as untrusted data. Set `CLAUDE_MEM_IT_URL` for read-only health, projects and search checks on a disposable local service.
