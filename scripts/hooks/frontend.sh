#!/usr/bin/env sh
# Corre ESLint o Prettier dentro de frontend/ sobre los archivos que recibe de pre-commit.
# pre-commit pasa las rutas desde la raíz del repo (frontend/src/...), así que se les
# quita el prefijo antes de ejecutar la herramienta en la carpeta del paquete.
# Uso: frontend.sh eslint|prettier <archivos...>
set -eu

tool="$1"
shift
cd frontend
for file in "$@"; do
  shift
  set -- "$@" "${file#frontend/}"
done

case "$tool" in
  eslint) exec pnpm exec eslint --fix --no-warn-ignored --max-warnings=0 "$@" ;;
  prettier) exec pnpm exec prettier --write --ignore-unknown "$@" ;;
  *) echo "Herramienta desconocida: $tool" >&2; exit 2 ;;
esac
