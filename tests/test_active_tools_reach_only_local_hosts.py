"""nemesis y qa solo aceptan como objetivo hosts locales o privados.

`lib-guardrail.sh` (una copia por kit) decide por lista blanca y falla cerrado, y lo que comprueba es lo
mismo que reciben las herramientas. Ninguna prueba genera tráfico ni resuelve nombres: los escáneres se
sustituyen por dobles que solo apuntan sus argumentos. Los casos van juntos en un único proceso de bash.

Ejecutar: python3 -m pytest -q tests/test_active_tools_reach_only_local_hosts.py
"""
import ipaddress
import json
import os
import random
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
COPIAS = {"nemesis": ROOT / "agent-kits/nemesis/tools/lib-guardrail.sh",
          "qa": ROOT / "agent-kits/qa/lib-guardrail.sh"}
TOOLS = ROOT / "agent-kits/nemesis/tools"
_NATIVE_PATH = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep)
                               if "system32" not in p.lower() and "windowsapps" not in p.lower())
BASH = shutil.which("bash", path=_NATIVE_PATH)
con_bash = pytest.mark.skipif(BASH is None, reason="sin bash en PATH")

LOCALES = [
    "http://localhost", "https://localhost/", "http://localhost:8080/ruta?a=1&b=2#ancla", "HTTP://LOCALHOST:3000/",
    "http://127.0.0.1", "http://127.0.0.1:8000/", "http://127.255.255.254/", "http://10.0.0.1/", "http://10.255.0.9:81",
    "http://172.16.0.1/", "http://172.31.255.254/", "http://192.168.1.1/", "http://169.254.10.20/", "http://0.0.0.0:8000/",
    "http://[::1]", "http://[::1]:8080/", "https://[::1]/a", "::1", "[::1]", "[::1]:8080",
    "localhost", "localhost:8080", "127.0.0.1:65535", "miapp.test", "miapp.test:443", "https://miapp.test",
    "https://a.b-c.miapp.test/x", "http://impresora.local/", "http://app.localhost:5173/", "http://api.internal/",
    "http://a_b.test/", "http://mi_app.test", "web_1.internal:8080", "http://_x_.y_.local/a",
    "http://xn--mi-app-0wa.test/", "http://host.docker.internal:8080/", "host.docker.internal",
    "http://localhost/@ejemplo.com", "http://localhost/?correo=a@example.com", "http://localhost?x=@example.com",
    "http://localhost#@example.com", "http://localhost/a%20b?c[]=1", "http://localhost//example.com/",
]

