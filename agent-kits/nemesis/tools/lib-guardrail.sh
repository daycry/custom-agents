#!/usr/bin/env bash
# ============================================================================
# lib-guardrail.sh — shared authorization gate for ALL active/DAST tooling.
#
# Active scanning (sending traffic to a live target) is only ever permitted
# against local / private-network hosts. Any public or external target is
# refused, hard. `source` this file and call guardrail_assert "<url>" at the
# top of every scanner before it emits a single request.
# ============================================================================

# >>> decisión (idéntica en agent-kits/nemesis/tools y agent-kits/qa; lo comprueba
# tests/test_active_tools_reach_only_local_hosts.py). Lista blanca: lo que no se reconoce se
# rechaza. Sin rangos [a-z] (dependen del idioma) ni sintaxis posterior a bash 3.2 (macOS).
#   Forma:  http(s)://host[:puerto][/ruta][?consulta][#ancla], o host[:puerto] suelto. Sin
#           credenciales, espacios, comillas, comas ni otro carácter fuera del juego de una URL.
#   Host:   IPv4 de cuatro octetos decimales en 127/8, 10/8, 172.16/12, 192.168/16 o 169.254/16;
#           0.0.0.0 (este equipo); ::1; localhost; host.docker.internal; *.test, *.local,
#           *.localhost, *.internal (con guion bajo admitido). Nunca los metadatos de nube (169.254.169.254 y sus nombres).
#   Límite: no resuelve DNS; un nombre local que apunte a una dirección pública pasa.
_GR_SEGUROS='].ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_~:/?#@!&()*+;=%[-'

_guardrail_ipv4_allowed(){  # $1 = solo dígitos y puntos
  local resto="$1." octeto n=0
  while [ -n "$resto" ]; do
    octeto="${resto%%.*}"; resto="${resto#*.}"; n=$((n + 1))
    case "$octeto" in
      [0123456789]|[123456789][0123456789]|1[0123456789][0123456789]) ;;
      2[01234][0123456789]|25[012345]) ;;
      *) return 1 ;;
    esac
  done
  [ "$n" -eq 4 ] || return 1
  case "$1" in
    169.254.169.254) return 1 ;;
    0.0.0.0|127.*|10.*|192.168.*|169.254.*) return 0 ;;
    172.1[6789].*|172.2[0123456789].*|172.3[01].*) return 0 ;;
  esac
  return 1
}

_guardrail_name_allowed(){  # $1 = nombre en minúsculas
  local resto="$1." etiqueta
  [ "${#1}" -le 253 ] || return 1
  while [ -n "$resto" ]; do
    etiqueta="${resto%%.*}"; resto="${resto#*.}"
    case "$etiqueta" in ''|-*|*-|*[!abcdefghijklmnopqrstuvwxyz0123456789_-]*) return 1 ;; esac
    [ "${#etiqueta}" -le 63 ] || return 1
  done
  case "$1" in
    metadata.google.internal|instance-data.ec2.internal) return 1 ;;
    localhost|*.test|*.local|*.localhost|*.internal) return 0 ;;
  esac
  return 1
}

_guardrail_parse(){  # 0 si es local; deja _GR_SCHEME, _GR_HOST, _GR_AUTH y _GR_TAIL
  local autoridad resto host puerto=''
  _GR_SCHEME=''; _GR_HOST=''; _GR_AUTH=''; _GR_TAIL=''
  case "$1" in ''|*[!$_GR_SEGUROS]*) return 1 ;; esac
  case "$1" in
    [Hh][Tt][Tt][Pp]://*)     _GR_SCHEME=http;  resto="${1#*://}" ;;
    [Hh][Tt][Tt][Pp][Ss]://*) _GR_SCHEME=https; resto="${1#*://}" ;;
    *[/?#]*) return 1 ;;                       # sin esquema solo vale host[:puerto]
    ::1) resto='[::1]' ;;
    *) resto="$1" ;;
  esac
  autoridad="${resto%%[/?#]*}"
  _GR_TAIL="${resto#"$autoridad"}"
  case "$autoridad" in
    '[::1]')            host='::1' ;;
    '[::1]:'*)          host='::1'; puerto="${autoridad#'[::1]:'}"; [ -n "$puerto" ] || return 1 ;;
    *[][@]*|*:*:*|*:)   return 1 ;;
    *:*)                host="${autoridad%%:*}"; puerto="${autoridad#*:}" ;;
    *)                  host="$autoridad" ;;
  esac
  case "$puerto" in
    '') ;;
    0*|*[!0123456789]*|??????*) return 1 ;;
    *) [ "$puerto" -le 65535 ] || return 1 ;;
  esac
  case "$host" in
    *[ABCDEFGHIJKLMNOPQRSTUVWXYZ]*)
      host="$(printf '%s' "$host" | tr 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' 'abcdefghijklmnopqrstuvwxyz')" ;;
  esac
  case "$host" in
    ::1) _GR_AUTH='[::1]' ;;
    *[!0123456789.]*) _guardrail_name_allowed "$host" || return 1; _GR_AUTH="$host" ;;
    *)                _guardrail_ipv4_allowed "$host" || return 1; _GR_AUTH="$host" ;;
  esac
  _GR_HOST="$host"
  _GR_AUTH="$_GR_AUTH${puerto:+:$puerto}"
}

