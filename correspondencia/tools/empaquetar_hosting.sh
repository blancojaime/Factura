#!/bin/bash
# Genera sistema_correspondencia_hosting.zip (liviano) para subir a un servidor web: sin videos, manuales, pruebas ni instaladores de Windows.
set -e
R="$(cd "$(dirname "$0")/.." && pwd)"; OUT="${1:-$R/../sistema_correspondencia_hosting.zip}"; T="$(mktemp -d)"
mkdir -p "$T/correspondencia" && cd "$R"
tar --exclude='./docs' --exclude='./tools' --exclude='./tests' --exclude='./instalador' --exclude='./*.bat' --exclude='./storage/uploads/*' --exclude='./storage/backups/*' --exclude='./storage/logs/*' --exclude='./storage/installed.lock' --exclude='./config/config.php' --exclude='./.git' -cf - . | tar -xf - -C "$T/correspondencia"
mkdir -p "$T/correspondencia/storage/"{uploads,backups,logs}; touch "$T/correspondencia/storage/uploads/.gitkeep" "$T/correspondencia/storage/backups/.gitkeep" "$T/correspondencia/storage/logs/.gitkeep"
mkdir -p "$T/correspondencia/config"; (cd "$T" && rm -f "$OUT" && zip -qr "$OUT" correspondencia); rm -rf "$T"; echo "Listo: $OUT ($(du -h "$OUT" | cut -f1))"
