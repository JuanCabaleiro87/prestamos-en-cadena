#!/usr/bin/env sh
# Revisión con IA (GGA) de los archivos staged, según las reglas de AGENTS.md.
# Para omitirla a propósito: SKIP=gga git commit ...
set -eu

if ! command -v gga >/dev/null 2>&1; then
  echo "GGA no está instalado, y este repo revisa cada commit con GGA."
  echo "  Instalalo: https://github.com/Gentleman-Programming/gentleman-guardian-angel#installation"
  echo "  Para omitir la revisión a propósito: SKIP=gga git commit ..."
  exit 1
fi

exec gga run
