#!/usr/bin/env bash
# Construye dist/EvaluadorANPE-Setup-<versión>.exe  (requiere: bash, python3+pip, curl, makensis [apt install nsis])
# El instalador resultante NO necesita Internet en el equipo destino.
set -euo pipefail
cd "$(dirname "$0")"
PY_VER=3.12.8
mkdir -p payload/wheels dist stage

echo "== 1/4 Copia limpia de la aplicación"
rm -rf stage/app && mkdir -p stage/app
( cd .. && tar cf - --exclude='__pycache__' --exclude='*.pyc' --exclude='.pytest_cache' --exclude='instalador' --exclude='tests' \
    --exclude='build' --exclude='dist' --exclude='*.anpedb*' --exclude='.venv' . ) | tar xf - -C stage/app

echo "== 2/4 Componentes de Windows (se descargan una sola vez)"
[ -f payload/python-installer.exe ] || curl -fsSL -o payload/python-installer.exe "https://www.python.org/ftp/python/${PY_VER}/python-${PY_VER}-amd64.exe"
[ -f payload/vc_redist.x64.exe ]   || curl -fsSL -o payload/vc_redist.x64.exe "https://aka.ms/vs/17/release/vc_redist.x64.exe"
if ! ls payload/wheels/*.whl >/dev/null 2>&1; then
  python3 -m pip download -q -d payload/wheels --platform win_amd64 --python-version 3.12 --only-binary=:all: --implementation cp \
      -r ../requirements-runtime.txt
fi
# comprobación: las ruedas resuelven TODAS las dependencias sin red
python3 -m pip download -q --no-index --find-links payload/wheels -d /tmp/anpe_chk --platform win_amd64 --python-version 3.12 \
    --only-binary=:all: --implementation cp -r ../requirements-runtime.txt
( cd payload && sha256sum python-installer.exe vc_redist.x64.exe wheels/*.whl > SHA256SUMS.txt )

echo "== 3/4 Compilando instalador"
makensis -V2 EvaluadorANPE.nsi

echo "== 4/4 Resultado"
sha256sum dist/EvaluadorANPE-Setup-*.exe | tee dist/SHA256.txt
ls -lh dist/
