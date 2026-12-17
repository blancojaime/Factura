# SPEC-AF Inventario — Manual de instalación y guía de pruebas

Versión del manual: 1.0 · Aplicación: `spec_af_inventario` 1.0.0

Este manual explica, paso a paso, cómo (A) preparar la computadora, (B) obtener el código,
(C) instalar la aplicación en un celular o emulador y (D) ejecutar una batería de pruebas
con resultados esperados. Al final hay una lista de problemas frecuentes y un checklist de aceptación.

> **Resumen en 8 comandos** (si ya tiene Flutter y Android configurados):
> ```bash
> git clone https://github.com/blancojaime/Factura.git
> cd Factura
> git checkout claude/gifted-archimedes-4rkerx
> cd spec_af_inventario
> flutter pub get
> flutter test
> flutter run            # con un celular conectado o un emulador abierto
> flutter build apk --release
> ```

---

## Índice

1. [Requisitos](#1-requisitos)
2. [Instalar Flutter y Android (Windows)](#2-instalar-flutter-y-android-windows)
3. [Variantes para macOS y Linux](#3-variantes-para-macos-y-linux)
4. [Obtener el código](#4-obtener-el-código)
5. [Verificar el proyecto (pruebas automáticas)](#5-verificar-el-proyecto-pruebas-automáticas)
6. [Ejecutar en un emulador](#6-ejecutar-en-un-emulador)
7. [Ejecutar en un celular real](#7-ejecutar-en-un-celular-real)
8. [Generar el APK e instalarlo en otros celulares](#8-generar-el-apk-e-instalarlo-en-otros-celulares)
9. [iPhone / iOS](#9-iphone--ios)
10. [Guía de pruebas funcionales paso a paso](#10-guía-de-pruebas-funcionales-paso-a-paso)
11. [Prueba sin conexión (modo campo)](#11-prueba-sin-conexión-modo-campo)
12. [Problemas frecuentes](#12-problemas-frecuentes)
13. [Checklist de aceptación](#13-checklist-de-aceptación)
14. [Anexo: estructura del código y datos de ejemplo](#14-anexo)

---

## 1. Requisitos

| Elemento | Mínimo recomendado |
|---|---|
| Computadora | Windows 10/11 (64 bits), macOS o Linux; 8 GB de RAM; 15 GB libres en disco |
| Flutter SDK | **3.24 o superior** (incluye Dart 3.5+) |
| Android | Android Studio con *Android SDK 34 o superior* (con Flutter muy reciente, el que pida `flutter doctor`, p. ej. 36) y *Command-line Tools* |
| Celular de prueba | Android 7.0 (API 24) o superior, con cámara y GPS |
| Internet | **Solo para instalar** (descargas). La app funciona sin internet |
| Para iPhone | Una Mac con Xcode 15+ y cuenta de desarrollador (ver sección 9) |

Archivos de ayuda incluidos en el proyecto, carpeta `docs/ejemplos/`:

- `plan_de_cuentas_ejemplo.xlsx` (7 cuentas)
- `auxiliares_ejemplo.xlsx` (20 auxiliares)

Cópielos al celular (por cable, WhatsApp, Drive o Bluetooth) para la prueba de importación.

---

## 2. Instalar Flutter y Android (Windows)

### 2.1 Instalar Git
1. Descargue Git desde <https://git-scm.com/download/win> e instálelo con las opciones por defecto.
2. Compruebe en *PowerShell*: `git --version`.

### 2.2 Instalar Flutter
1. Descargue el SDK estable desde <https://docs.flutter.dev/get-started/install/windows>.
2. Descomprima en una ruta **sin espacios ni tildes**, por ejemplo `C:\src\flutter`
   (no use `C:\Program Files`).
3. Agregue `C:\src\flutter\bin` a la variable de entorno **Path**:
   *Inicio → "Editar las variables de entorno del sistema" → Variables de entorno →
   Path (usuario) → Nuevo → `C:\src\flutter\bin` → Aceptar*.
4. Cierre y abra de nuevo PowerShell y ejecute:
   ```powershell
   flutter --version
   ```
   Debe mostrar la versión (3.24 o superior).

### 2.3 Instalar Android Studio y el SDK de Android
1. Descargue Android Studio: <https://developer.android.com/studio> e instálelo.
2. Ábralo una vez y complete el asistente inicial (*Standard*), que descarga el SDK.
3. Menú **More Actions → SDK Manager** (o *Settings → Languages & Frameworks → Android SDK*):
   - Pestaña **SDK Platforms**: marque *Android 14 (API 34)* o superior (y la versión que `flutter doctor`/Gradle le pida, si es más nueva).
   - Pestaña **SDK Tools**: marque **Android SDK Command-line Tools (latest)**,
     *Android SDK Build-Tools* y *Android Emulator*. Pulse **Apply**.
4. Acepte las licencias en PowerShell:
   ```powershell
   flutter doctor --android-licenses
   ```
   Escriba `y` a todo.

### 2.4 Verificar la instalación
```powershell
flutter doctor
```
Debe aparecer ✔ en **Flutter**, **Android toolchain** y **Android Studio**.
(Chrome, Visual Studio y Xcode pueden aparecer con ✘: **no son necesarios** para Android).
Si hay un ✘ en Android toolchain, copie el mensaje y revise la sección 12.

---

## 3. Variantes para macOS y Linux

**macOS**
```bash
brew install --cask flutter        # o descargue el SDK manualmente
brew install git
```
Instale Android Studio igual que en 2.3. Para iPhone ver sección 9.

**Linux (Ubuntu/Debian)**
```bash
sudo apt update && sudo apt install -y git curl unzip xz-utils zip libglu1-mesa
# Descargue Flutter desde docs.flutter.dev, extraiga en ~/development/flutter y:
echo 'export PATH="$HOME/development/flutter/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
flutter doctor --android-licenses
```

---

## 4. Obtener el código

```bash
git clone https://github.com/blancojaime/Factura.git
cd Factura
git checkout claude/gifted-archimedes-4rkerx
cd spec_af_inventario
flutter pub get
```

`flutter pub get` descarga las librerías (necesita internet esta única vez). Debe terminar con
`Got dependencies!` (o un aviso de "packages have newer versions", que es normal).

> Si GitHub pide usuario y contraseña, use su usuario y un *Personal Access Token*
> (GitHub → Settings → Developer settings → Tokens) o inicie sesión con *GitHub Desktop*.

---

## 5. Verificar el proyecto (pruebas automáticas)

Desde la carpeta `spec_af_inventario`:

```bash
flutter analyze
flutter test
```

Resultado esperado:

```
No issues found!
...
All tests passed!        (13 pruebas)
```

Qué comprueban estas 13 pruebas:

| Archivo | Verifica |
|---|---|
| `codificacion_test.dart` | La suma 3+2+2+3+5 = 15; rechaza configuraciones > 15; genera `105020100400001`; rechaza segmentos no numéricos o demasiado largos; rechaza correlativo > 99999 |
| `repository_test.dart` | Correlativo reiniciado en 1 por combinación; lotes consecutivos; combinación inválida revierte; lote que desborda se revierte completo; bloqueo de borrado con activos; config inválida |
| `excel_test.dart` | Importa cuentas/auxiliares, rellena con ceros y exporta las 5 hojas |
| `ejemplos_test.dart` | Los Excel de `docs/ejemplos/` se importan sin errores (7 cuentas, 20 auxiliares) |

Si alguna falla, no continúe: anote el mensaje y vea la sección 12.

---

## 6. Ejecutar en un emulador

1. En Android Studio: **More Actions → Virtual Device Manager → Create Device**.
2. Elija *Pixel 6* (o similar) → imagen de sistema **API 34** (descárguela con el icono ↓) → Finish.
3. Pulse ▶ para arrancar el emulador.
4. En la terminal (carpeta `spec_af_inventario`):
   ```bash
   flutter devices          # debe listar "sdk gphone..." (emulator)
   flutter run
   ```
   La primera compilación tarda entre 3 y 10 minutos.

**Cámara en el emulador:** *Extended controls (⋯) → Camera* permite usar una escena virtual
o la *webcam* de la PC. Para elegir fotos de la galería, arrastre imágenes `.jpg` a la ventana del emulador.

**GPS en el emulador:** *Extended controls (⋯) → Location* → escriba latitud/longitud
(ej. `-17.783300`, `-63.182100`) → **Set Location**. Luego, en la app, el botón GPS devolverá ese valor.

**Teclas útiles durante `flutter run`:** `r` recarga en caliente · `R` reinicia · `q` sale.

---

## 7. Ejecutar en un celular real

1. En el celular: *Ajustes → Acerca del teléfono → pulse 7 veces "Número de compilación"*
   (activa **Opciones de desarrollador**).
2. *Ajustes → Opciones de desarrollador → activar **Depuración USB***.
3. Conecte el cable USB; en el celular acepte *"¿Permitir depuración USB?"*.
4. En la PC:
   ```bash
   flutter devices          # debe aparecer su modelo
   flutter run
   ```
5. La app se instala y se abre sola. Acepte los permisos de **Cámara** y **Ubicación**
   cuando se soliciten (la ubicación, con "Mientras se usa la app").

> En Windows, si el celular no aparece, instale el *OEM USB Driver* de su marca
> (Samsung, Xiaomi, etc.) o el *Google USB Driver* desde el SDK Manager.

---

## 8. Generar el APK e instalarlo en otros celulares

```bash
flutter build apk --release
```
El archivo queda en:

```
spec_af_inventario/build/app/outputs/flutter-apk/app-release.apk
```

Para instalarlo en otros celulares:
1. Copie `app-release.apk` al celular (cable, Bluetooth, WhatsApp "documento", Drive).
2. Ábralo desde el administrador de archivos.
3. Android pedirá **permitir instalar apps de orígenes desconocidos** para esa aplicación
   (navegador/archivos): acéptelo.
4. Pulse **Instalar** y luego **Abrir**.

APK por arquitectura (más liviano, ~20 MB en vez de ~50 MB):
```bash
flutter build apk --release --split-per-abi
```
Use `app-arm64-v8a-release.apk` para casi todos los celulares actuales.

> **Nota sobre firma:** por defecto el APK *release* se firma con la clave de depuración,
> válida para pruebas y distribución interna. Para publicar en Google Play deberá crear
> una clave propia (<https://docs.flutter.dev/deployment/android#sign-the-app>).

Si el celular ya tenía una versión instalada firmada distinto, desinstálela primero
(**atención:** desinstalar borra los datos de la app; haga antes un respaldo, sección 10.9).

---

## 9. iPhone / iOS

Solo es posible compilar desde una **Mac** con Xcode:

```bash
cd spec_af_inventario
flutter pub get
cd ios && pod install && cd ..
open ios/Runner.xcworkspace        # en Xcode: Runner → Signing & Capabilities → elija su Team
flutter run                        # con el iPhone conectado y confiado
```
Las descripciones de permisos (cámara, galería, GPS) ya están en `ios/Runner/Info.plist`.
Con una cuenta gratuita de Apple, la app instalada caduca a los 7 días.

---

## 10. Guía de pruebas funcionales paso a paso

Convenciones: **[Acción]** lo que usted hace · **[Esperado]** lo que debe ocurrir.
Registre cada resultado en la tabla de la sección 13. Ejecute las pruebas **en orden**
(cada una usa datos de las anteriores). Parta de la app recién instalada (sin datos).

### 10.0 Pantalla de inicio

- **[Acción]** Abra la app.
- **[Esperado]** Título *SPEC-AF Inventario*; tarjeta con contadores en 0 (Activos, Edificios,
  Ambientes, Cuentas, Valor total); 5 botones: *Activos fijos, Edificios y ambientes,
  Catálogo contable, Exportar / Respaldo, Codificación*; leyenda "Funciona 100 % sin conexión".

### 10.1 Configuración de codificación (PRUEBA CLAVE de los 15 dígitos)

1. **[Acción]** Entre a **Codificación**.
2. **[Esperado]** Valores 3 · 2 · 2 · 3 · 5, `Total: 15 / 15 dígitos`, ejemplo `001010100100001` (15 caracteres).
3. **[Acción]** Pulse **+** en *Correlativo* (pasa a 6).
4. **[Esperado]** `Total: 16 / 15`, mensaje de error en rojo, el botón **Guardar queda desactivado**.
5. **[Acción]** Pulse **−** en *Correlativo* (vuelve a 5) → **Guardar**.
6. **[Esperado]** Aviso "Configuración guardada".

### 10.2 Crear un edificio

1. **[Acción]** *Edificios y ambientes → botón Edificio*.
2. **[Esperado]** El código aparece sugerido: `001`.
3. **[Acción]** Complete: Descripción `ALCALDÍA MUNICIPAL`; Sector `EJECUTIVO MUNICIPAL`;
   Dirección `Plaza Principal s/n`; Responsable `Juan Pérez`; Cargo `Alcalde`.
4. **[Acción]** Pulse el icono 📍 de **Ubicación GPS** (acepte el permiso).
   - Celular real: espere hasta 40 s a cielo abierto.
   - Emulador: antes fije la ubicación (sección 6).
5. **[Esperado]** Se rellena `lat,lng` con 6 decimales, p. ej. `-17.783300,-63.182100`.
6. **[Acción]** Toque **Foto edificio** → *Tomar foto* y haga una foto; haga lo mismo con **Foto acta**.
7. **[Esperado]** Aparecen las miniaturas.
8. **[Acción]** **Guardar**.
9. **[Esperado]** Regresa a la lista con `001 · ALCALDÍA MUNICIPAL`, "EJECUTIVO MUNICIPAL · 0 ambientes · 0 activos".

**Pruebas negativas**
- Guardar con Descripción vacía → "Campo obligatorio".
- Código `ABC` → "Solo dígitos".
- Crear otro edificio con código `001` → mensaje "Ya existe un registro con ese código".
- Crear edificio con código `1234` → error "excede los 3 dígitos configurados".

### 10.3 Crear ambientes

1. **[Acción]** Toque el edificio `001` → botón **Ambiente**.
2. **[Esperado]** Código sugerido `01`.
3. **[Acción]** Descripción `DESPACHO DEL ALCALDE` → Guardar.
4. **[Acción]** Otro ambiente: sugerido `02`, descripción `SECRETARÍA` → Guardar.
5. **[Acción]** Otro: `03` `ALMACÉN`.
6. **[Esperado]** Tres ambientes, cada uno con "0 activos".
7. **Negativa:** intente crear otro con código `01` → "Ya existe…".

### 10.4 Importar el catálogo contable desde Excel

1. **[Acción]** Copie `plan_de_cuentas_ejemplo.xlsx` y `auxiliares_ejemplo.xlsx` al celular
   (carpeta *Descargas*).
2. **[Acción]** *Catálogo contable → icono ⬆ → "Importar Plan de Cuentas (.xlsx)"* → elija el archivo.
3. **[Esperado]** Diálogo: `Cuentas: 7 nuevos, 0 actualizados.` Aparecen 7 filas (códigos `01` a `07`).
4. **[Acción]** ⬆ → "Importar Auxiliares (.xlsx)" → elija `auxiliares_ejemplo.xlsx`.
5. **[Esperado]** `Auxiliares: 20 nuevos, 0 actualizados.`
6. **[Acción]** Despliegue la cuenta `01` (MUEBLES Y ENSERES DE OFICINA).
7. **[Esperado]** Auxiliares `001 · ESCRITORIOS`, `002`, `003`, `004 · SILLAS`, `005` (códigos con 3 dígitos).
8. **[Acción]** Repita la importación del plan de cuentas.
9. **[Esperado]** `Cuentas: 0 nuevos, 7 actualizados.` (no duplica).
10. **Importar antes que cuentas:** en una instalación nueva, importar primero *Auxiliares*
    muestra errores "la cuenta XX no existe (importe primero el Plan de Cuentas)".
11. **Alta manual:** botón **Cuenta** → código `08`, descripción `HERRAMIENTAS` → Guardar;
    despliegue y use **Auxiliar** para agregar `001 · MARTILLOS`.

> **Formato de los Excel propios:** primera fila con encabezados.
> Cuentas: `cod_cta, partida, descripcion_partida, cuenta, descripcion_cuenta`.
> Auxiliares: `cod_cta, cod_aux, des_auxiliar`. Los códigos pueden ser `1` o `01`; la app los rellena con ceros.

### 10.5 Registrar el primer activo y verificar el código de 15 dígitos

1. **[Acción]** *Activos fijos → botón Activo*.
2. **[Acción]** Seleccione: Edificio `001`, Ambiente `01`, Cuenta `01`, Auxiliar `004 · SILLAS`.
3. **[Esperado]** Banner superior: **`Código: 001010100400001  (15/15)`**.
4. **[Acción]** Descripción `SILLA EJECUTIVA GIRATORIA`; Cantidad `1`; Estado `BUENO`;
   Material `CUERO`; Marca `ERGOMAX`; Serie `SN-0001`; Alto `1.1`, Ancho `0.6`, Largo `0.6`;
   Costo unitario `850`; deje Donación apagado.
5. **[Esperado]** Responsable y cargo se precargan con los del edificio (Juan Pérez / Alcalde).
6. **[Acción]** Agregue **Foto 1**, **Foto 2** y **Serie / placa** con la cámara.
7. **[Acción]** **Guardar**.
8. **[Esperado]** Aviso `Guardado: 001010100400001`; el activo aparece en la lista con su miniatura.

### 10.6 Reinicio del correlativo por combinación (REGLA CENTRAL)

Registre los activos indicados y compare con la columna *Código esperado*:

| # | Edificio | Ambiente | Cuenta | Auxiliar | Descripción | Código esperado |
|---|---|---|---|---|---|---|
| 1 | 001 | 01 | 01 | 004 SILLAS | Silla (ya creada en 10.5) | `001010100400001` |
| 2 | 001 | 01 | 01 | 004 SILLAS | Silla visita | `001010100400002` |
| 3 | 001 | **02** | 01 | 004 SILLAS | Silla secretaria | `001020100400001` ← reinicia en 1 |
| 4 | 001 | 01 | **03** | 002 LAPTOPS | Laptop | `001010300200001` ← reinicia en 1 |
| 5 | 001 | 01 | 01 | **001** ESCRITORIOS | Escritorio | `001010100100001` ← reinicia en 1 |
| 6 | 001 | 01 | 01 | 004 SILLAS | Silla (otra) | `001010100400003` ← continúa |

**[Esperado]** Todos los códigos tienen exactamente 15 caracteres y no se repite ninguno.
Mientras elige la combinación, el banner muestra el código que se asignará.

### 10.7 Alta en lote y duplicado

**Lote al crear**
1. **[Acción]** Nuevo activo: 001 · 02 · 01 · 004, descripción `SILLA DE VISITA`, Estado `REGULAR`.
2. En la parte inferior use **+** de *Crear en lote* hasta `5` → el botón dice **Guardar 5 activos**.
3. **[Esperado]** Aviso `Guardados 5: 001020100400002 … 001020100400006`.

**Duplicar un activo existente**
1. **[Acción]** Abra un activo → icono **⧉ Duplicar en lote** → `3` → Duplicar.
2. **[Esperado]** Se crean 3 activos consecutivos con la misma ficha y fotos, **sin serie ni código anterior**.

**Límite de correlativo (opcional, avanzado)**
1. En *Codificación* ponga Correlativo = 1 (total 11) y Guardar.
2. Cree un lote de 10 activos de una combinación nueva.
3. **[Esperado]** Error "El correlativo 10 excede el máximo (9)…" y **no se crea ninguno** (todo o nada).
4. Restablezca Correlativo = 5.

### 10.8 Ficha, QR, búsqueda y edición

1. **[Acción]** Toque un activo de la lista.
2. **[Esperado]** Ficha con **código QR** grande, el código en tipografía monoespaciada, fotos,
   y todos los datos. Escanee el QR con otro celular (lector de QR): debe leer los mismos 15 dígitos.
3. **[Acción]** Icono ✏️ Editar → cambie Estado a `MALO` y Observación `Pata dañada` → Guardar.
4. **[Esperado]** Cambios reflejados. En edición los selectores Edificio/Ambiente/Cuenta/Auxiliar
   están **bloqueados** y el código **no cambia**.
5. **[Acción]** En la lista escriba `ERGOMAX` o `SN-0001` o `0010101` en la búsqueda.
6. **[Esperado]** Filtra por marca, serie o fragmento de código.
7. **[Acción]** Filtre por Edificio `001` y Ambiente `02`.
8. **[Esperado]** Solo activos de ese ambiente.

### 10.9 Eliminaciones y protecciones

| Acción | Resultado esperado |
|---|---|
| Eliminar un ambiente con activos | Bloqueado: "Este ambiente tiene activos…" |
| Eliminar un edificio con activos | Bloqueado: "Este edificio tiene activos registrados…" |
| Eliminar una cuenta usada por activos | Error "hay registros relacionados" (no se borra) |
| Eliminar un activo (ficha → 🗑) | Pide confirmación; desaparece de la lista; se borran sus fotos solo si ningún otro activo las usa |
| Eliminar un ambiente **sin** activos (ej. `03 ALMACÉN`) | Se elimina |

### 10.10 Exportar a Excel y ZIP

1. **[Acción]** *Exportar / Respaldo → Exportar Excel*.
2. **[Esperado]** Se abre la hoja de compartir de Android. Envíese el archivo por WhatsApp/correo
   o guárdelo en *Drive/Archivos*. Nombre: `SPEC-AF_inventario_AAAAMMDD_HHMM.xlsx`.
3. **[Acción]** Ábralo en Excel/LibreOffice. Verifique:
   - Hojas: **AUXILIAR, EDIFICIOS, AMBIENTES, CUENTAS, AUX_CTA**.
   - Hoja AUXILIAR: una fila por activo; columna `CODIGO_AF` de 15 caracteres
     (si Excel muestra `1,01E+14`, formatee la columna como *Texto*; el contenido es texto).
   - `COSTO_TOTAL` = cantidad × costo unitario.
   - `DONACION` = SI/NO.
4. **[Acción]** *Exportar ZIP (Excel + fotos)*.
5. **[Esperado]** Un `.zip` con `inventario.xlsx` y la carpeta `fotos/`. Descomprímalo en la PC y
   confirme que los nombres de foto de las columnas FOTO_1… existen en `fotos/`.
6. **Verificación de compresión:** abra una foto de `fotos/`: el lado mayor debe ser **≤ 1200 px**
   y pesar típicamente 100–400 KB.

### 10.11 Respaldo y restauración

1. **[Acción]** *Crear respaldo* → guárdelo (ej. en Drive o envíelo a otro teléfono).
2. **[Acción]** Elimine un activo y un ambiente vacío (para notar la diferencia).
3. **[Acción]** *Restaurar respaldo* → confirme → elija el `.zip` del respaldo.
4. **[Esperado]** "Respaldo restaurado correctamente"; el activo y el ambiente eliminados **reaparecen**,
   con sus fotos. Cierre y vuelva a abrir la app para confirmar que los datos persisten.
5. **Prueba de migración entre teléfonos:** instale el APK en otro celular, restaure el mismo
   `.zip` y verifique que ve los mismos activos y fotos.

### 10.12 Rendimiento (opcional)

Cree un lote de 200 activos (límite del selector) en una combinación; repita 5 veces
(≈1000 activos). **[Esperado]** La lista abre en pocos segundos; la búsqueda responde con fluidez;
el Excel se exporta sin cerrarse la app.

---

## 11. Prueba sin conexión (modo campo)

1. Con la app instalada, active el **Modo avión** y **desactive Wi‑Fi y datos móviles**.
   Deje solo el **GPS/Ubicación** activado (el GPS funciona sin internet).
2. Repita las pruebas 10.2 (con GPS), 10.5, 10.6 y 10.7.
3. **[Esperado]** Todo funciona igual: no hay mensajes de red, la cámara y el GPS responden,
   los códigos se generan, los datos persisten al cerrar y reabrir la app.
4. El GPS en frío puede demorar 30–60 s a cielo abierto la primera vez; si da *timeout*,
   salga de edificios/techos e inténtelo de nuevo.
5. Al volver a tener conexión, comparta el ZIP/Excel y el respaldo (sección 10.10 y 10.11).

---

## 12. Problemas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| `flutter` no se reconoce | Path sin configurar | Revise 2.2 y reinicie la terminal |
| `flutter doctor`: *Android toolchain ✘ cmdline-tools missing* | Faltan herramientas | SDK Manager → SDK Tools → *Command-line Tools* |
| `Android license status unknown` | Licencias sin aceptar | `flutter doctor --android-licenses` |
| `flutter devices` no lista el celular | Depuración USB apagada o falta driver | Revise sección 7; pruebe otro cable (que transmita datos) |
| Error de Gradle *"Could not resolve…"* durante la primera compilación | Sin internet o proxy | Conéctese; reintente `flutter run`. Si persiste: `flutter clean && flutter pub get` |
| `Version solving failed` en `pub get` | Flutter demasiado antiguo | `flutter upgrade` (necesita 3.24+) |
| *Execution failed … compileSdk* | SDK 34 no instalado | Instálelo en SDK Manager |
| La cámara no abre en el emulador | Cámara virtual desactivada | AVD → Edit → Show Advanced → Camera: *Emulated/Webcam* |
| El botón GPS dice "GPS desactivado" | Ubicación del teléfono apagada | Ajustes → Ubicación → activar |
| "Permiso de ubicación denegado" | Se negó el permiso | Ajustes → Apps → SPEC-AF → Permisos → Ubicación → *Permitir* |
| GPS agota el tiempo | Sin vista al cielo / primera lectura | Salir al exterior, esperar y reintentar |
| El selector de archivos no muestra el `.xlsx` | Archivo en carpeta no accesible | Cópielo a *Descargas*; verifique extensión `.xlsx` (no `.xls`) |
| Importación: "falta cod_cta o descripcion_cuenta" | Encabezados distintos | Use los nombres exactos de la sección 10.4 |
| Importación: "Código … excede los N dígitos" | Código más largo que lo configurado | Reduzca el código o amplíe la longitud en *Codificación* (antes de crear activos) |
| "El código … ya existe" al guardar | Dos códigos distintos que al rellenar con ceros coinciden (p. ej. cuentas `1` y `01`) | Use códigos únicos numéricamente |
| Excel muestra el código como `1,00101E+14` | Excel lo interpreta como número | Formato de columna → *Texto* (el dato exportado ya es texto) |
| Al instalar el APK: "App no instalada" | Versión previa con otra firma | Desinstale la anterior (haga respaldo antes) |
| Pantalla roja de error en `flutter run` | Falla no controlada | Copie el texto de la consola y repórtelo |

Comandos de limpieza útiles:
```bash
flutter clean
flutter pub get
flutter run -v        # salida detallada para diagnóstico
```

Ver los datos reales de la base (avanzado, emulador/celular con depuración):
```bash
adb shell run-as bo.spec.spec_af_inventario ls app_flutter
# archivo de base: spec_af.db  ·  fotos en la carpeta fotos/  (solo con builds de depuración)
```

---

## 13. Checklist de aceptación

Marque **OK / Falla** y anote observaciones.

| N.º | Prueba | Resultado esperado resumido | OK / Falla | Observaciones |
|---|---|---|---|---|
| 5 | `flutter analyze` y `flutter test` | 0 problemas; 13 pruebas OK | | |
| 10.0 | Pantalla de inicio | Contadores y 5 accesos | | |
| 10.1 | Configuración | Total 15/15; 16 bloquea Guardar | | |
| 10.2 | Edificio | Código `001`, GPS 6 decimales, fotos | | |
| 10.2 | Validaciones edificio | Duplicado, no numérico, > 3 dígitos | | |
| 10.3 | Ambientes | `01`, `02`, `03` correlativos | | |
| 10.4 | Importar cuentas | 7 nuevos; reimportar = 7 actualizados | | |
| 10.4 | Importar auxiliares | 20 nuevos | | |
| 10.5 | Primer activo | `001010100400001` (15/15) | | |
| 10.6 | Reinicio de correlativo | Los 6 códigos de la tabla | | |
| 10.7 | Lote y duplicado | Consecutivos; todo o nada | | |
| 10.8 | QR y edición | QR lee el código; código inmutable | | |
| 10.8 | Búsqueda y filtros | Por marca/serie/código/edificio/ambiente | | |
| 10.9 | Protecciones de borrado | Bloqueos correctos | | |
| 10.10 | Excel | 5 hojas, `CODIGO_AF` 15 chars | | |
| 10.10 | ZIP | `inventario.xlsx` + `fotos/` ≤ 1200 px | | |
| 10.11 | Respaldo/restauración | Datos y fotos recuperados | | |
| 11 | Modo avión | Todo funciona sin red | | |

Criterio de aceptación sugerido: **100 % de las pruebas de 10.5, 10.6, 10.10 y 11** en OK
(son las que garantizan el requisito de código ≤ 15 dígitos, reinicio y operación offline).

---

## 14. Anexo

### 14.1 Estructura del código
```
spec_af_inventario/
├─ lib/
│  ├─ main.dart
│  ├─ core/
│  │  ├─ db/            app_database.dart (esquema SQLite), repository.dart (consultas y transacciones)
│  │  ├─ utils/         codificacion.dart (regla de 15 dígitos), excel_service.dart,
│  │  │                 foto_service.dart, gps_service.dart, backup_service.dart
│  │  ├─ providers/     providers.dart (Riverpod)
│  │  └─ widgets/       comunes.dart (selector de fotos, avisos)
│  └─ features/         home · edificios · catalogo · activos · config · exportar
├─ test/                pruebas automáticas
├─ docs/
│  ├─ MANUAL_INSTALACION_Y_PRUEBAS.md   (este documento)
│  └─ ejemplos/         plan_de_cuentas_ejemplo.xlsx, auxiliares_ejemplo.xlsx
├─ android/  ios/       proyectos nativos (permisos ya configurados)
└─ pubspec.yaml
```

### 14.2 Regla de codificación (resumen)
```
CÓDIGO = EDIF(3) + AMB(2) + CTA(2) + AUX(3) + CORRELATIVO(5) = 15 caracteres
Ejemplo: 001 | 01 | 01 | 004 | 00001  →  001010100400001
```
El correlativo se obtiene dentro de una transacción SQLite con:
```sql
SELECT COALESCE(MAX(correlativo), 0) + 1 AS siguiente
FROM activos_fijos
WHERE id_edificio = ? AND id_ambiente = ? AND id_cta = ? AND id_aux_cta = ?;
```
por eso reinicia en 1 en cada combinación distinta.

### 14.3 Dónde se guardan los datos en el teléfono
Almacenamiento privado de la app (no visible para otras apps):
`spec_af.db` (base) y `fotos/` (imágenes comprimidas), dentro de la carpeta de documentos de la app. Desinstalar la app los elimina;
por eso se recomienda un **respaldo periódico** (sección 10.11) y un **ZIP al final de cada jornada de campo**.

### 14.4 Recomendaciones de operación en campo
- Cargue el catálogo contable y cree edificios/ambientes **antes** de salir a campo.
- Defina la codificación (*Codificación*) **antes** del primer activo.
- Cargue la batería y libere al menos 2 GB de almacenamiento.
- Al terminar cada jornada: *Exportar ZIP* + *Crear respaldo* y envíelos a otro dispositivo.
