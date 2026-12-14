#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${NODE_AUTH_TOKEN:-}" ]]; then
  echo "::warning::NPM_TOKEN ausente. Se omite el staging de npm."
  exit 0
fi

shopt -s nullglob
tarballs=(./release-assets/daycry-custom-agents-*.tgz)
if [[ ${#tarballs[@]} != 1 ]]; then
  echo "::error::Se esperaba un solo tarball npm en los assets."
  exit 1
fi
tarball="${tarballs[0]}"
package='@daycry/custom-agents'
tag="${NPM_RELEASE_TAG:-$GITHUB_REF_NAME}"
manifest="$(tar -xOzf "$tarball" package/package.json)"
version="$(node -p '
  const { name, version } = JSON.parse(require("node:fs").readFileSync(0, "utf8"))
  if (name !== process.argv[1] || typeof version !== "string") {
    throw new Error("Nombre o versión del paquete inválidos")
  }
  version
' "$package" <<< "$manifest")"
if [[ "$tag" != "v$version" ]]; then
  echo "::error::La versión $version del tarball no coincide con $tag."
  exit 1
fi

npm install --global --ignore-scripts npm@11.21.3
spec="$package@$version"
if published="$(npm view "$spec" version dist.integrity --json --prefer-online)"; then
  if [[ -n "$published" ]]; then
    remote="$(node -p 'JSON.parse(require("node:fs").readFileSync(0, "utf8"))["dist.integrity"]' <<< "$published")"
    local_integrity="sha512-$(openssl dgst -sha512 -binary "$tarball" | openssl base64 -A)"
    if [[ "$remote" != "$local_integrity" ]]; then
      echo "::error::La integridad de $spec en npm difiere del tarball de la release."
      exit 1
    fi
    echo "$spec ya está publicado con la misma integridad."
    exit 0
  fi
elif ! node -e 'const data = JSON.parse(require("node:fs").readFileSync(0, "utf8").trim() || "{}"); process.exit(data.error?.code === "E404" ? 0 : 1)' <<< "$published"; then
  echo "::error::No se pudo determinar si $spec existe en npm."
  exit 1
fi

staged="$(npm stage list "$package" --json)"
local_shasum="$(sha1sum "$tarball" | cut -d' ' -f1)"
stage_status="$(node -p '
  const pending = JSON.parse(require("node:fs").readFileSync(0, "utf8"))
    .filter(item => item.version === process.argv[1] && item.status === "pending")
  if (!pending.length) "missing"
  else pending.every(item => item.shasum === process.argv[2]) ? "same" : "different"
' "$version" "$local_shasum" <<< "$staged")"
case "$stage_status" in
  different)
    echo "::error::El tarball en staging para $spec difiere del de la release."
    exit 1
    ;;
  same)
    echo "$spec ya está en staging. Queda pendiente su aprobación con 2FA."
    exit 0
    ;;
esac

dist_tag=latest
if [[ "${version%%+*}" == *-* ]]; then dist_tag=next; fi
npm stage publish "$tarball" --access public --provenance --tag "$dist_tag" --ignore-scripts
