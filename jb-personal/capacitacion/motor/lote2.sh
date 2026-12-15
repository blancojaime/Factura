#!/bin/bash
# Igual que lote.sh, pero respeta "demo_minimo": true del guion (sin marcaciones precargadas).
SAL="$1"; shift
RAIZ="$(cd "$(dirname "$0")/../.." && pwd)"
for g in "$@"; do
  pkill -f "uvicorn app.main:app --port 8777" 2>/dev/null; sleep 1
  D="$SAL/_datos"; rm -rf "$D"; mkdir -p "$D"
  (cd "$RAIZ/backend" && GAM_DATA_DIR="$D" nohup python3 -m uvicorn app.main:app --port 8777 > "$SAL/uvicorn.log" 2>&1 &)
  for k in $(seq 1 40); do curl -s -o /dev/null http://127.0.0.1:8777/ && break; sleep 1; done; sleep 2
  MIN=$(python3 -c "import json,sys;print('1' if json.load(open(sys.argv[1])).get('demo_minimo') else '')" "$g")
  DEMO_MINIMO="$MIN" python3 "$(dirname "$0")/demo_datos.py" > /dev/null 2>&1 || { echo "FALLO demo_datos"; exit 1; }
  python3 "$(dirname "$0")/producir.py" "$g" --salida "$SAL" || echo "FALLO $g"
done
pkill -f "uvicorn app.main:app --port 8777" 2>/dev/null