AJENOS = [
    # nombres que solo se parecen a una dirección privada o a un sufijo local
    "10.example.com", "127.evil.com", "192.168.1.1.evil.com", "172.16.evil.com", "169.254.evil.com",
    "http://127.0.0.1.evil.com/", "http://localhost.evil.com/", "http://miapp.test.evil.com/", "http://mitest/",
    "http://example.com/", "example.com", "https://8.8.8.8/", "http://172.15.0.1/", "http://172.32.0.1/",
    "http://192.169.0.1/", "http://11.0.0.1/", "http://169.253.0.1/", "http://test/", "http://.test/", "local", ".internal",
    # la @ y los separadores de la autoridad
    "http://example.com/@localhost", "http://example.com?x=@localhost", "http://example.com#@localhost",
    "http://example.com\\@localhost", "http://localhost\\@example.com", "http://localhost\\.example.com",
    "http://usuario@localhost/", "http://localhost@example.com/", "http://usuario:clave@127.0.0.1/", "usuario@localhost",
    "http://localhost:80@example.com/", "http://@localhost/",
    # direcciones que no lo son, o escritas de otra forma
    "http://10.0.0.999/", "http://10.0.0.256/", "http://127.1/", "http://127.0.1", "127.1", "http://0x7f.1/", "0x7f000001",
    "http://2130706433/", "http://0177.0.0.1/", "http://010.0.0.1/", "http://127.0.0.01/", "http://10.0.0.1.5/",
    "http://10.0.0.1./", "http://10..0.1/", "http://10.0.0./", "http://0/", "http://0.0.0.1/", "http://1.1.1/",
    # IPv6 distinto de ::1
    "http://[::]/", "http://[::ffff:127.0.0.1]/", "http://[::ffff:8.8.8.8]/", "http://[fe80::1]/", "http://[2001:db8::1]/",
    "http://::1/", "::1:8080", "http://[::1", "http://::1]/", "http://[::1].evil.com/", "http://[::1]x/", "[localhost]",
    "http://[::1%25eth0]/", "0:0:0:0:0:0:0:1",
    # metadatos de nube
    "http://169.254.169.254/latest/meta-data/", "169.254.169.254", "http://metadata.google.internal/",
    "http://METADATA.google.internal/", "http://instance-data.ec2.internal/",
    # nombres mal formados
    "http://a..test/", "http://-a.test/", "http://a-.test/", "http://a.-b.test/", "http://mi_app.evil.com/", "http://_/", "http://a.test./",
    "http://localhost./", "http://%6cocalhost/", "http://localhost%2eevil.com/", "http://" + "a" * 64 + ".test/",
    "http://" + "a." * 126 + "test/", "http://ｌocalhost/", "http://localhost。evil.com/", "http://ı.test/",
    # puertos
    "http://localhost:/", "http://localhost:0/", "http://localhost:65536/", "http://localhost:99999999999999999999/",
    "http://localhost:80:80/", "http://localhost:a/", "http://localhost:-1/", "http://localhost:080/", "localhost:80,81",
    # otros esquemas, rutas sin esquema, listas y rangos que alguna herramienta expandiría
    "ftp://localhost/", "file:///etc/passwd", "gopher://localhost/", "//localhost/", "http:/localhost/", "http:localhost",
    "http:///localhost/", "http://", "https://", "", "-", "-x.test", "--proxy=x.test", "javascript:alert(1)",
    "localhost/ruta", "10.0.0.0/1", "192.168.0.0/16", "localhost,example.com", "http://localhost/,http://example.com/",
    "http://localhost/?a=1,example.com",
    # caracteres fuera del juego de una URL
    " http://localhost/", "http://localhost/ ", "http://localhost/ http://example.com/", "http://localhost/\thttp://a.b/",
    "http://localhost/\nhttp://example.com/", "http://localhost\n.example.com/", "http://localhost/\n", "\nlocalhost",
    "http://localhost/\r", "http://localhost/\x01", "http://localhost/\x7f", "http://localhost/'", 'http://localhost/"',
    "http://localhost/`id`", "http://localhost/$(id)", "http://localhost/$HOME", "http://localhost/\\", "http://localhost/<x>",
    "http://localhost/{a,b}", "http://localhost/{a}", "http://localhost/|id", "http://localhost/^", "http://localhost/ñ",
]

