# 1. ¿Qué es y para qué sirve?

SIIM 2026 se activa con una **licencia** que el proveedor emite para **cada computadora**. Para esto existen dos programas distintos:

| Programa | Quién lo usa | Qué hace |
|---|---|---|
| **SIIM 2026** (el sistema) | El municipio (cliente) | Muestra su **código de instalación** y recibe la licencia |
| **SIIM2026_Emisor_Licencias.exe** (el emisor) | **Sólo el proveedor** | Genera las licencias firmadas |

> **Regla de oro:** el emisor y la **clave privada** nunca se entregan a un cliente. Quien los tenga puede fabricar licencias sin límite. Al cliente sólo se le envía el archivo de licencia (`.siimlic`) o su texto.

El proceso es sin Internet: el cliente envía un código corto, el proveedor devuelve un archivo, y listo.

```
CLIENTE (SIIM 2026)                                       PROVEEDOR (Emisor)
1. Abre SIIM 2026 > Activación
   y ve su CODIGO DE INSTALACION   --- por correo/WhatsApp --->   2. Escribe el código en el Emisor
                                                                      y presiona "Emitir licencia"
4. Carga el archivo .siimlic       <--- por correo/WhatsApp ----   3. Envía el archivo .siimlic
5. SIIM 2026 queda LICENCIADO
```

# 2. Preparación del proveedor (una sola vez)

## 2.1 Obtener el emisor

