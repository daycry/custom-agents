import re
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
NUCLEO = (
    "agent-kits/shared/doctor.py",
    "agent-kits/shared/mcp-client.py",
    "agent-kits/shared/knowledge-find.py",
    "skills/knowledge-services/scripts/backend-config.py",
    "skills/knowledge-services/scripts/knowledge-sync.py",
    "skills/knowledge-services/scripts/episodic-sync.py",
    "skills/knowledge-services/scripts/episodic_relations.py",
    "skills/knowledge-services/backends/__init__.py",
    "skills/knowledge-services/backends/_delivery.py",
    "commands/doctor.md",
    "commands/setup.md",
)
DIRECTORIO_BACKENDS = Path("skills/knowledge-services/backends")
TOOLS = ("remember", "publish_document", "revoke_document", "document_status", "event_status",
         "capture_policy", "document_manifest", "/api/memory/save", "/graph/snapshot", "export_dir")


def _nombres_backends(raiz):
    directorio = raiz / DIRECTORIO_BACKENDS
    tipos = set()
    for ruta in directorio.glob("*.py"):
        modulo = ruta.stem.replace("-", "_")
        if not ruta.is_file() or modulo.startswith(("_", "test_")):
            continue
        if modulo.endswith("_test") or modulo in {"test", "adaptador_prueba"}:
            continue
        tipos.add(ruta.stem)

    recursos = {ruta.name for ruta in directorio.glob("*_assets") if ruta.is_dir()}
    tipos.update(nombre.removesuffix("_assets") for nombre in recursos)
    nombres = tipos | recursos
    nombres.update(tipo.replace("-", "_") for tipo in tipos)
    nombres.update(tipo.replace("_", "-") for tipo in tipos)
    return nombres


@pytest.mark.parametrize("path", NUCLEO)
def test_nucleo_sin_backend_concreto(path):
    ruta = ROOT / path
    assert ruta.is_file(), f"Falta la pieza del núcleo {path}"
    source = ruta.read_text(encoding="utf-8")
    nombres = sorted(_nombres_backends(ROOT).union(TOOLS))
    especifico = re.compile(
        r"(?<![a-z0-9])(?:" + "|".join(map(re.escape, nombres)) + r")(?![a-z0-9])",
        re.IGNORECASE,
    )

    coincidencias = especifico.findall(source)
    assert not coincidencias, f"{path} contiene referencias a un backend concreto: {coincidencias}"


def test_descubre_adaptadores_y_recursos_del_arbol(tmp_path):
    directorio = tmp_path / DIRECTORIO_BACKENDS
    directorio.mkdir(parents=True)
    for nombre in ("proveedor_nuevo.py", "__init__.py", "_delivery.py", "test_backend.py",
                   "backend_test.py", "adaptador_prueba.py", "archivo_assets"):
        (directorio / nombre).touch()
    (directorio / "solo_recursos_assets").mkdir()

    assert _nombres_backends(tmp_path) == {
        "proveedor_nuevo", "proveedor-nuevo",
        "solo_recursos", "solo-recursos", "solo_recursos_assets",
    }