_REDES = [ipaddress.ip_network(r) for r in
          ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16", "0.0.0.0/32", "::1/128")]
_METADATOS = {"169.254.169.254", "metadata.google.internal", "instance-data.ec2.internal"}


def anfitrion(url):
    """Host al que conectaría un cliente: el que lee `urllib.parse`."""
    try:
        return urlsplit(url if "://" in url else "//" + (f"[{url}]" if url == "::1" else url)).hostname or ""
    except ValueError:
        return ""


def es_local(host):
    if host in _METADATOS:
        return False
    try:
        direccion = ipaddress.ip_address(host)
    except ValueError:
        return (host in ("localhost", "host.docker.internal")
                or bool(re.fullmatch(r"([a-z0-9_]([a-z0-9_-]*[a-z0-9_])?\.)+(test|local|localhost|internal)", host)))
    return any(direccion in red for red in _REDES if red.version == direccion.version)


def url_generada(azar):
    """URL verosímil o torcida: mezcla piezas locales, ajenas y separadores ambiguos."""
    hosts = ("localhost", "127.0.0.1", "10.0.0.7", "192.168.1.1", "172.20.0.2", "[::1]", "::1", "app.test", "mi_app.test", "x.local",
             "example.com", "8.8.8.8", "evil.test.com", "10.evil.com", "127.1", "0x7f.1", "2130706433", "169.254.169.254",
             "10.0.0.%d" % azar.randrange(400), "%d.%d.%d.%d" % tuple(azar.randrange(300) for _ in range(4)),
             "172.%d.0.1" % azar.randrange(10, 40), "[::ffff:10.0.0.1]")
    signos = ("@", "/", "?", "#", ":", "\\", ".", "//", ":80", "@", "%2f", "%40", "", "", " ", "\t", "\n", "'", ",", ";",
              "[", "]")
    if azar.random() < .4:                                          # forma limpia: que no todo se rechace
        return (azar.choice(("http://", "https://", "")) + azar.choice(hosts)
                + azar.choice(("", ":8080", "/", "/a?b=@example.com")))
    texto = azar.choice(("http://", "https://", "HTTP://", "", "http:", "//", "ftp://"))
    for _ in range(azar.randrange(1, 5)):
        texto += azar.choice(hosts) + azar.choice(signos)
    return texto


def decidir(copia, objetivos, tmp_path):
    """[(permitido, forma que recibe la herramienta)] de una copia, en un único proceso de bash."""
    entrada = tmp_path / "objetivos"
    entrada.write_bytes(b"".join(o.encode("utf-8") + b"\0" for o in objetivos))
    guion = ('. "$1"; while IFS= read -r -d "" o; do '
             'if guardrail_host_allowed "$o"; then printf "si "; guardrail_canonical "$o" 2>/dev/null; echo; '
             'else echo no; fi; done < "$2"')
    r = subprocess.run([BASH, "-c", guion, "_", COPIAS[copia].as_posix(), entrada.as_posix()],
                       capture_output=True, text=True, encoding="utf-8", timeout=900)
    lineas = [linea for linea in r.stdout.splitlines() if linea]
    assert len(lineas) == len(objetivos), r.stderr[-2000:]
    return [(linea.startswith("si"), linea[3:].strip()) for linea in lineas]


@con_bash
@pytest.mark.parametrize("copia", COPIAS)
def test_guardrail_allows_only_the_listed_local_forms(copia, tmp_path):
    salida = decidir(copia, LOCALES + AJENOS, tmp_path)
    rechazados = [o for o, (ok, _) in zip(LOCALES, salida) if not ok]
    admitidos = [o for o, (ok, _) in zip(AJENOS, salida[len(LOCALES):]) if ok]
    assert (rechazados, admitidos) == ([], [])


@con_bash
def test_generated_urls_are_allowed_only_when_the_client_would_connect_locally(tmp_path):
    azar = random.Random(20261223)
    objetivos = [url_generada(azar) for _ in range(1500)]
    salidas = {copia: decidir(copia, objetivos, tmp_path) for copia in COPIAS}
    assert salidas["nemesis"] == salidas["qa"]
    fallos = [(o, c) for o, (ok, c) in zip(objetivos, salidas["nemesis"])
              if ok and not (es_local(anfitrion(o)) and anfitrion(c) == anfitrion(o))]
    assert fallos == []
    assert sum(ok for ok, _ in salidas["nemesis"]) > 150              # la propiedad no se cumple en vacío


@con_bash
def test_both_kit_copies_decide_the_same_for_every_form(tmp_path):
    objetivos = LOCALES + AJENOS
    assert decidir("nemesis", objetivos, tmp_path) == decidir("qa", objetivos, tmp_path)
    comun = [re.search(r"(?s)# >>> decisión.*# <<< decisión", c.read_text(encoding="utf-8")) for c in COPIAS.values()]
    assert all(comun) and comun[0].group() == comun[1].group()


@con_bash
@pytest.mark.parametrize("copia", COPIAS)
def test_refusal_exits_3_and_prints_no_control_characters(copia):
    guion = '. "$1"; guardrail_assert "$2"; echo sigue'
    orden = [BASH, "-c", guion, "_", COPIAS[copia].as_posix()]
    for objetivo in ("http://example.com/\x1b[2J", "http://example.com/\u009b2J", "http://example.com/\u202etset."):
        r = subprocess.run(orden + [objetivo], capture_output=True, timeout=60)
        assert r.returncode == 3 and b"sigue" not in r.stdout
        eco = r.stderr.split(b"\n")[0].split(b"'")[1]                   # el objetivo, tal como se imprime
        assert b"GUARDRAIL" in r.stderr and eco.startswith(b"http://example.com/")
        assert all(32 <= octeto < 127 for octeto in eco), eco
    r = subprocess.run(orden + ["http://localhost:8080/"], capture_output=True, timeout=60)
    assert r.returncode == 0 and b"sigue" in r.stdout


@con_bash
@pytest.mark.parametrize("copia,afirma", [("nemesis", "is NOT a local/private target"), ("qa", "NO es un objetivo local/privado")])
def test_refusal_by_character_explains_how_to_encode_it(copia, afirma, tmp_path):
    """El host no se ha evaluado: el mensaje no dice que sea local ni que no lo sea."""
    casos = [("http://localhost/api?ids=1,2,3", ",", "%2C"), ("http://localhost/odata?$filter=a", "$", "%24"),
             ("http://localhost/{id}", "{", "%7B"), ("http://example.com/a,b", ",", "%2C"),
             ("http://localhost/a b", " ", "%20"), ("http://localhost/ñ", None, None), ("http://example.com/", None, "ajeno"),
             ("http://localhost/a\tb", None, "%09"), ("http://localhost/a\x7f", None, "%7F")]
    control = {"nemesis": "a control character", "qa": "un carácter de control"}[copia]
    entrada = tmp_path / "objetivos"
    entrada.write_bytes(b"".join(o.encode("utf-8") + b"\0" for o, _, _ in casos))
    guion = '. "$1"; while IFS= read -r -d "" o; do (guardrail_assert "$o") 2>&1; printf "exit %s\\0" "$?"; done < "$2"'
    r = subprocess.run([BASH, "-c", guion, "_", COPIAS[copia].as_posix(), entrada.as_posix()],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    salidas = r.stdout.split("\0")[:-1]
    assert len(salidas) == len(casos), r.stderr
    for (objetivo, caracter, codigo), salida in zip(casos, salidas):
        assert salida.endswith("exit 3"), objetivo
        assert (afirma in salida) == (codigo == "ajeno"), salida
        if caracter:
            assert f"'{caracter}'" in salida and codigo in salida, salida
        elif codigo is None:
            assert "UTF-8" in salida, salida
        elif codigo != "ajeno":
            assert control in salida and codigo in salida and "'?'" not in salida, salida


# ------------------------------------------------------- escáneres con dobles ----

HERRAMIENTAS = ("httpx", "wafw00f", "testssl", "nuclei", "nikto", "sqlmap", "curl")
DOBLE = r"""#!/usr/bin/env bash
{ printf '%s\0' "@@${0##*/}" "$@"; printf 'proxy=%s\0' "${http_proxy:-}${HTTPS_PROXY:-}${ALL_PROXY:-}"
  printf 'no_proxy=%s\0' "${NO_PROXY:-}${no_proxy:-}"
  case "${0##*/}" in httpx*) printf 'stdin=%s\0' "$(cat)";; esac; } >> "$REGISTRO"
case "${0##*/}" in curl*) printf 'HTTP/1.1 302 Found\r\nLocation: http://example.com/\r\n\r\n';; esac
exit 0
"""


def escanear(script, args, tmp_path):
    """Ejecuta un escáner con todas las herramientas dobladas: (proceso, [(herramienta, argumentos)])."""
    bindir = tmp_path / "herramientas" / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    for nombre in HERRAMIENTAS:
        for sufijo in ("", ".exe") if os.name == "nt" and nombre in ("httpx", "nuclei") else ("",):
            (bindir / (nombre + sufijo)).write_text(DOBLE, encoding="utf-8", newline="\n")
            (bindir / (nombre + sufijo)).chmod(0o755)
    registro = tmp_path / "registro"
    registro.write_bytes(b"")
    env = dict(os.environ, SECURITY_TOOLS_DIR=bindir.parent.as_posix(), REGISTRO=registro.as_posix(),
               PATH=str(bindir) + os.pathsep + _NATIVE_PATH,
               http_proxy="http://proxy.example:3128", HTTPS_PROXY="http://proxy.example:3128",
               ALL_PROXY="http://proxy.example:3128")
    r = subprocess.run([BASH, (TOOLS / script).as_posix(), *args], cwd=tmp_path, env=env,
                       capture_output=True, text=True, encoding="utf-8", timeout=900)
    llamadas = []
    for campo in registro.read_bytes().decode("utf-8").split("\0")[:-1]:
        if campo.startswith("@@"):
            llamadas.append((campo[2:].removesuffix(".exe"), []))
        else:
            llamadas[-1][1].append(campo)
    return r, llamadas


@con_bash
def test_external_tools_receive_the_checked_target_as_one_argument_and_do_not_follow_redirects(tmp_path):
    objetivo = "https://miapp.test:8443/a?b=1&c=@example.com;d"
    r, llamadas = escanear("run-external.sh", [objetivo, "sal ida", "--sqli", "http://localhost/?id=1&x=2"], tmp_path)
    assert r.returncode == 0, r.stderr
    por_nombre = dict(llamadas)
    assert set(por_nombre) == set(HERRAMIENTAS) - {"curl"}
    assert "stdin=" + objetivo in por_nombre["httpx"]
    for nombre in ("wafw00f", "nuclei", "nikto"):
        assert objetivo in por_nombre[nombre], nombre
    assert "miapp.test:8443" in por_nombre["testssl"]
    assert "http://localhost/?id=1&x=2" in por_nombre["sqlmap"]
    for nombre, opcion in (("wafw00f", "--noredirect"), ("nuclei", "-disable-redirects"), ("nuclei", "-no-interactsh"),
                           ("nikto", "-nocheck"), ("sqlmap", "--ignore-redirects"), ("sqlmap", "refresh intent=N"),
                           ("sqlmap", "--ignore-proxy")):
        assert opcion in por_nombre[nombre], (nombre, opcion)
    assert all("proxy=" in args for args in por_nombre.values())      # ningún proxy heredado del entorno
    # Sin variables, requests y urllib leen el proxy del sistema (registro de Windows, macOS).
    assert all("no_proxy=**" in args for args in por_nombre.values())


@con_bash
def test_bare_targets_become_one_explicit_url_for_every_tool(tmp_path):
    r, llamadas = escanear("run-external.sh", ["::1", "salida"], tmp_path)
    assert r.returncode == 0, r.stderr
    por_nombre = dict(llamadas)
    assert "stdin=http://[::1]/" in por_nombre["httpx"] and "http://[::1]/" in por_nombre["nuclei"]
    assert "testssl" not in por_nombre and "sqlmap" not in por_nombre


@con_bash
@pytest.mark.parametrize("script,args", [
    ("run-external.sh", ["http://localhost/';touch colado;'", "salida"]),
    ("run-external.sh", ["http://localhost/", "salida", "--sqli", "http://example.com/?x=@localhost"]),
    ("run-external.sh", ["http://example.com/@localhost", "salida"]),
    ("active-scan.sh", ["http://example.com?x=@localhost", "salida"]),
])
def test_refused_targets_launch_no_tool(script, args, tmp_path):
    r, llamadas = escanear(script, args, tmp_path)
    assert r.returncode == 3 and llamadas == []
    assert not (tmp_path / "colado").exists()


@con_bash
def test_own_scanner_never_leaves_the_checked_host(tmp_path):
    r, llamadas = escanear("active-scan.sh", ["HTTP://LocalHost:8080?x=@example.com", "salida"], tmp_path)
    assert r.returncode == 0, r.stderr
    assert json.loads((tmp_path / "salida/active-scan.json").read_text(encoding="utf-8"))["target"]
    assert len(llamadas) > 10
    for nombre, args in llamadas:
        assert nombre == "curl" and args[0] == "-q"                   # -q: ni ~/.curlrc puede activar --location
        assert {"--globoff", "--noproxy"} <= set(args)
        assert not {"-L", "--location", "--location-trusted"} & set(args)
        urls = [a for a in args if re.match(r"(?i)https?://", a)]
        assert urls and all(anfitrion(u) == "localhost" for u in urls), args


@con_bash
def test_end_to_end_runner_gets_the_rebuilt_url(tmp_path):
    """Ejecuta la orden que `agents/qa.md` da al agente, con `npx` doblado."""
    texto = (ROOT / "agents/qa.md").read_text(encoding="utf-8")
    orden = re.search(r'(?s)(BASE="\$\(bash -c .*?npx playwright test \) \|\| true)', texto).group(1)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "npx").write_text('#!/usr/bin/env bash\nprintf "%s" "$QA_BASE_URL" > recibida\nexit 1\n', encoding="utf-8", newline="\n")
    (bindir / "npx").chmod(0o755)
    env = dict(os.environ, PATH=str(bindir) + os.pathsep + _NATIVE_PATH, CACHE=tmp_path.as_posix(),
               QAKIT=COPIAS["qa"].parent.as_posix(), DIR="salida")
    recibida = tmp_path / "recibida"
    kit = env["QAKIT"]
    for objetivo, qakit, esperada in (("localhost:3000", kit, "http://localhost:3000/"),
                                      ("http://example.com/@localhost", kit, None),
                                      ("http://localhost:3000", kit + "/no-existe", None)):
        recibida.unlink(missing_ok=True)
        r = subprocess.run([BASH, "-s"], input=orden.replace("<URL>", objetivo).encode("utf-8"),
                           env=dict(env, QAKIT=qakit), cwd=tmp_path, capture_output=True, timeout=120)
        assert (recibida.read_text(encoding="utf-8") if recibida.exists() else None) == esperada
        # Un fallo de los tests no corta la orden; no poder comprobar la URL, sí, y lo dice.
        assert r.returncode == (0 if esperada else 3), objetivo
        assert esperada or b"no se ejecuta" in r.stderr, r.stderr
