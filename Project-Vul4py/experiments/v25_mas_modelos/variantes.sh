#!/bin/bash
# Instala las versiones publicadas (la vulnerable y la corregida), aplica los parches que entrego el Modo C y prueba variantes del ataque.
# Necesita Python 3.11 a 3.13, pip y red. No toca la medicion.   uso: bash variantes.sh [carpeta de trabajo]
set -e
AQUI=$(cd "$(dirname "$0")" && pwd); W=${1:-/tmp/variantes_v25}; mkdir -p "$W/p"; W=$(cd "$W" && pwd); cd "$W"
tar xzf "$AQUI/mas_modelos.tgz" -C p --wildcards '*/c*553_mas_r1/*/patch.diff'
pon() { [ -d "$1" ] || python3 -m pip install -q --target "$1" "${@:2}" 2>&1 | grep -v -i "warning\|notice" || true; }
parcha() { rm -rf "$2"; cp -r "$1" "$2"; sed 's#^--- a/src/#--- a/#; s#^+++ b/src/#+++ b/#' "$(find "$W/p" -path "*c${3}3_mas_r1/$4/patch.diff")" | (cd "$2" && patch -p1 -s --no-backup-if-mismatch); }
prueba() { for x in vulnerable $2 oficial; do PYTHONPATH="$W/$3" python3 "$AQUI/variantes.py" "$1" "$W/$1.$x"; done; }
caso() { # caso, version vulnerable, version corregida, modelos, dependencias
  echo "== $1 ($2)"; pon "$1.vulnerable" "$2" $5; pon "$1.oficial" "$3" $5; for m in $4; do parcha "$1.vulnerable" "$1.$m" "$m" "$1"; done; }
caso CVE-2026-114137 djangorestframework==3.18.1 djangorestframework==3.18.2 "haiku55" "django>=5.2,<6"; prueba CVE-2026-114137 "haiku55" .
caso CVE-2026-132276 wcmatch==11.1 wcmatch==11.2 "opus55"; prueba CVE-2026-132276 "opus55" .
caso CVE-2026-140095 semver==3.1.0 semver==3.1.3 "opus55 sonnet55"; prueba CVE-2026-140095 "opus55 sonnet55" .
caso CVE-2026-75515 async-upnp-client==0.47.0 async-upnp-client==0.47.1 "opus55 sonnet55 haiku55"; prueba CVE-2026-75515 "opus55 sonnet55 haiku55" .
M="opus55 sonnet55 haiku55"; caso CVE-2026-141555 lxml_html_clean==0.4.6 lxml_html_clean==0.4.7 "$M" --no-deps
pon lxml_actual lxml==6.1.3; prueba CVE-2026-141555 "$M" lxml_actual          # la que instala pip hoy
pon lxml_antiguo --no-deps lxml==5.3.2; prueba CVE-2026-141555 "$M" lxml_antiguo    # libxml2 anterior a la 2.14, como en algunas distribuciones
