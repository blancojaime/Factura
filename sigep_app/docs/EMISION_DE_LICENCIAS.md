# Emisión de licencias · JB Reportes SIGEP (uso exclusivo del proveedor)

El procedimiento completo está en **`Manual_Emision_Licencias_JB.pdf`** (en esta carpeta). Resumen:

* La app valida licencias firmadas con **Ed25519**; solo contiene la llave **pública** (`PUBLIC_KEY_B64` en `app/licencia.py`).
* La llave **privada** (`JB_clave_privada.key`) **nunca** se sube a GitHub ni se entrega a clientes.
* Emisor gráfico: `python tools/emisor_licencias_gui.py` · por comandos: `python tools/emisor_licencias.py emitir --privada JB_clave_privada.key --cliente "GAM" --maquina XXXX-XXXX-XXXX-XXXX --vence AAAA-MM-DD`
* Cada emisión queda registrada en `licencias_emitidas.csv` junto a la llave privada.
* Manual para el usuario final: `Manual_Activacion_JB_Reportes_SIGEP.pdf`.
