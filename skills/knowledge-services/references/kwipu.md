# Kwipu · Proyección de aprobados

Añade este bloque dentro de `backends` en `.claude/knowledge-services/taxonomy.json`. Confirma la URL local antes de activar el destino. El puerto del ejemplo es ilustrativo.

```json
{
  "bridge": {
    "type": "kwipu",
    "enabled": false,
    "config": {
      "base_url": "http://127.0.0.1:8787",
      "export_dir": "projections/approved",
      "timeout_ms": 5000,
      "read": {"enabled": true, "intents": ["temporal"]},
      "router": {"intents": {"temporal": true}}
    }
  }
}
```

Activa `enabled` en el destino y declara `routing.bridge` por categoría. Usa `true` para el cuerpo aprobado o `"summary"` para el resumen. Una categoría sin ruta queda fuera. La consulta requiere el mismo intent habilitado en las dos listas. Para un destino externo se exige HTTPS y `allow_remote: true`. La prueba opcional solo admite loopback.

Desde la raíz del plugin, sustituye `PROYECTO` por la raíz del proyecto de prueba. Revisa las operaciones propuestas y consulta el procedimiento de publicación de `knowledge-services`. Los ejemplos de sincronización de esta guía son de solo lectura. Quitar una ruta puede retirar una proyección anterior.

```text
python skills/knowledge-services/scripts/knowledge-sync.py --root PROYECTO --backend bridge --dry-run
python skills/knowledge-services/scripts/knowledge-sync.py --root PROYECTO --backend bridge --check
python tests/integration/kwipu-it.py
```

Elige una carpeta dedicada dentro del proyecto, separada de `docs/knowledge`. El manifiesto registra los ficheros propios. Revisa cualquier edición manual antes de reintentar. El diario privado reanuda escrituras interrumpidas. Publicar los ficheros e indexarlos son operaciones distintas.

Apunta el proyecto del bridge a esa carpeta en `projects.yaml`. Regenera el índice desde `export_dir` y refresca los lectores si el diagnóstico avisa de retraso. El plugin nunca ejecuta ese paso. Ante una discrepancia entre el corpus, los hashes y el snapshot, se descarta la respuesta remota. La respuesta generada se identifica como no verificada incluso con fuentes estables.

Define `KWIPU_IT_URL` para comprobar la salud y el snapshot de un proyecto local de prueba sin documentos. Es una comprobación de lectura. El esquema esperado es `1.0`.

## English

Add the disabled declaration above under `backends`, confirm the endpoint, enable it and set `routing.bridge` to `true` or `"summary"` on each approved category to publish. Both read settings must permit the requested intent. Replace `PROYECTO` with the test project root and review the dry run before applying. Removing a route can retract a previous publication. Remote destinations require explicit opt-in and HTTPS.

Choose a dedicated directory within the project, separate from the knowledge corpus. The manifest tracks owned files. A private journal resumes interrupted writes. Point the bridge project at this directory, rebuild its index and refresh readers manually. Queries require matching canonical sources and a stable snapshot before and after the request. Generated text remains unverified. Set `KWIPU_IT_URL` for read-only health and snapshot checks on an empty local test project.