guardrail_host_allowed(){ _guardrail_parse "$1"; }       # 0 si el objetivo es local/privado

guardrail_host_of(){       # host comprobado; vacío y 1 si se rechaza
  _guardrail_parse "$1" && printf '%s' "$_GR_HOST"
}

guardrail_authority_of(){  # host[:puerto] comprobado, para herramientas que no reciben una URL
  _guardrail_parse "$1" && printf '%s' "$_GR_AUTH"
}

guardrail_canonical(){     # la URL que se pasa a las herramientas: reconstruida de lo comprobado
  _guardrail_parse "$1" || return 1
  local cola="${_GR_TAIL%%#*}"                 # el ancla nunca se envía
  case "$cola" in /*) ;; *) cola="/$cola" ;; esac
  if [ -z "$_GR_SCHEME" ]; then                # host suelto: http, o https con el puerto 443
    case "$_GR_AUTH" in *:443) _GR_SCHEME=https ;; *) _GR_SCHEME=http ;; esac
  fi
  printf '%s' "$_GR_SCHEME://$_GR_AUTH$cola"
}

_guardrail_visible(){      # el objetivo rechazado, solo con ASCII imprimible
  printf '%s' "$1" | LC_ALL=C tr '\001-\037\177-\377' '?'
}

_guardrail_bad_char(){     # 0 si hay un carácter no admitido: deja _GR_CHAR y _GR_CODE (vacío si no es ASCII)
  local previo codigo
  _GR_CHAR=''; _GR_CODE=''
  case "$1" in *[!$_GR_SEGUROS]*) ;; *) return 1 ;; esac
  previo="${1%%[!$_GR_SEGUROS]*}"
  _GR_CHAR="${1:${#previo}:1}"
  codigo="$(printf '%d' "'$_GR_CHAR" 2>/dev/null)" || codigo=0
  if [ "$codigo" -gt 0 ] && [ "$codigo" -lt 128 ]; then _GR_CODE="$(printf '%%%02X' "$codigo")"; fi
  return 0
}
# <<< decisión

guardrail_assert(){  # exit 3 unless target is a permitted local/private host
  local cual='a non-ASCII character'
  if _guardrail_bad_char "$1"; then
    case "$_GR_CODE" in
      '') ;;
      %[01]?|%7F) cual='a control character' ;;
      *) cual="the character '$_GR_CHAR'" ;;
    esac
    echo "GUARDRAIL: '$(_guardrail_visible "$1")' refused: $cual is not accepted in a target. The host was not evaluated." >&2
    echo "In the path or query write it percent-encoded: ${_GR_CODE:-each of its UTF-8 bytes as %XX}. Examples: , -> %2C   { -> %7B   \$ -> %24" >&2
    exit 3
  fi
  if ! guardrail_host_allowed "$1"; then
    echo "GUARDRAIL: '$(_guardrail_visible "$1")' is NOT a local/private target — active scanning refused." >&2
    echo "Permitted: http(s)://host[:port][/path] or bare host[:port], without credentials; host = localhost, *.localhost, *.test, *.local, *.internal, host.docker.internal, ::1, 0.0.0.0, or a dotted IPv4 in 127/8, 10/8, 172.16/12, 192.168/16, 169.254/16 (never cloud metadata)." >&2
    echo "This toolkit only audits environments you own and are authorized to test." >&2
    exit 3
  fi
}
