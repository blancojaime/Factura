#!/bin/bash
# Genera sistema_actualizacion_vX.zip: SOLO el programa (app, public, database, bin, .htaccess y VERSION).
# NO incluye config/ ni storage/ (sus datos y su configuración) ni install.php.
set -e
R="$(cd "$(dirname "$0")/.." && pwd)"; V="$(cat "$R/VERSION")"; OUT="${1:-$R/../sistema_actualizacion_v$V.zip}"; T="$(mktemp -d)"
mkdir -p "$T/correspondencia"; cd "$R"
for d in app public database bin; do cp -a "$d" "$T/correspondencia/$d"; done
cp -a .htaccess VERSION "$T/correspondencia/"
rm -f "$T/correspondencia/public/install.php" "$T/correspondencia/database/"*.xlsx
(cd "$T" && rm -f "$OUT" && zip -qr "$OUT" correspondencia); rm -rf "$T"; echo "Listo: $OUT ($(du -h "$OUT" | cut -f1))"
