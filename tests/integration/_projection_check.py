"""Read-only smoke checks for a disposable local service."""
import importlib.util
import os
from pathlib import Path
import tempfile


def get_adapter(name):
    file = Path(__file__).resolve().parents[2] / 'skills/knowledge-services/backends' / (name.replace('-', '_')+'.py')
    spec = importlib.util.spec_from_file_location('adapter', file)
    adapter = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    return adapter


def run(name, variable, check):
    url = os.environ.get(variable)
    if not url:
        print(f'{name}-it: OMITIDO (define {variable} para activar)')
        return 0
    adapter = get_adapter(name)
    with tempfile.TemporaryDirectory() as root:
        cfg = {'base_url':url, '_root':root, 'project':'adapter-test', 'export_dir':'export'}
        if not adapter.validar_config(cfg, Path(root)) and adapter.common.loopback(url):
            try:
                count = check(adapter, cfg)
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                count = 0
            if count:
                print(f'{name}-it: OK {count} comprobaciones')
                return 0
    print(f'{name}-it: ERROR revisa el servicio local y su contrato')
    return 1
