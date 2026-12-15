#!/bin/bash
# Produce uno o varios videos reiniciando antes de cada uno un servidor limpio con datos ficticios.
#   ./lote.sh SALIDA guion1.json guion2.json ...
SAL="$1"; shift
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
for g in "$@"; do
  pkill -f "uvicorn app.main:app --port 8777" 2>/dev/null; sleep 1
  D="$SAL/_datos"; rm -rf "$D"; mkdir -p "$D"
  (cd "$RAIZ/backend" && GAM_DATA_DIR="$D" nohup python3 -m uvicorn app.main:app --port 8777 > "$SAL/uvicorn.log" 2>&1 &)
  sleep 5
  python3 "$(dirname "$0")/demo_datos.py" > /dev/null 2>&1 || { echo "FALLO demo_datos"; exit 1; }
  python3 "$(dirname "$0")/producir.py" "$g" --salida "$SAL" || echo "FALLO $g"
done
pkill -f "uvicorn app.main:app --port 8777" 2>/dev/null
