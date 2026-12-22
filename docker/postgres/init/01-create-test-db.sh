#!/bin/sh
# Crea la base de tests junto a la de desarrollo. Solo corre la primera vez
# que se inicializa el volumen.
set -eu

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
  CREATE DATABASE "$POSTGRES_TEST_DB";
EOSQL