Descargue **SIIM2026_Emisor_Licencias.exe** de la página de *Releases* del proyecto (etiqueta `siim2026-ultima-version`). Es un único archivo: cópielo, por ejemplo, a `C:\Proveedor\Licencias\`. Haga doble clic para abrirlo (si Windows avisa «Windows protegió su PC», use *Más información ▸ Ejecutar de todas formas*).

## 2.2 Cargar la clave de firma

La primera vez el emisor abre en la pestaña **4. Clave de firma** con el aviso «No hay clave cargada».

![Emisor sin clave cargada](img/emisor_sin_clave.png){w=140}

1. Presione **Importar clave privada…** y elija el archivo **`CLAVE_PRIVADA_SIIM_NO_COMPARTIR.pem`** que le entregó el desarrollador del sistema.
2. Debe aparecer **«✔ Corresponde a la clave pública incluida en SIIM 2026: las licencias serán aceptadas»**.
3. Presione **Guardar copia de seguridad…** y guarde una copia en un **USB** y en otro lugar seguro (por ejemplo, correo cifrado). Si pierde la clave no podrá emitir licencias.

![Clave cargada y verificada](img/emisor_clave.png){w=140}

> Si aparece **«✖ NO corresponde a la clave pública de SIIM 2026»**, está usando una clave equivocada. Desde la versión 1.1.0 el emisor **se niega a emitir** con una clave equivocada (para no entregar licencias que el sistema rechazaría) y **busca automáticamente** el archivo `CLAVE_PRIVADA_SIIM_NO_COMPARTIR.pem` en su carpeta, Descargas, Escritorio y Documentos: si lo encuentra, lo importa solo. También puede usar el botón **Buscar clave automáticamente**.

![Aviso de clave que no coincide](img/emisor_clave_incorrecta.png){w=120}

# 3. Emitir una licencia

1. El cliente abre SIIM 2026. En la pantalla de **Activación** ve su *código de instalación* (por ejemplo `21D9-8F59-6D4F-2152`) y presiona **Copiar código**. Se lo envía a usted por correo o WhatsApp.
2. En el emisor, pestaña **1. Emitir licencia**:
   - **Código de instalación**: péguelo exactamente (formato `XXXX-XXXX-XXXX-XXXX`; el emisor rechaza códigos mal escritos).
   - **Cliente / municipio**: nombre del GAM.
   - **Vigencia**: *Por días* (p. ej. 365), *Hasta una fecha* o *Perpetua*.
   - **Licencia institucional**: sólo si el contrato permite usar la misma licencia en cualquier equipo.
3. Presione **Emitir licencia**.

![Emitir licencia](img/emisor_emitir.png){w=140}

4. Aparece el texto de la licencia y se crea el archivo `licencia_<cliente>_<código>.siimlic`. Use **Abrir carpeta del archivo .siimlic** o **Guardar copia en…** y envíe el archivo al cliente. También puede usar **Copiar texto de la licencia** y pegarlo en un mensaje.

![Licencia emitida](img/emisor_emitida.png){w=140}

# 4. Activar en la computadora del cliente

1. En SIIM 2026, pantalla **Activación** (aparece al iniciar; también en *Utilitarios ▸ Licencia / activación*).
2. Presione **Cargar archivo…** y elija el `.siimlic` recibido (o pegue el texto en el recuadro *Licencia*).
3. Presione **Activar**. El sistema responde **«Licenciado a … (vence …)»**.

![Pantalla de activación de SIIM 2026](img/activacion.png){w=140}

Para comprobar el estado en cualquier momento: *Utilitarios ▸ Licencia / activación*, o la barra inferior de la ventana principal.

# 5. Varias computadoras

- **Una licencia por computadora**: cada PC tiene un código distinto. Pida el código de cada una y emita una licencia para cada código (puede usar el mismo nombre de cliente).
- Una licencia **no funciona** en otra PC: SIIM 2026 responde «La licencia fue emitida para otro equipo».
- **Cambio de computadora**: el cliente instala SIIM 2026 en la PC nueva, restaura su respaldo de datos y envía el nuevo código; usted emite una licencia nueva.
- **Renovación**: emita otra licencia con el mismo código y nueva vigencia; el cliente la carga igual que la primera vez (reemplaza a la anterior).

# 6. Historial y verificación

- La pestaña **2. Historial** muestra todas las licencias emitidas (fecha, cliente, código, vencimiento y archivo). Doble clic abre la carpeta. El registro se guarda en `%APPDATA%\SIIM_Licencias\registro.csv`; respáldelo.

![Historial de licencias](img/emisor_historial.png){w=140}

- La pestaña **3. Verificar** permite elegir un `.siimlic` y comprobar que fue firmado con su clave y ver sus datos (cliente, equipo, vencimiento).

# 7. Seguridad de las licencias

| Característica | Cómo funciona |
|---|---|
| Firma digital Ed25519 | Si se cambia un solo carácter de la licencia, queda **inválida** |
| Atada al equipo | El código de instalación sale de la identidad de Windows de esa PC |
| Sin Internet | El sistema sólo contiene la clave **pública**; la privada vive únicamente en el emisor |
| Periodo de prueba | 30 días sin licencia; al vencer, el sistema pide activar |
| Reloj retrasado | Si alguien atrasa la fecha de Windows para alargar la licencia, el sistema lo detecta y pide corregirla |
| Licencia vencida | El sistema avisa y pide la renovación |

**Límites:** esta protección frena la copia y el uso no autorizado normales; no es infalible frente a un experto que modifique el programa. Complemente con contrato de uso y soporte.

# 8. Solución de problemas

| Problema | Causa | Solución |
|---|---|---|
| El emisor dice «Código de instalación inválido» | Código mal copiado (faltan o sobran caracteres, letras fuera de A‑F) | Pida al cliente que use **Copiar código** y lo pegue |
| SIIM responde «La licencia no es válida o fue alterada» | Texto cortado o editado; o se emitió con otra clave | Reenvíe el archivo `.siimlic` sin abrirlo con el Bloc de notas; verifique la clave (pestaña 4) |
| SIIM responde «emitida para otro equipo» | El código era de otra PC | Pida el código de **esa** PC y emita de nuevo |
| «Esta compilación no tiene clave pública de licencias» | Instalador antiguo (1.0.1 o anterior) sin clave | Instale la versión más reciente del Release (1.1.0 o posterior) |
| El emisor muestra «NO corresponde a la clave pública de SIIM 2026» (huella distinta) | Se está usando una clave que no es la de SIIM 2026 (por ejemplo una generada con «Generar clave NUEVA») | Pestaña 4: **Buscar clave automáticamente** o **Importar clave privada…** con `CLAVE_PRIVADA_SIIM_NO_COMPARTIR.pem`. La huella correcta de SIIM 2026 es **3202-5F2D-8300-8AC9** |
| El emisor dice «NO corresponde…» aunque la huella sea 3202-5F2D-8300-8AC9 | Emisor 1.1.0: comparaba el archivo de clave por texto y Windows cambia los saltos de línea | Use el emisor 1.1.1 o posterior (compara la clave por su contenido) |
| SIIM responde «La licencia fue firmada con otra clave (huella …)» | La licencia se emitió con una clave distinta a la de la aplicación | Emita de nuevo con la clave correcta (huella 3202-5F2D-8300-8AC9) |
| Perdió la clave privada | — | Restaure su copia de seguridad. Si no existe: genere una clave nueva y solicite al desarrollador recompilar SIIM 2026 con la nueva clave pública; los clientes deberán reinstalar |
| Windows bloquea el emisor | Programa sin firma digital | *Más información ▸ Ejecutar de todas formas* |

# 9. Uso desde la línea de comandos (opcional)

Para quien prefiera Python, existe `tools/licencias.py`: `emitir --codigo <código> --cliente "<cliente>" --dias 365`. El emisor gráfico es la forma recomendada.
