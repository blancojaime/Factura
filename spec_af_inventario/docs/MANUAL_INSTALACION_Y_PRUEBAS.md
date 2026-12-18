---
title: "SPEC-AF Inventario — Manual de instalación y guía de pruebas"
subtitle: "Versión 2.0"
lang: es
---

Versión del manual: 2.0 · Aplicación: `spec_af_inventario` 2.0 (esquema de datos v2)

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

0. [Antes de empezar (glosario y consejos)](#0-antes-de-empezar-lea-esto-primero)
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

## 0. Antes de empezar (lea esto primero)

Este manual está escrito para una persona **que no sabe programar**. No necesita entender el código:
solo copiar y pegar comandos y comprobar lo que se ve en pantalla. Tiempo estimado la primera vez: **2 a 3 horas**
(la mayor parte es esperar descargas).

**Palabras que verá:**

| Palabra | Significado sencillo |
|---|---|
| **Terminal / consola** | Ventana negra donde se escriben comandos. En Windows: *Windows PowerShell* o *Símbolo del sistema* |
| **Comando** | Una línea de texto que se escribe en la terminal y se ejecuta con **Enter** |
| **Flutter** | El programa con el que se construye la aplicación del celular |
| **Android Studio** | Programa de Google que trae lo necesario para Android (SDK) y el emulador |
| **Visual Studio Code (VS Code)** | Editor gratuito donde se abre la carpeta del proyecto y se ejecutan los comandos con comodidad |
| **GitHub / repositorio** | Sitio de internet donde está guardado el código de la app |
| **APK** | El archivo instalador de la app para Android (como un `.exe` pero para celular) |
| **Emulador** | Un "celular virtual" dentro de la computadora, para probar sin celular real |

**Cómo copiar un comando:** pase el mouse sobre el cuadro gris del comando, copie el texto (Ctrl + C), vaya a la terminal,
pegue (Ctrl + V o clic derecho) y pulse **Enter**. Espere a que termine (vuelve a aparecer la línea con `>` esperando).

**Cómo abrir PowerShell como administrador (Windows):** clic en *Inicio*, escriba `PowerShell`, clic derecho en
*Windows PowerShell* → **Ejecutar como administrador** → *Sí*. (Un símbolo del sistema `cmd` también sirve para los comandos de Flutter.)

**Regla de oro:** si un mensaje dice `WARNING` (advertencia) **no es un error**; solo es un aviso. Un error dice
`error`, `Exception` o muestra una **✗** roja. Ante la duda, copie el mensaje completo y consúltelo en la sección 12.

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

| Archivo | Uso |
|---|---|
| `plan_de_cuentas_ejemplo.xlsx` | 7 cuentas contables (prueba 10.3) |
| `auxiliares_ejemplo.xlsx` | 20 auxiliares contables (prueba 10.3) |
| `logo_ejemplo.png` | Logo genérico para probar la carga del logo (prueba 10.1) |
| `foto_ejemplo_1.jpg` … `3.jpg` | Fotos de ejemplo para probar "elegir de la galería" |
| `etiquetas_ejemplo.pdf`, `reporte_asignacion_ejemplo.pdf`, `acta_visita_ejemplo.pdf` | Cómo deben verse los PDF generados |

Cópielos al celular (por cable, WhatsApp, Drive o Bluetooth).

> Para la metodología de campo (roles, fases, consolidación) vea el **Manual de usuario y metodología** (`MANUAL_DE_USUARIO_Y_METODOLOGIA`).

---

## 2. Instalar Flutter y Android (Windows)

> Orden recomendado: **2.1 Git → 2.2 Flutter → 2.3 Android Studio → 2.4 Licencias → 2.5 Verificar → 2.6 Visual Studio Code**.
> Haga cada paso completo antes de pasar al siguiente.

### 2.1 Instalar Git
Git es el programa que descarga el código desde GitHub.
1. Abra <https://git-scm.com/download/win> y descargue el instalador de **64-bit**.
2. Ejecútelo y pulse **Next** en todas las pantallas (opciones por defecto) hasta **Install** y **Finish**.
3. Abra una terminal **nueva** y escriba:
   ```powershell
   git --version
   ```
   **Esperado:** `git version 2.xx.x.windows.x`. Si dice "no se reconoce el comando", cierre y vuelva a abrir la terminal o reinicie la PC.

### 2.2 Instalar Flutter
1. Abra <https://docs.flutter.dev/get-started/install/windows> y descargue el **Flutter SDK** (archivo `.zip`).
2. Cree la carpeta `C:\src` (Explorador de archivos → *Disco local C:* → clic derecho → Nuevo → Carpeta → `src`).
3. Descomprima el `.zip` dentro de `C:\src`: debe quedar la carpeta **`C:\src\flutter`** y dentro de ella `bin`.
   (No use `C:\Program Files` ni rutas con espacios o tildes.)
4. Agregue Flutter al **Path** para que Windows lo encuentre:
   1. Clic en *Inicio*, escriba **variables de entorno** y abra *Editar las variables de entorno del sistema*.
   2. Botón **Variables de entorno…**.
   3. En el cuadro de arriba (*Variables de usuario*) seleccione **Path** → **Editar…** → **Nuevo** → escriba `C:\src\flutter\bin` → **Aceptar** en todas las ventanas.
5. **Cierre todas las terminales** y abra una nueva. Escriba:
   ```powershell
   flutter --version
   ```
   **Esperado:** aparece `Flutter 3.xx.x` (la primera vez tarda unos minutos porque descarga componentes). Debe ser 3.24 o superior.

### 2.3 Instalar Android Studio y el SDK de Android
1. Descargue Android Studio desde <https://developer.android.com/studio> (botón *Download Android Studio*), acepte los términos e instálelo con las opciones por defecto.
2. Ábralo por primera vez. En el asistente elija **Standard** → **Next** → **Finish** y espere a que descargue el SDK (varios minutos, necesita internet).
3. En la pantalla de bienvenida pulse **More Actions → SDK Manager**
   (si ya abrió un proyecto: menú *File → Settings → Languages & Frameworks → Android SDK*).
4. Pestaña **SDK Platforms**: marque **Android 14 (API 34)** o superior (si `flutter doctor` pide otra versión, instálela también).
5. Pestaña **SDK Tools**: marque
   - **Android SDK Command-line Tools (latest)**,
   - **Android SDK Build-Tools**,
   - **Android Emulator**,
   - **Android SDK Platform-Tools**.
6. Pulse **Apply** → **OK** y espere a que termine → **Finish**.

### 2.4 Aceptar las licencias de Android
1. Abra PowerShell **como administrador** (ver sección 0).
2. Escriba:
   ```powershell
   flutter doctor --android-licenses
   ```
3. **Qué verá en las versiones nuevas de Flutter (¡es normal!):**
   ```
   WARNING: The SDK Manager CLI tool (sdkmanager) is deprecated. Android CLI will be used instead.
   ...
   Warning: The --licenses option is no longer needed.
   ```
   Eso **no es un error**: son avisos informativos. Significa que Flutter ya no necesita este comando porque las licencias se
   aceptan de otra forma. No se muestra la lista de licencias ni se pregunta nada y vuelve el cursor `C:\Users\SU_USUARIO>`.
   **No tiene que hacer nada más con ese mensaje.**
4. Para estar seguro, pase al siguiente paso (2.5): `flutter doctor` le dirá si falta algo.
   - Si en 2.5 aparece **"Android license status unknown"** o **"Some Android licenses not accepted"**, acepte las licencias así:
     abra Android Studio → *SDK Manager → SDK Tools*, marque y aplique *Android SDK Command-line Tools*, y
     luego ejecute en PowerShell de administrador `flutter doctor --android-licenses` y escriba `y` + Enter a cada pregunta
     (si la herramienta antigua ya no existe, ejecute `flutter doctor -v` y siga la instrucción que muestre en la sección *Android toolchain*).

### 2.5 Verificar la instalación
```powershell
flutter doctor -v
```
Lea el resultado línea por línea. Cada línea empieza con un símbolo:

| Símbolo | Significado |
|---|---|
| **[√]** (verde) | Correcto |
| **[!]** (amarillo) | Aviso: revíselo; muchas veces es opcional |
| **[✗]** (rojo) | Falta algo importante |

**Esperado como mínimo:** **[√] Flutter**, **[√] Android toolchain**, **[√] Android Studio** y **[√] Connected device** o *Network resources*.
**[✗] Chrome**, **[✗] Visual Studio** (para Windows de escritorio) y *Xcode* **no son necesarios** para este proyecto.
Si **Android toolchain** tiene ✗ o !, lea el mensaje: normalmente indica "cmdline-tools component is missing" (repita 2.3 paso 5) o
"licenses not accepted" (vea 2.4 paso 4). Más soluciones en la sección 12.

### 2.6 Instalar Visual Studio Code (editor recomendado)
Con VS Code usted abrirá la carpeta del proyecto y ejecutará todos los comandos de los demás pasos desde una sola ventana.
1. Descargue desde <https://code.visualstudio.com/> (botón *Download for Windows*) e instálelo (marque *Agregar al PATH* y *Abrir con Code*).
2. Ábralo. A la izquierda pulse el icono de **Extensiones** (cuatro cuadritos) o `Ctrl + Shift + X`.
3. Busque **Flutter** → **Install** (instala también *Dart*). Cierre y vuelva a abrir VS Code.
4. Compruebe: `Ctrl + Shift + P`, escriba `Flutter: Run Flutter Doctor` y Enter; en la parte inferior aparece el mismo informe de 2.5.

> **Alternativa:** también puede usar **Android Studio** en lugar de VS Code. En ese caso en el paso 4.3 use *File → Open* y elija la carpeta
> `spec_af_inventario`, y la terminal está en la pestaña **Terminal** abajo. Instale en Android Studio el plugin *Flutter* en
> *Settings → Plugins → Marketplace → Flutter → Install*.

---

## 3. Variantes para macOS y Linux

**macOS**
```bash
brew install --cask flutter        # o descargue el SDK manualmente
brew install git
```
Instale Android Studio igual que en 2.3 y VS Code (<https://code.visualstudio.com>) igual que en 2.6. Para iPhone ver sección 9.

**Linux (Ubuntu/Debian)**
```bash
sudo apt update && sudo apt install -y git curl unzip xz-utils zip libglu1-mesa
# Descargue Flutter desde docs.flutter.dev, extraiga en ~/development/flutter y:
echo 'export PATH="$HOME/development/flutter/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
flutter doctor --android-licenses
```

---

## 4. Obtener el código

El código de la aplicación está en GitHub. Lo descargaremos a su computadora y lo abriremos en **Visual Studio Code**
(o Android Studio). Siga el orden.

### 4.1 Elegir dónde guardar el proyecto
1. Cree una carpeta sin espacios ni tildes, por ejemplo **`C:\proyectos`**.

### 4.2 Descargar el código (clonar)
**Opción A — desde VS Code (recomendada):**
1. Abra **Visual Studio Code**.
2. Abra la terminal integrada: menú **Terminal → Nueva terminal** (o `Ctrl + ñ`). Se abre una ventana en la parte de abajo.
3. Escriba, uno por uno, pulsando Enter después de cada línea:
   ```powershell
   cd C:\proyectos
   git clone https://github.com/blancojaime/Factura.git
   cd Factura
   git checkout claude/gifted-archimedes-4rkerx
   ```
   **Esperado:** `Cloning into 'Factura'...` y al final `Switched to a new branch 'claude/gifted-archimedes-4rkerx'` (o `branch ... set up to track`).
   La *rama* `claude/gifted-archimedes-4rkerx` es la versión actual con todas las mejoras.

**Opción B — sin comandos:** en <https://github.com/blancojaime/Factura> pulse el botón verde **Code → Download ZIP** (cambie antes la rama a
`claude/gifted-archimedes-4rkerx` con el menú *main/branch* de la página), descomprima en `C:\proyectos` y siga con 4.3.

> Si GitHub pide usuario y contraseña: el repositorio es privado. Inicie sesión con su cuenta de GitHub en la ventana que aparece, o use
> *GitHub Desktop*, o un *Personal Access Token* (GitHub → Settings → Developer settings → Personal access tokens) como contraseña.

### 4.3 Abrir la carpeta del proyecto en Visual Studio Code
1. En VS Code: menú **Archivo → Abrir carpeta…**
2. Elija `C:\proyectos\Factura\spec_af_inventario` (la carpeta que contiene `pubspec.yaml`) → **Seleccionar carpeta**.
3. Si pregunta *"¿Confía en los autores?"* pulse **Sí, confío**.
4. A la izquierda verá los archivos (`lib`, `test`, `docs`, `pubspec.yaml`…). Abajo a la derecha puede aparecer *"Get packages"*: pulse **Get Packages**.

   > **Dónde está el manual y los ejemplos:** en el panel izquierdo, carpeta **`docs`**
   > (manuales) y **`docs/ejemplos`** (Excel, logo y fotos de prueba).

### 4.4 Abrir la terminal en esa carpeta y descargar las librerías
1. Menú **Terminal → Nueva terminal**. La línea debe terminar en `...\Factura\spec_af_inventario>`. Si no, escriba `cd C:\proyectos\Factura\spec_af_inventario`.
2. Ejecute:
   ```powershell
   flutter pub get
   ```
   **Esperado:** termina con `Got dependencies!` (puede aparecer *"N packages have newer versions available"*: es normal).
   Necesita internet solo esta vez.

> **A partir de aquí**, todos los comandos `flutter ...` de este manual se escriben **en esta terminal de VS Code** (carpeta `spec_af_inventario`).

### 4.5 Si usa Android Studio en vez de VS Code
1. Abra Android Studio → **Open** → elija la carpeta `spec_af_inventario` → OK.
2. Si pide instalar *Flutter/Dart plugin*, acéptelo y reinicie.
3. Abajo, pestaña **Terminal**; ejecute `flutter pub get`.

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
All tests passed!        (21 pruebas; las 9 de "capturas" se omiten salvo que se pida)
```

Qué comprueban estas pruebas:

| Archivo | Verifica |
|---|---|
| `codificacion_test.dart` | La suma 3+2+2+3+5 = 15; rechaza configuraciones > 15; genera `105020100400001`; rechaza segmentos no numéricos o demasiado largos; correlativo ≤ 99999 |
| `repository_test.dart` | Correlativo reiniciado en 1 por combinación; lotes consecutivos y "todo o nada"; combinación inválida revierte; protección de borrado; configuración inválida |
| `excel_test.dart` | Importa cuentas/auxiliares; exporta las hojas `CONFIG, EDIFICIOS, AMBIENTES, CUENTAS, AUX_CTA, AUXILIAR`; `CODIGO_AF` con separadores y `CODIGO_15` de 15 dígitos |
| `ejemplos_test.dart` | Los Excel de `docs/ejemplos/` se importan sin errores (7 cuentas, 20 auxiliares) |
| `pdf_test.dart` | Genera los PDF de stickers (incluida la posición inicial), reporte de asignación (pivot, subtotales y total general) y acta de visita |
| `consolidacion_test.dart` | **3 inventariadores / 3 ambientes se consolidan sin conflictos**; reimportar no duplica; **conflicto** cuando dos equipos usan el mismo código; procedimiento de resolución; actualización por fecha de modificación; codificación en lote con formato `025-02-35.021-00001` |
| `migracion_test.dart` | Una base de la versión 1 con datos migra a la versión 2 sin perder nada |

Para regenerar las capturas de pantalla de los manuales (opcional):

```bash
CAPTURAS_OUT=/ruta/salida flutter test test/capturas/capturas_test.dart
```

Si alguna prueba falla, no continúe: anote el mensaje y vea la sección 12.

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
Registre cada resultado en la tabla de la sección 13. Ejecute las pruebas **en orden** (cada una
usa datos de las anteriores). Parta de la app recién instalada. Datos de ejemplo: edificio `105`,
ambiente `03`, catálogo de `docs/ejemplos/`.

Con la configuración por defecto (3-2-2-3-5) los códigos tienen la forma
`EDIF-AMB-CTA.AUX-CORR`, por ejemplo **`105-03-01.004-00001`** (en el Excel, `CODIGO_15` = `105030100400001`).

### 10.0 Pantalla de inicio

![Pantalla de inicio](figuras/f01_inicio.png)

- **[Acción]** Abra la app.
- **[Esperado]** Título *SPEC-AF Inventario*; contadores en 0 (Activos, Edificios, Ambientes, Cuentas, Valor total);
  9 accesos: *1 · Edificios y ambientes, 2 · Catálogo contable, 3 · Codificar ambiente, 4 · Etiquetas, 5 · Fichas de activos,
  6 · Reportes y actas, 7 · Paquetes y consolidación, Exportar y respaldo, Configuración*.

### 10.1 Configuración: entidad, logo, codificación y equipo

![Configuración](figuras/f02_config.png)

1. **[Acción]** *Configuración → Entidad*: Nombre `Gobierno Autónomo Municipal de Sorata`, Sigla `GAMS`.
2. **[Acción]** *Logo de la entidad → Galería* y elija `logo_ejemplo.png` (cópielo antes al teléfono).
3. **[Acción]** Complete empresa ejecutora (`Consultora Ejemplo SRL`), pie de página, y también su logo. **Guardar entidad**.
4. **[Esperado]** "Datos de la entidad guardados"; el logo se ve en la miniatura; al salir y volver a entrar los datos persisten.
5. **[Acción]** Pestaña **Codificación**.
6. **[Esperado]** 3 · 2 · 2 · 3 · 5, `Total: 15 / 15 dígitos`, ejemplo `025-02-35.021-00001`.
7. **[Acción]** Suba *Correlativo* a 6. **[Esperado]** `Total: 16 / 15`, mensaje de error rojo y **Guardar desactivado**. Regrese a 5 y guarde.
8. **[Acción]** Pestaña **Equipo**: Código `INV1`, Nombre del inventariador. Guardar.
9. **[Esperado]** "Guardado". La hoja de etiquetas por defecto es 3 × 8 = 24.

### 10.2 Edificio y ambientes

![Edificios y ambientes](figuras/f03_edificios.png)

1. **[Acción]** *1 · Edificios y ambientes → Edificio*. **[Esperado]** Código sugerido `001`.
2. **[Acción]** Cambie el código a `105`; Descripción `ESTABLECIMIENTO DE SALUD COCOYO`; Sector `SALUD`;
   Dirección, Responsable `Juana Quispe`, Cargo `Directora`; pulse 📍 (GPS) y tome las fotos de edificio y acta. **Guardar**.
3. **[Esperado]** `105 · ESTABLECIMIENTO DE SALUD COCOYO` en la lista, con coordenadas con 6 decimales si capturó GPS.
4. **[Acción]** Entre al edificio → **Ambiente**: sugeridos `01`, `02`, `03`. Cree `SALA DE ESPERA 1`, `FARMACIA 2`, `CONSULTORIO 3` (con responsable).
5. **Negativas:** descripción vacía → "Campo obligatorio"; código `ABC` → "Solo dígitos"; código repetido → "Ya existe…"; código `1234` → "excede los 3 dígitos".

### 10.3 Catálogo contable (importar desde Excel)

![Catálogo contable](figuras/f04_catalogo.png)

1. **[Acción]** *2 · Catálogo contable → ⬆ → Importar Plan de Cuentas* → `plan_de_cuentas_ejemplo.xlsx`.
2. **[Esperado]** `Cuentas: 7 nuevos, 0 actualizados.`
3. **[Acción]** *⬆ → Importar Auxiliares* → `auxiliares_ejemplo.xlsx`. **[Esperado]** `Auxiliares: 20 nuevos, 0 actualizados.`
4. **[Acción]** Despliegue la cuenta `01`. **[Esperado]** auxiliares `001 ESCRITORIOS … 004 SILLAS … 005 ESTANTES` (3 dígitos).
5. **[Acción]** Reimporte el plan de cuentas. **[Esperado]** `0 nuevos, 7 actualizados` (sin duplicar).
6. **Alta manual:** botón **Cuenta** (`08 HERRAMIENTAS`) y **Auxiliar** (`001 MARTILLOS`).

### 10.4 Codificar un ambiente (lote) — PRUEBA CLAVE

![Codificar ambiente](figuras/f05_codificar.png)

1. **[Acción]** *3 · Codificar ambiente*. Elija edificio `105` y ambiente `03 CONSULTORIO 3`.
2. **[Acción]** **Agregar** → escriba `silla` en el buscador → toque `004 · SILLAS`.
   **[Esperado]** La lista muestra *Cuenta 01 · MUEBLES Y ENSERES DE OFICINA* (la cuenta se asignó sola).
3. **[Acción]** Cantidad `4` → **Agregar**. Repita con `camilla` (cuenta `05`), cantidad `2`.
4. **[Esperado]** "2 tipos · 6 unidades"; botón **Generar 6 códigos**.
5. **[Acción]** **Generar 6 códigos**.
6. **[Esperado]** Cuadro "6 códigos generados" con primer código `105-03-01.004-00001` y último `105-03-05.001-00002`.
7. **Reinicio de correlativo:** vuelva a codificar en el ambiente `03` 2 sillas más → `…004-00005` y `…00006` (continúa);
   codifique 1 silla en el ambiente `01` → `105-01-01.004-00001` (**reinicia en 1**); 1 escritorio (`001`) en `03` → `105-03-01.001-00001`.

| Combinación | Código esperado |
|---|---|
| 105 · 03 · cuenta 01 · aux 004 · 1.ª | `105-03-01.004-00001` |
| mismo, 5.ª | `105-03-01.004-00005` |
| ambiente 01, mismo auxiliar | `105-01-01.004-00001` |
| ambiente 03, aux 001 (escritorio) | `105-03-01.001-00001` |
| ambiente 03, cuenta 05 aux 001 (camilla), 1.ª | `105-03-05.001-00001` |

Todos los códigos deben tener ≤ 15 dígitos (sin contar `-` ni `.`) y no repetirse.

### 10.5 Etiquetas (stickers) en PDF

![Etiquetas](figuras/f06_etiquetas.png)

1. **[Acción]** En el cuadro del paso anterior pulse **Imprimir stickers** (o entre a *4 · Etiquetas*).
2. **[Esperado]** Lista con los activos del ambiente, todos marcados; "N de N seleccionados · 24 por hoja".
3. **[Acción]** Desmarque algunos y deje 3. En **Iniciar en posición** escriba `4`. **Generar PDF**.
4. **[Esperado]** Se abre la hoja de compartir. Guarde/abra el PDF: los 3 stickers aparecen desde la **4.ª casilla** (las 3 primeras vacías).
5. **Contenido del sticker (comparar con la figura):**

![Sticker](figuras/f10_pdf_sticker.png)

   - Arriba: nombre de la entidad. Debajo: **código en negrita** con separadores.
   - A la izquierda: **logo** y la **sigla en vertical** sobre franja verde.
   - Al centro: denominación del **edificio**, del **ambiente** y del **auxiliar**.
   - A la derecha: **QR**. Escanéelo con otro celular: debe leer `105-03-01.004-00001` (el mismo código impreso).
6. **[Acción]** Responda **"Sí, marcar"** al aviso "¿Marcar como impresas?". **[Esperado]** esos activos quedan "impresa"; con el interruptor *Solo etiquetas no impresas* activo ya no aparecen.
7. **Un activo específico:** abra la ficha de un activo → icono **QR** de la barra → solo ese sticker está preseleccionado.
8. **Impresión real:** imprima el PDF a **tamaño real (100 %)** en hoja A4 y verifique que los stickers caben en las casillas y el QR se lee.

### 10.6 Fichas: completar datos y 3 fotografías

![Fichas de activos](figuras/f07_fichas.png)

1. **[Acción]** *5 · Fichas de activos*. **[Esperado]** los 6 activos creados con icono ⏳ naranja, estado `PENDIENTE`, y su código con separadores.
2. **[Acción]** Active **"Solo fichas pendientes de completar"** y abra el primero → ✏ **Editar**.
3. **[Esperado]** El banner muestra su código, **Edificio, Ambiente y Auxiliar bloqueados** (🔒) con la cuenta derivada.
4. **[Acción]** Intente guardar sin elegir **Estado** → "Seleccione".
5. **[Acción]** Complete: Estado `BUENO`, Material `METAL`, **Color** `GRIS`, Marca, Serie, Alto `0.9` · Ancho `0.5` · Largo `0.5`, Costo `250`.
   Tome **Foto 1, Foto 2, Foto 3** (puede usar *Elegir de la galería* con `foto_ejemplo_1..3.jpg`). **Guardar cambios**.
6. **[Esperado]** La lista muestra ✔ verde en ese activo; el filtro de pendientes ahora muestra 5.
7. **Compresión:** exporte el ZIP (10.10) y verifique que las fotos miden **≤ 1200 px** y pesan 100–400 KB. Los nombres incluyen su código de inventariador (`af_INV1_…`).
8. **Lote/duplicado:** ficha → **⧉** → `3` → se crean 3 activos con la misma ficha, sin serie ni código anterior, y **correlativos consecutivos**.
9. **Ficha → detalle:** muestra QR, fotos, y "Etiqueta impresa / Ficha: Completa".

### 10.7 Reporte de Asignación de Activos Fijos

![Reportes y actas](figuras/f08_reportes.png)

1. **[Acción]** *6 · Reportes y actas* → edificio `105` → **PDF**.
2. **[Esperado]** PDF con banda verde `GOBIERNO AUTÓNOMO MUNICIPAL DE SORATA - GAMS`, subtítulo
   "ASIGNACIÓN DE ACTIVOS FIJOS DEL PROCESO DE INVENTARIACIÓN Y CODIFICACIÓN DE ACTIVOS FIJOS DE ESTABLECIMIENTO…",
   fila `DES. EDIFICIO`, y la tabla **Ambiente → Auxiliar × Estado** con *Total por ambiente* y *Total general*.
3. **Control cruzado:** el total general debe ser igual al contador "Activos" de la pantalla de inicio.
4. **[Esperado]** Mientras existan fichas sin completar aparece la columna **PENDIENTE**; después de completar todas, desaparece.
5. **[Acción]** Repita con **Excel**: una hoja por edificio con el mismo cuadro.

### 10.8 Acta de Visita

1. **[Acción]** *6 · Reportes y actas* → edificio → **Preparar acta**.
2. **[Esperado]** El responsable del edificio y el inventariador (del paso 10.1) ya vienen como firmantes.
3. **[Acción]** Elija la fecha y **Generar acta (PDF)**.
4. **[Esperado]** PDF con los logos de ejecutora y entidad, encabezado "INVENTARIACIÓN, CODIFICACIÓN, AVALÚO Y REVALUÓ TÉCNICO…",
   recuadro **ACTA DE VISITA**, fecha en letras ("17 de diciembre de 2026"), tabla **COD AMBIENTE · CANTIDAD · RESPONSABLE** con los ambientes y total,
   cuadro de **6 firmas** y pie de página con dirección, correo y celular.
5. Pruebe **"Dejar en blanco"** la fecha: el PDF muestra puntos suspensivos para completarla a mano.

### 10.9 Trabajo en equipo: paquetes y consolidación (3 equipos)

![Paquetes y consolidación](figuras/f09_paquetes.png)

Necesita 2–3 teléfonos (o 1 teléfono y 1 emulador) con la app instalada. Llámelos **COORD**, **INV1**, **INV2**.

**A. Paquete de trabajo (COORD).**
1. En COORD haga las pruebas 10.1–10.3 (entidad, codificación, catálogo) y cree el edificio `105` con ambientes `01`, `02`, `03`.
2. *7 · Paquetes y consolidación* → edificio `105` → marque **solo `01`** → **Crear paquete de trabajo**. Envíe el ZIP a INV1. Repita con `02` para INV2.
3. **[Esperado]** El nombre del ZIP es `SPEC-AF_TRABAJO_105_COORD_AAAAMMDD_HHMM.zip`.

**B. Instalación (INV1, INV2).**
1. En cada uno, *Configuración → Equipo*: códigos `INV1` / `INV2`.
2. *7 · Paquetes → Importar paquetes…* y elija el ZIP recibido.
3. **[Esperado]** Diálogo: `Edificios nuevos: 1 · Ambientes nuevos: 1 · Cuentas nuevas: 7 · Auxiliares nuevos: 20 · Activos nuevos: 0` y
   "Configuración de entidad y codificación aplicada". En INV1 solo existe el ambiente `01`; en INV2, solo el `02`. El nombre de la entidad y el logo ya aparecen.

**C. Trabajo de campo.** INV1 codifica 4 sillas y 2 mesas en `01`; INV2 codifica 3 sillas en `02`. Cada uno completa al menos 1 ficha con fotos.

**D. Entrega.** En cada teléfono: *7 · Paquetes* → edificio `105` → su ambiente → **Crear paquete de resultados**.
**[Esperado]** `SPEC-AF_RESULTADOS_105_INV1_…zip`. Envíelos a COORD.

**E. Consolidación (COORD).**
1. *7 · Paquetes → Importar paquetes…* y seleccione **ambos ZIP a la vez**.
2. **[Esperado]** Cada archivo con ✔; `Activos nuevos: 9` (6 + 3); **sin conflictos**; 0 errores.
3. **[Esperado]** *Fichas de activos* muestra los 9 con inventariador `INV1` / `INV2` y sus **fotos**.
4. **Reimportación:** importe otra vez el ZIP de INV1 → `Activos nuevos: 0 · sin cambios: 6` (no duplica).
5. **Actualización:** en INV1 edite un activo (cambie el estado) → cree otro paquete de resultados → importe en COORD →
   `actualizados: 1`; el paquete anterior reimportado después **no** pisa el cambio.

**F. Conflicto (prueba negativa).**
1. En INV2, instale también el ambiente `01` (nuevo paquete de trabajo) y codifique 1 silla allí → `105-01-01.004-00001`, que **ya existe en INV1** con otro activo.
2. Entregue y combine en COORD. **[Esperado]** `⚠ 1 CONFLICTOS`: "Código 105-… duplicado: local … ≠ paquete …". **No se sobrescribe nada** y el activo de INV1 permanece.
3. Aplique el procedimiento de resolución del manual de usuario (sección 10) y reimporte: sin conflictos.

### 10.10 Exportar, respaldo y restauración

1. **[Acción]** *Exportar y respaldo → Exportar Excel*. **[Esperado]** `SPEC-AF_inventario_AAAAMMDD_HHMM.xlsx`. Ábralo:
   - Hojas: **CONFIG, EDIFICIOS, AMBIENTES, CUENTAS, AUX_CTA, AUXILIAR**.
   - `CODIGO_AF` = `105-03-01.004-00001`; `CODIGO_15` = `105030100400001` (15 caracteres; si Excel lo muestra como `1,05E+14`, dé formato **Texto** a la columna).
   - `COSTO_TOTAL` = cantidad × costo; `DONACION` SI/NO; `COLOR`, `INVENTARIADOR`, `FICHA_COMPLETA`, `STICKER_IMPRESO`, `UID`.
2. **[Acción]** *Exportar Excel + fotos (.zip)*. **[Esperado]** ZIP con `inventario.xlsx`, `fotos/` y `config/` (logos).
3. **[Acción]** *Crear respaldo*; elimine un activo; *Restaurar respaldo* con ese ZIP. **[Esperado]** el activo vuelve con sus fotos; al reabrir la app los datos persisten.
4. **Migración entre teléfonos:** instale el APK en otro celular y restaure el mismo respaldo.

### 10.11 Protecciones de borrado

| Acción | Resultado esperado |
|---|---|
| Eliminar un ambiente con activos | Bloqueado: "Este ambiente tiene activos…" |
| Eliminar un edificio con activos | Bloqueado |
| Eliminar una cuenta usada por activos | Error "hay registros relacionados" (no se borra) |
| Eliminar un activo | Confirmación; desaparece; se borran sus fotos solo si ningún otro activo las usa |
| Eliminar un ambiente sin activos | Se elimina |

### 10.12 Rendimiento (opcional)

Genere ≈1000 activos con códigos por lote (p. ej. 200 por tipo). **[Esperado]** la lista abre en pocos segundos,
la búsqueda es fluida, el PDF de una hoja de 24 etiquetas se genera en segundos y el Excel se exporta sin cerrarse la app.

---

## 11. Prueba sin conexión (modo campo)

1. Con la app instalada, active el **Modo avión** y **desactive Wi‑Fi y datos móviles**.
   Deje solo el **GPS/Ubicación** activado (el GPS funciona sin internet).
2. Repita las pruebas 10.2 (con GPS), 10.4, 10.5 (PDF de etiquetas) y 10.6 (fichas con fotos).
3. **[Esperado]** Todo funciona igual: no hay mensajes de red, la cámara y el GPS responden,
   los códigos se generan, **los PDF se crean sin conexión**, los datos persisten al cerrar y reabrir la app.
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
| El PDF de etiquetas no muestra el logo | No se cargó el logo de la entidad | *Configuración → Entidad → Logo → Galería*, **Guardar entidad** y regenere el PDF |
| Los stickers salen cortados o desalineados al imprimir | Impresión con "ajustar a página" | Imprima a **tamaño real / 100 %**, sin márgenes automáticos; ajuste filas/columnas en *Configuración → Equipo* |
| "Elija un edificio" en el acta | El acta se prepara por edificio | Elija un edificio en la lista desplegable |
| El paquete de trabajo no cambió mi entidad/codificación | El teléfono ya tenía activos | Por seguridad solo se aplica en teléfonos sin activos; configure manualmente o use una instalación limpia |
| "Configuración del paquete no aplicada: esta base ya tiene activos codificados" | Idem | Idem |
| Consolidación: "el código … no coincide … longitudes de codificación distintas" | Teléfonos con distinta configuración | Unifique *Configuración → Codificación* (use el paquete de trabajo) |
| Consolidación: ⚠ conflictos | Dos equipos codificaron el mismo ambiente y auxiliar | Resolución en el manual de usuario, sección 10 |
| Un paquete grande tarda o se cierra la app | ZIP de cientos de MB en memoria | Entregue por ambiente y por jornada (< 200 MB) |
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
| 5 | `flutter analyze` y `flutter test` | 0 problemas; 21 pruebas OK | | |
| 10.0 | Pantalla de inicio | Contadores y 9 accesos numerados | | |
| 10.1 | Entidad y logo | Se guardan y persisten; logo visible | | |
| 10.1 | Codificación | Total 15/15; 16 bloquea Guardar; ejemplo con separadores | | |
| 10.2 | Edificio y ambientes | Código sugerido; GPS 6 decimales; validaciones | | |
| 10.3 | Catálogo desde Excel | 7 cuentas + 20 auxiliares; reimportar no duplica | | |
| 10.4 | **Codificar lote** | Cuenta automática; `105-03-01.004-00001…`; reinicio en 1 | | |
| 10.5 | **Stickers PDF** | Logo, sigla vertical, entidad, edificio, ambiente, auxiliar, código y QR; posición inicial | | |
| 10.5 | QR | Lee el mismo código impreso | | |
| 10.5 | Impresión real | Cabe en hoja 3 × 8 a tamaño real | | |
| 10.6 | Fichas y fotos | Estado obligatorio; 3 fotos ≤ 1200 px; ✔ verde | | |
| 10.7 | **Reporte de asignación** | Pivot, subtotales, total = contador de inicio | | |
| 10.8 | **Acta de visita** | Logos, ambientes, responsables, 6 firmas, pie | | |
| 10.9 | **Paquetes y consolidación** | 3 ambientes/3 equipos sin conflictos; reimportar no duplica | | |
| 10.9 | Conflicto | Se informa y no sobrescribe; resolución funciona | | |
| 10.10 | Excel y ZIP | 6 hojas; `CODIGO_AF` y `CODIGO_15` correctos | | |
| 10.10 | Respaldo/restauración | Datos y fotos recuperados | | |
| 10.11 | Protecciones de borrado | Bloqueos correctos | | |
| 11 | Modo avión | Todo (incluidos los PDF) funciona sin red | | |

Criterio de aceptación sugerido: **100 % OK** en 10.4, 10.5, 10.7, 10.9, 10.10 y 11
(códigos ≤ 15 dígitos con reinicio de correlativo, stickers, reportes, consolidación y operación sin conexión).

---

## 14. Anexo

### 14.1 Estructura del código
```
spec_af_inventario/
├─ lib/
│  ├─ main.dart · app_theme.dart
│  ├─ core/
│  │  ├─ db/        app_database.dart (esquema v2 y migración), repository.dart, fusion.dart (consolidación)
│  │  ├─ models/    entidad.dart (entidad, logos, equipo, hoja de etiquetas)
│  │  ├─ pdf/       etiquetas_pdf.dart, reporte_asignacion.dart, acta_visita_pdf.dart, pdf_comun.dart
│  │  ├─ utils/     codificacion.dart (regla 15 dígitos y formato), excel_service.dart,
│  │  │             paquete_service.dart, reportes_service.dart, foto_service.dart, gps_service.dart, backup_service.dart
│  │  ├─ providers/ providers.dart (Riverpod)
│  │  └─ widgets/   comunes.dart (fotos, logo, selector de auxiliar)
│  └─ features/     home · edificios · catalogo · activos (codificar, fichas) · etiquetas · reportes · paquetes · config · exportar
├─ assets/fonts/    Roboto (PDF con tildes y ñ)
├─ test/            pruebas automáticas y generador de capturas
├─ docs/            manuales (.md/.docx/.pdf), figuras e imágenes, ejemplos
├─ android/  ios/   proyectos nativos (permisos ya configurados)
└─ pubspec.yaml
```

### 14.2 Regla de codificación (resumen)
```
CÓDIGO = EDIF(3) + AMB(2) + CTA(2) + AUX(3) + CORRELATIVO(5) = 15 dígitos
Almacenado: 105030100400001          Presentado: 105-03-01.004-00001
```
El correlativo se obtiene dentro de una transacción SQLite con:
```sql
SELECT COALESCE(MAX(correlativo), 0) + 1 AS siguiente
FROM activos_fijos
WHERE id_edificio = ? AND id_ambiente = ? AND id_cta = ? AND id_aux_cta = ?;
```
por eso reinicia en 1 en cada combinación distinta.

### 14.3 Tablas (esquema v2)
`edificios`, `ambientes` (+`responsable`), `cuentas`, `aux_cta`, `activos_fijos` (+`color`, `uid`, `inventariador`,
`fecha_modificacion`, `ficha_completa`, `sticker_impreso`), `config_codificacion`, `config_app` (entidad, logos, equipo, etiquetas)
y `actas_visita`. Las bases de la versión anterior se migran automáticamente al abrir la nueva versión.

### 14.4 Dónde se guardan los datos en el teléfono
Almacenamiento privado de la app: `spec_af.db`, `fotos/` (imágenes comprimidas) y `config/` (logos).
Desinstalar la app los elimina; haga **respaldo** periódico (10.10) y **paquete de resultados** al final de cada jornada.

### 14.5 Recomendaciones de operación en campo
- Cargue entidad, logo, catálogo, edificios y ambientes **antes** de salir a campo (use el paquete de trabajo).
- Defina la codificación antes del primer activo y úsela igual en todos los teléfonos.
- Lleve hojas autoadhesivas A4 (3 × 8) o una impresora portátil; cargue la batería y libere ≥ 2 GB.
- Al terminar cada jornada: paquete de resultados + respaldo, enviados a otro dispositivo.
