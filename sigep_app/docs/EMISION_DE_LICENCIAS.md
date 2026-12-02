# Emisión de licencias · JB Reportes SIGEP (uso exclusivo del proveedor)

La aplicación valida licencias firmadas con **Ed25519**. Solo contiene la llave **pública** (`PUBLIC_KEY_B64` en `app/licencia.py`).
La llave **privada** (`JB_clave_privada.key`) **nunca** debe subirse a GitHub ni entregarse a clientes: quien la tenga puede emitir licencias.

## 1. Emitir una licencia para un cliente
1. El cliente abre la app → «Activación» → copia su **ID de equipo** (`XXXX-XXXX-XXXX-XXXX`) y se lo envía.
2. Ejecute (necesita Python y `pip install cryptography`):

```bash
python tools/emisor_licencias.py emitir --privada JB_clave_privada.key --cliente "GAM de Laja" --maquina A433-6A35-77D0-80B4 --vence 2027-12-31
```
   * `--vence` omitido → licencia **perpetua**. `--maquina "*"` → no atada a un equipo (úsela solo para pruebas/cortesía).
   * Genera `licencia_<cliente>.jbkey` y muestra la llave `JB1-…`. Envíe el archivo o el texto al cliente.
3. El cliente la pega en «Activar» (o carga el `.jbkey`).

## 2. Verificar una llave
```bash
python tools/emisor_licencias.py verificar --clave JB1-... --maquina A433-6A35-77D0-80B4
```

## 3. Renovar / cambio de equipo
Emita una llave nueva con el nuevo vencimiento o con el nuevo ID de equipo. No hay que reinstalar.

## 4. Rotar el par de llaves (si la privada se filtra)
```bash
python tools/emisor_licencias.py init --dir llaves_privadas
```
Copie el `PUBLIC_KEY_B64` mostrado a `app/licencia.py`, publique una nueva versión del instalador y reemita las licencias.
Las licencias firmadas con la llave anterior dejarán de ser válidas en la nueva versión.

## Alcance y límites
* Prueba gratuita: 15 días desde el primer uso (guardada con sello atado al equipo; detecta retroceso del reloj).
* Es un control de uso razonable **sin conexión**; no impide que alguien con conocimientos técnicos modifique el programa.
  Si necesita protección más fuerte (revocación en línea, límites por usuario) se requiere un servidor de licencias.
