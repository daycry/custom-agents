"""Synthetic workspace for the local memory browser scenarios."""

import json
import os
from pathlib import Path
import sys
from threading import Thread

for _s in (sys.stdin, sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass  # noqa: BLE001 — sin reconfigure, ya leído o None (capsys, pythonw)


def write(root, relative, text):
    path = root / 'docs/knowledge' / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='')
    os.utime(path, (946684800, 946684800))


def seed(root, partial):
    if partial:
        write(root, 'adr/ADR-081.md', 'á' * (256 * 1024))
        return
    write(root, 'adr/ADR-081.md', '---\nid: ADR-081\nestado: obsoleta\n'
          'sucesor: fixture.DECISION.b\n---\n\n# Caché anterior\n\nConserva el resultado anterior.\n')
    write(root, 'approved/adr/fixture.DECISION.b.md', '---\nid: fixture.DECISION.b\nestado: aprobado\n'
          'version: 2\ncategory: DECISION\nevidencia: human_confirmed_rule\n'
          'curador: knowledge-curator\nfecha_aprobacion: 2026-10-13\nproposed_by: fixture-agent\n'
          '---\n\n# Caché vigente\n\nComprueba la generación de la caché.\n')
    write(root, 'adr/ADR-082.md', '---\nid: ADR-082\nestado: aceptada\nfecha: 2026-10-12\n---\n\n# Déjà vu heredado\n')
    write(root, 'adr/ADR-083.md', '---\nid: ADR-083\nestado: aceptada\n---\n\n# Caché extensa\n\n' + '🧪á' * 32768)
    write(root, 'candidates/pending/candidata.md', '---\ncategory: DECISION\n---\n\n# Propuesta de caché\n')
    for session, summary, text in (
        ('cita-exacta', 'Lectura con cita exacta', 'Consultamos `ADR-081`.'),
        ('solo-titular', 'Lectura por palabras del titular', 'Comentamos Caché anterior y `ADR-0810`.'),
    ):
        write(root, f'journal/2026-12-10-{session}.md', '---\nfecha: "2026-12-10"\n'
              f'session_id: "{session}"\nresumen: "{summary}"\nfuente: "fixture"\n---\n\n## Resumen\n\n{text}\n')


def main():
    root = Path(sys.argv[1]).resolve()
    seed(root, sys.argv[2] == 'partial')
    sys.path.insert(0, str(Path.cwd() / 'skills/plugin-panel/scripts'))
    import control_center as console

    workspace = console.REGISTRY.Workspace('fixture', 'Memoria de prueba', root, ('codex',))
    with console.create_server({'fixture': workspace}) as server:
        read = console.USE_CASES.DATA.memoria
        failure = root / 'fail-refresh'
        console.USE_CASES.DATA._ahora = lambda: '2026-12-11T10:00:00Z'
        server.service.reads.clock = lambda: 160.0 if failure.exists() else 100.0

        def memory(project):
            if failure.exists():
                raise OSError('synthetic refresh failure')
            return read(project)

        console.USE_CASES.DATA.memoria = memory

        def stop():
            sys.stdin.read()
            server.shutdown()

        Thread(target=stop, daemon=True).start()
        print(json.dumps({'port': server.server_port, 'token': server.token}), flush=True)
        server.serve_forever(poll_interval=0.1)


if __name__ == '__main__':
    main()
