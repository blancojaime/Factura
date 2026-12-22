---
title: "JB-Activos — Manual de instalación y guía de pruebas"
subtitle: "Versión 3.2"
lang: es
---

Versión del manual: 3.2 · Aplicación: **JB-Activos** 3.2.0 (carpeta `spec_af_inventario`, esquema de datos v3)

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

## 0.1 Instalación rápida: bajar el APK ya compilado (sin instalar nada en la computadora)

Si solo quiere **usar** la app (no modificarla), no necesita Flutter ni Android Studio. GitHub construye el
instalador por usted cada vez que se actualiza el código.

**Opción A — APK incluido en el repositorio (la más simple)**

1. En el navegador abra <https://github.com/blancojaime/Factura/tree/claude/gifted-archimedes-4rkerx/spec_af_inventario/releases>.
2. Toque el archivo `JB-Activos_v3.0.0.apk` → botón **Download raw file** (icono de descarga ⬇).
3. Cópielo al celular (o ábralo directamente en el celular con el navegador) y siga *Instalar el APK en el celular*, más abajo.

**Opción B — Artefacto de GitHub Actions (siempre la última compilación)**

1. Abra <https://github.com/blancojaime/Factura/actions> e inicie sesión en GitHub.
2. Elija la ejecución más reciente llamada **JB-Activos APK** con ✔ verde.
3. Al final de la página, sección **Artifacts**, descargue **jb-activos-apk** (un ZIP). Descomprímalo: dentro está `app-release.apk`.

**Instalar el APK en el celular**

1. Copie el APK al celular (cable USB, WhatsApp como *documento*, Drive o Bluetooth) y ábralo desde *Archivos*.
2. Android pedirá **permitir instalar aplicaciones de esta fuente**: acéptelo (Ajustes → permitir para ese navegador/gestor de archivos).
3. Pulse **Instalar** → **Abrir**. Verá el icono **JB** azul en el menú de aplicaciones.
4. Si Play Protect avisa "app no verificada", elija **Instalar de todos modos** (es normal en apps que no están en Google Play).

**¿Desinstalar o actualizar?**

| Situación | Qué hacer | ¿Se pierden los datos? |
|---|---|---|
| Tenía la versión anterior **SPEC-AF Inventario 2.0** | Instale JB-Activos 3.0: es una aplicación **distinta** (otro identificador), por lo que se instala **al lado** de la anterior. Cuando termine de probar, desinstale la antigua. | No: cada app guarda sus propios datos |
| Quiere pasar los datos de prueba de la 2.0 a la 3.0 | En la 2.0: *Exportar y respaldo → Crear respaldo*; en la 3.0: *Exportar y respaldo → Restaurar respaldo*. La base se convierte sola al nuevo formato de código | No |
| Tiene JB-Activos 3.0.0 y sale una versión posterior | **Instale el nuevo APK encima** (sin desinstalar). Android lo trata como **actualización** y conserva todos los datos, siempre que ambos APK estén firmados con la misma clave (ver nota de firma en la sección 8) | No |
| Android dice **"App no instalada / firma en conflicto"** | El APK nuevo fue firmado con otra clave. Haga primero un **respaldo y un paquete de resultados**, desinstale JB-Activos, instale el nuevo APK y restaure el respaldo | Solo si no hizo respaldo |

> **Regla práctica:** antes de actualizar o desinstalar haga siempre *Exportar y respaldo → Crear respaldo* y guarde el ZIP fuera del teléfono.
> La licencia (clave de activación) no viaja en el respaldo: está atada al **ID del equipo**; al restaurar en el mismo teléfono se conserva.

---

## 0.2 Compatibilidad: ¿en qué celulares funciona el APK?

| Aspecto | Requisito |
|---------|-----------|
| Sistema | **Android 7.0 (API 24) o superior**. No funciona en Android 6 o anterior. |
| Procesador | ARM 32 bits, ARM 64 bits y x86_64 (emuladores). Un solo APK sirve para todos. |
| iPhone / iPad | **No hay APK**; requiere compilar para iOS (sección 9). Para iPhone use la versión web (PWA). |
| Cámara | Opcional (sin cámara no hay fotos, el resto funciona). Permiso CAMERA. |
| GPS | Opcional. Permiso de ubicación para guardar coordenadas. |
| Internet | **No se necesita** para trabajar. Solo para enviar archivos. |
| Espacio | 300 MB libres más las fotos (aprox. 0,3–1 MB por foto). |
| Pantallas | Teléfonos y tabletas; los formularios se adaptan a una sola columna. |

**Actualizar de la 3.0 a la 3.1.** Haga primero *Exportar y respaldo → Respaldo completo*. Si Android indica *conflicto de firma* (el APK de GitHub puede venir firmado con otra llave de depuración), desinstale la versión anterior, instale la 3.1 y restaure el respaldo.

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
| `excel_test.dart` | Importa cuentas/auxiliares; exporta las hojas `CONFIG, EDIFICIOS, AMBIENTES, CUENTAS, AUX_CTA, AUXILIAR`; `CODIGO_AF` con separadores (15 caracteres) y `CODIGO_NUM` |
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

> **Nota sobre firma (para quien compila el APK):** el proyecto soporta una **firma estable** para que las versiones
> futuras se instalen como *actualización* sin desinstalar. Se activa solo si existen `android/key.properties` y el archivo
> de claves (`.jks`); si no existen, el APK se firma con la clave de depuración y cada compilación en GitHub tendrá una firma distinta
> (entonces hay que desinstalar antes de instalar). Para crear su clave (una sola vez, con el `keytool` que trae Android Studio):
> ```bash
> keytool -genkeypair -v -keystore jb-activos.jks -alias jbactivos -keyalg RSA -keysize 2048 -validity 12000
> ```
> y, para que GitHub firme con ella, cree en el repositorio (*Settings → Secrets and variables → Actions*) los secretos
> `KEYSTORE_B64` (el `.jks` convertido a Base64) y `KEYSTORE_PASSWORD`. **Nunca suba la clave ni sus contraseñas al repositorio.**

El identificador de la aplicación es `com.jaimeblanco.jbactivos` (la versión 2.0 usaba `bo.spec.spec_af_inventario`).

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

Con la configuración por defecto (3-2-2-3-2) los códigos tienen la forma
`EDIF-AMB-CTAAUX-CORR` con **guiones** (cuenta y auxiliar contable unidos, sin punto), **15 caracteres como máximo contando los separadores**
(requisito VSIAF), por ejemplo **`025-02-35021-01`**. En el Excel, `CODIGO_NUM` = `025023502101` (solo dígitos, 12).

### 10.0 Acceso: administrador, ingreso y licencia

![Presentación, ingreso, activación y prueba vencida](figuras/v3/g01_acceso.png)

1. **[Acción]** Abra la app por primera vez. **[Esperado]** Presentación con el logo **JB** y, enseguida, la pantalla **Crear administrador** (primer uso).
2. **[Acción]** Escriba usuario (`jblanco`), nombre, contraseña (mínimo 6 caracteres) y repítala → **Crear administrador**.
3. **[Esperado]** Ingresa al **inicio**. Cierre sesión (icono de persona ▸ *Cerrar sesión*) y entre de nuevo con usuario y contraseña.
4. **Negativas:** contraseña equivocada → "Usuario o contraseña incorrectos"; 5 fallos seguidos → bloqueo de 30 segundos.
5. **Prueba gratuita:** en el pie de la pantalla de ingreso debe decir *"Prueba gratuita: quedan 15 días"*. Toque el recuadro → pantalla **Activación** con el **ID del equipo** (`XXXX-XXXX-XXXX`) y el campo del código.
6. **Activación:** envíe el ID del equipo al autor del sistema (botón compartir). El autor le devuelve un **código de activación** de varias líneas; péguelo en el campo → **Activar**. **[Esperado]** "Licencia activada" y el pie muestra *Licencia activa* (con su vencimiento o *perpetua*).
7. **Código de otro equipo o alterado:** **[Esperado]** "El código pertenece a otro equipo" / "firma incorrecta"; nada cambia.
8. **Vencimiento (solo si quiere probarlo):** pasados los 15 días sin activar, la app muestra *Licencia requerida*; los datos **no se borran** y se puede crear un respaldo desde esa pantalla.
9. **Reloj alterado:** adelantar y volver atrás la fecha del teléfono se detecta (*Fecha del equipo alterada*).
10. **Olvidó la contraseña del administrador:** en el ingreso, *¿Olvidó la contraseña del administrador?* → envíe al autor el ID del equipo y use el **código de recuperación** que le dará (válido ±3 días).

### 10.0b Pantalla de inicio

![Crear administrador e inicio](figuras/v3/g02_inicio.png)

- **[Esperado]** Barra azul con el logo; saludo con su nombre y rol; contadores (Activos, Edificios, Ambientes, Valor);
  mosaicos de colores **con iconos animados**; el mosaico **Configuración** aparece solo para el administrador
  y **Unidad de Activos Fijos (Almacén)** solo si el módulo está habilitado (ver el manual de la Unidad de AF).

### 10.1 Configuración: entidad, logo, codificación, usuarios y equipo

![Configuración](figuras/v3/g03_config.png)

1. **[Acción]** *Configuración → Entidad*: Nombre `Gobierno Autónomo Municipal de Sorata`, Sigla `GAMS`.
2. **[Acción]** *Logo de la entidad → Galería* y elija `logo_ejemplo.png` (cópielo antes al teléfono).
3. **[Acción]** Complete empresa ejecutora, pie de página y su logo. **Guardar entidad**.
4. **[Esperado]** "Datos de la entidad guardados"; el logo se ve en la miniatura; al salir y volver a entrar los datos persisten.
5. **[Acción]** Pestaña **Codificación**.
6. **[Esperado]** 3 · 2 · 2 · 3 · 2, `Total impreso: 15 / 15 caracteres (12 dígitos + 3 separadores)`, ejemplo `025-02-35021-01  (15 caracteres)`.
7. **[Acción]** Suba *Correlativo* a 3. **[Esperado]** `Total impreso: 16 / 15`, mensaje rojo y **Guardar desactivado**. Regrese a 2. (Puede redistribuir los dígitos, p. ej. 2-2-2-2-3, mientras sumen 12.)
8. **[Acción]** Pestaña **Equipo**: Código `INV1`, Nombre del inventariador. Guardar. **[Esperado]** "Guardado".
9. **[Acción]** Pestaña **Usuarios** → **Nuevo usuario**: cree `inv1` con rol *Inventariador* y `almacen1` con rol *Unidad de Activos Fijos*.
   **[Esperado]** Ambos aparecen en la lista; al ingresar como `inv1` no existe el mosaico *Configuración*; `almacen1` solo ve la Unidad de AF.
10. **[Acción]** Pestaña **Unidad AF**: active **Habilitar módulo de almacén** y guarde (se prueba con el manual de la Unidad de AF).

### 10.2 Edificio y ambientes

![Edificios, ambientes y lista de responsables](figuras/v3/g04_edificios.png)

1. **[Acción]** *1 · Edificios y ambientes → Edificio*. **[Esperado]** Código sugerido `001`.
2. **[Acción]** Cambie el código a `25` (se guardará `025`); Descripción `ESTABLECIMIENTO DE SALUD COCOYO`; Sector `SALUD`;
   Dirección, Responsable `Juana Quispe`, Cargo `Directora`; pulse 📍 (GPS) y tome las fotos de edificio y acta. **Guardar**.
3. **[Esperado]** `025 · ESTABLECIMIENTO DE SALUD COCOYO` en la lista, con coordenadas con 6 decimales si capturó GPS.
4. **[Acción]** Entre al edificio → **Ambiente**: sugeridos `01`, `02`, `03`. Cree `SALA DE ESPERA 1`, `FARMACIA 2`, `CONSULTORIO 3`.
5. **Responsable del ambiente (lista desplegable):** en cada ambiente, el campo *Responsable del ambiente* es una **lista**: la primera opción es
   *"Del edificio: Juana Quispe"* (por defecto); también están los nombres ya conocidos y **➕ Registrar otro nombre…**.
   Pruebe en `FARMACIA 2`: *Registrar otro nombre…* → `Pedro Mamani` → Guardar. **[Esperado]** el ambiente queda con su propio responsable (sale en el Acta de Visita).
6. **Negativas:** descripción vacía → "Campo obligatorio"; código `ABC` → "Solo dígitos"; código repetido → "Ya existe…"; código `1234` → "excede los 3 dígitos".

### 10.3 Catálogo contable: importar desde Excel (plantilla única)

![Catálogo: cuentas con sus auxiliares y menú de importación](figuras/v3/g05_catalogo.png)

1. **[Acción]** *2 · Catálogo contable → ⬆ → Descargar plantilla Excel*. Guarde `JB-Activos_plantilla_catalogo.xlsx` y ábrala en el computador.
   Contiene tres hojas: **PLAN_DE_CUENTAS**, **AUXILIARES** e **INSTRUCCIONES** (la estructura se explica en el *Manual de usuario*, sección 4.4, y en el anexo 14.6 de este manual).
2. **[Acción]** Sin modificarla, *⬆ → Importar catálogo completo (1 Excel)* y elija el archivo.
3. **[Esperado]** `Cuentas: 6 nuevos, 0 actualizados.` y `Auxiliares: 11 nuevos, 0 actualizados.` (una de las filas de ejemplo no trae `COD_AUX`: la app le asignó el siguiente correlativo de su cuenta).
4. **[Acción]** Despliegue la cuenta `01`. **[Esperado]** auxiliares `01 ESCRITORIOS`, `02 SILLAS`, `03 ESTANTES…`, `04 MESAS ESCOLARES…` (2 dígitos).
5. **[Acción]** Despliegue la cuenta `05`. **[Esperado]** sus auxiliares muestran la etiqueta **Vehículo (revalúo técnico)**; la cuenta `06`, **Inmueble (avalúo técnico)**.
6. **[Acción]** Reimporte la plantilla. **[Esperado]** `0 nuevos, N actualizados` (no duplica).
7. **Alta manual con correlativo automático:** en la cuenta `01` pulse **Auxiliar**. **[Esperado]** el código viene ya escrito (`05`, el siguiente de la cuenta) y puede elegir *Tipo de ficha*. Guarde `LOCKERS`. Repita: obtiene `06`.
8. **Cuenta nueva:** botón **Cuenta**: el código sugerido es el siguiente libre (`07`).
9. *(Opcional)* **⬆ → Exportar catálogo actual** genera un Excel con la misma estructura (sirve para llevar el catálogo a otro equipo).

### 10.4 Codificar un ambiente (lote) — PRUEBA CLAVE

![Codificar ambiente; crear un auxiliar nuevo desde la lista](figuras/v3/g06_codificar.png)

1. **[Acción]** *3 · Codificar ambiente*. Elija edificio `025` y ambiente `03 CONSULTORIO 3`.
2. **[Acción]** **Agregar** → escriba `silla` en el buscador → toque `02 · SILLAS`.
   **[Esperado]** La lista muestra *Cuenta 01 · MUEBLES Y ENSERES DE OFICINA* (la cuenta se asignó sola).
3. **[Acción]** Cantidad `4` → **Agregar**. Repita con `camilla` (cuenta `04`, auxiliar `01`), cantidad `2`.
4. **[Esperado]** "2 tipos · 6 unidades"; botón **Generar 6 códigos**.
5. **[Acción]** **Generar 6 códigos**.
6. **[Esperado]** Cuadro "6 códigos generados" con primer código `025-03-01.02-01` y último `025-03-04.01-02`.
7. **Reinicio de correlativo:** vuelva a codificar en el ambiente `03` 2 sillas más → `…02-05` y `…02-06` (continúa);
   codifique 1 silla en el ambiente `01` → `025-01-01.02-01` (**reinicia en 1**); 1 escritorio (`01`) en `03` → `025-03-01.01-01`.

| Combinación | Código esperado |
|---|---|
| 025 · 03 · cuenta 01 · aux 02 · 1.ª | `025-03-01.02-01` |
| mismo, 5.ª | `025-03-01.02-05` |
| ambiente 01, mismo auxiliar | `025-01-01.02-01` |
| ambiente 03, aux 01 (escritorio) | `025-03-01.01-01` |
| ambiente 03, cuenta 04 aux 01 (camilla), 1.ª | `025-03-04.01-01` |

Todos los códigos impresos deben tener **15 caracteres como máximo** (incluyendo los guiones) y no repetirse.

8. **Atajo para crear un auxiliar que no está en la lista:** en *Codificar ambiente* pulse **Nuevo auxiliar** (o, dentro de *Agregar*,
   **¿No está en la lista? Crear auxiliar nuevo**). Elija la **cuenta**, escriba la descripción (`LÁMPARAS CIALÍTICAS`) y, si corresponde, el tipo de ficha.
   **[Esperado]** El diálogo muestra *"Código automático: NN"* (siguiente correlativo del grupo contable); al crear, el auxiliar queda seleccionado y solo falta indicar la cantidad.

### 10.5 Etiquetas (stickers) en PDF

![Etiquetas](figuras/v3/g10_almacen_2.png)

1. **[Acción]** En el cuadro del paso anterior pulse **Imprimir stickers** (o entre a *4 · Etiquetas*).
2. **[Esperado]** Lista con los activos del ambiente, todos marcados; "N de N seleccionados · 24 por hoja".
3. **[Acción]** Desmarque algunos y deje 3. En **Iniciar en posición** escriba `4`. **Generar PDF**.
4. **[Esperado]** Se abre la hoja de compartir. Guarde/abra el PDF: los 3 stickers aparecen desde la **4.ª casilla** (las 3 primeras vacías).
5. **Contenido del sticker (comparar con la figura):**

![Sticker](figuras/v3/p06_sticker.png)

   - Arriba: nombre de la entidad. Debajo: **código en negrita** con separadores.
   - A la izquierda: **logo** y la **sigla en vertical** sobre franja verde.
   - Al centro: denominación del **edificio**, del **ambiente** y del **auxiliar**.
   - A la derecha: **QR**. Escanéelo con otro celular: debe leer `025-03-01.02-01` (el mismo código impreso).
6. **[Acción]** Responda **"Sí, marcar"** al aviso "¿Marcar como impresas?". **[Esperado]** esos activos quedan "impresa"; con el interruptor *Solo etiquetas no impresas* activo ya no aparecen.
7. **Un activo específico:** abra la ficha de un activo → icono **QR** de la barra → solo ese sticker está preseleccionado.
8. **Impresión real:** imprima el PDF a **tamaño real (100 %)** en hoja A4 y verifique que los stickers caben en las casillas y el QR se lee.

### 10.6 Fichas: completar datos y 3 fotografías

![Fichas de activos](figuras/v3/g07_fichas.png)

1. **[Acción]** *5 · Fichas de activos*. **[Esperado]** los 6 activos creados con icono ⏳ naranja, estado `PENDIENTE`, y su código con separadores.
2. **[Acción]** Active **"Fichas pendientes"** y abra el primero → ✏ **Editar**.
3. **[Esperado]** El banner muestra su código, **Edificio, Ambiente y Auxiliar bloqueados** (🔒) con la cuenta derivada.
4. **[Acción]** Intente guardar sin elegir **Estado** → "Seleccione".
5. **[Acción]** Complete: Estado `BUENO`, Material `METAL`, **Color** `GRIS`, Marca, Serie, Alto `0.9` · Ancho `0.5` · Largo `0.5`, Costo `250`.
   Tome **Foto 1, Foto 2, Foto 3** (puede usar *Elegir de la galería* con `foto_ejemplo_1..3.jpg`). **Guardar cambios**.
6. **[Esperado]** La lista muestra ✔ verde en ese activo; el filtro de pendientes ahora muestra 5.
7. **Compresión:** exporte el ZIP (10.10) y verifique que las fotos miden **≤ 1200 px** y pesan 100–400 KB. Los nombres incluyen su código de inventariador (`af_INV1_…`).
8. **Lote/duplicado:** ficha → **⧉** → `3` → se crean 3 activos con la misma ficha, sin serie ni código anterior, y **correlativos consecutivos**.
9. **Ficha → detalle:** muestra QR, fotos, y "Etiqueta impresa / Ficha: Completa".

### 10.6b Fichas técnicas: vehículo (revalúo) e inmueble (avalúo)

1. **[Preparación]** En el catálogo, la cuenta `05 EQUIPO DE TRANSPORTE…` ya trae el tipo **Vehículo** (plantilla). En *Codificar ambiente* cree un ambiente `PLAYA DE ESTACIONAMIENTO` y codifique 1 unidad de `02 VEHÍCULOS LIVIANOS (VAGONETAS, MINIBUSES)`.
2. **[Acción]** *5 · Fichas de activos* → abra el vehículo → ✏ **Editar**.
3. **[Esperado]** Además de los datos generales aparece el recuadro **"Ficha técnica para REVALÚO TÉCNICO del vehículo"** con las secciones
   *Identificación* (placa, clase, categoría pesado/liviano, modelo, año, chasis, motor, registro), *Características técnicas*, *Estado de uso*
   (kilometraje u horas, estado de motor, carrocería, neumáticos…) y *Datos para el revalúo técnico* (fecha y valor de adquisición, vida útil, valor de mercado, valor residual).
4. **[Acción]** Llene algunos campos y tome las **4 fotografías**: **Frente, Posterior, Lateral derecho, Lateral izquierdo** (más la de placa/serie). **Guardar cambios**.
5. **[Acción]** Abra el detalle del activo → icono **PDF** (barra superior): *Reporte individual*.
6. **[Esperado]** PDF *"FICHA TÉCNICA DE VEHÍCULO PARA REVALÚO TÉCNICO"* con QR, código, datos técnicos y las 4 fotos en la segunda página.
7. **Inmueble:** repita con un auxiliar de la cuenta `06 EDIFICACIONES` (tipo *Inmueble*): campos de folio real, superficies, estructura, servicios básicos, estado de conservación y datos para el **avalúo técnico**; PDF *"FICHA TÉCNICA DE INMUEBLE PARA AVALÚO TÉCNICO"*.
8. **Cualquier activo:** el icono PDF del detalle genera también la ficha individual de un activo general.

![Ficha técnica de vehículo (PDF)](figuras/v3/p01_ficha_vehiculo.png)

### 10.7 Reporte de Asignación de Activos Fijos

![Reportes y actas](figuras/v3/g08_detalle.png)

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

![Paquetes y consolidación](figuras/v3/g08_detalle.png)

Necesita 2–3 teléfonos (o 1 teléfono y 1 emulador) con la app instalada. Llámelos **COORD**, **INV1**, **INV2**.

**A. Paquete de trabajo (COORD).**
1. En COORD haga las pruebas 10.1–10.3 (entidad, codificación, catálogo) y cree el edificio `105` con ambientes `01`, `02`, `03`.
2. *7 · Paquetes y consolidación* → edificio `105` → marque **solo `01`** → **Crear paquete de trabajo**. Envíe el ZIP a INV1. Repita con `02` para INV2.
3. **[Esperado]** El nombre del ZIP es `JB-Activos_TRABAJO_025_COORD_AAAAMMDD_HHMM.zip`.

**B. Instalación (INV1, INV2).**
1. En cada uno, *Configuración → Equipo*: códigos `INV1` / `INV2`.
2. *7 · Paquetes → Importar paquetes…* y elija el ZIP recibido.
3. **[Esperado]** Diálogo: `Edificios nuevos: 1 · Ambientes nuevos: 1 · Cuentas nuevas: 7 · Auxiliares nuevos: 20 · Activos nuevos: 0` y
   "Configuración de entidad y codificación aplicada". En INV1 solo existe el ambiente `01`; en INV2, solo el `02`. El nombre de la entidad y el logo ya aparecen.

**C. Trabajo de campo.** INV1 codifica 4 sillas y 2 mesas en `01`; INV2 codifica 3 sillas en `02`. Cada uno completa al menos 1 ficha con fotos.

**D. Entrega.** En cada teléfono: *7 · Paquetes* → edificio `105` → su ambiente → **Crear paquete de resultados**.
**[Esperado]** `JB-Activos_RESULTADOS_025_INV1_…zip`. Envíelos a COORD.

**E. Consolidación (COORD).**
1. *7 · Paquetes → Importar paquetes…* y seleccione **ambos ZIP a la vez**.
2. **[Esperado]** Cada archivo con ✔; `Activos nuevos: 9` (6 + 3); **sin conflictos**; 0 errores.
3. **[Esperado]** *Fichas de activos* muestra los 9 con inventariador `INV1` / `INV2` y sus **fotos**.
4. **Reimportación:** importe otra vez el ZIP de INV1 → `Activos nuevos: 0 · sin cambios: 6` (no duplica).
5. **Actualización:** en INV1 edite un activo (cambie el estado) → cree otro paquete de resultados → importe en COORD →
   `actualizados: 1`; el paquete anterior reimportado después **no** pisa el cambio.

**F. Conflicto (prueba negativa).**
1. En INV2, instale también el ambiente `01` (nuevo paquete de trabajo) y codifique 1 silla allí → `025-01-01.02-01`, que **ya existe en INV1** con otro activo.
2. Entregue y combine en COORD. **[Esperado]** `⚠ 1 CONFLICTOS`: "Código 105-… duplicado: local … ≠ paquete …". **No se sobrescribe nada** y el activo de INV1 permanece.
3. Aplique el procedimiento de resolución del manual de usuario (sección 10) y reimporte: sin conflictos.

### 10.10 Exportar, respaldo y restauración

1. **[Acción]** *Exportar y respaldo → Exportar Excel*. **[Esperado]** `JB-Activos_inventario_AAAAMMDD_HHMM.xlsx`. Ábralo:
   - Hojas: **CONFIG, EDIFICIOS, AMBIENTES, CUENTAS, AUX_CTA, AUXILIAR**.
   - `CODIGO_AF` = `025-03-01.02-01` (15 caracteres); `CODIGO_NUM` = `02503010201` (solo dígitos; si Excel quita el cero inicial, dé formato **Texto** a la columna).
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

### 10.11b Eliminar códigos creados por error y anular stickers impresos

1. **Antes de imprimir el sticker (se puede eliminar y se renumera):**
   - **[Acción]** Codifique 4 sillas en un ambiente (correlativos `01…04`). En *5 · Fichas de activos* mantenga pulsado el 1.º y toque el 3.º → **🗑 Eliminar seleccionados** → confirme.
   - **[Esperado]** Quedan 2 activos con correlativos **`01` y `02`** (se renumeran para no dejar huecos).
2. **Después de imprimir el sticker (NO se elimina: se ANULA):**
   - **[Acción]** Imprima y marque como impreso un sticker. En su ficha el botón 🗑 cambia a **🚫 Anular código**.
   - **[Acción]** Elija el motivo (*Error de codificación, Sticker dañado o ilegible, Duplicado, Activo dado de baja, Otro*) y, si desea, **Crear un código de reemplazo**. **Anular**.
   - **[Esperado]** La ficha queda marcada **CÓDIGO ANULADO** con motivo, fecha y usuario; el correlativo **queda reservado** (no se reutiliza); el activo ya no cuenta en el inicio ni en el reporte de asignación; el reemplazo recibe el siguiente correlativo.
   - Si intenta eliminar un sticker impreso: **[Esperado]** mensaje *"ya tiene el sticker impreso: no se puede eliminar, debe ANULARSE"*.
3. **Reporte de anulados:** *6 · Reportes y actas → Reporte de códigos ANULADOS* → **PDF** o **Excel**.
   **[Esperado]** Lista agrupada por **edificio y ambiente** con código, descripción, auxiliar, motivo, fecha y quién anuló (use el selector de edificio para filtrar).
   El filtro **Anulados** de *Fichas de activos* también los lista.

![Reporte de códigos anulados](figuras/v3/p03_anulados.png)

### 10.12 Rendimiento (opcional)

Genere ≈1000 activos con códigos por lote (p. ej. 200 por tipo). **[Esperado]** la lista abre en pocos segundos,
la búsqueda es fluida, el PDF de una hoja de 24 etiquetas se genera en segundos y el Excel se exporta sin cerrarse la app.

### 10.13 Unidad de Activos Fijos (módulo de almacén)

Se prueba con el manual específico **`MANUAL_UNIDAD_ACTIVOS_FIJOS`** (acta de conformidad del proveedor → ingreso a almacén → salida y acta de entrega).

---

### 10.14 Novedades 3.1: íconos, almacén y carpeta de trabajo

**A. Íconos y movimiento.** **[Esperado]** Todos los botones muestran íconos de colores dentro de un círculo blanco; **nada se anima** (sin transiciones, sin rebotes, sin ondas al tocar).

**B. Unidad de Activos Fijos (almacén).** *2 · Almacén → Recepción → Acta de proveedor* y *Salida*. **[Esperado]** Cada campo ocupa su propia fila con separación de 14 px, títulos de sección en negrita, el desplegable a todo el ancho y la comisión en tarjetas; ningún campo se superpone con otro, ni en pantallas pequeñas.

![Acta de proveedor](figuras/v31/11d_acta_proveedor.png)

**C. Mi carpeta de trabajo.** *8 · Mi carpeta de trabajo*.
1. **[Acción]** Con la app recién configurada abra la pantalla. **[Esperado]** Tarjeta de plan vacía y la lista *ANTES de salir a campo* con pendientes.
2. **[Acción]** Pulse **Instalar carpeta** y elija una carpeta de trabajo generada por la web (o `test/fixtures/carpeta_trabajo_web.xlsx`). **[Esperado]** Se aplican entidad, logo, codificación, catálogo, edificios y ambientes asignados; el plan muestra inventariador, código `INVn` y fechas; el código de inventariador queda fijado.
3. **[Acción]** Codifique un activo en un ambiente asignado. **[Esperado]** El correlativo continúa tras los activos ya incluidos en la carpeta.
4. **[Acción]** Pulse **Crear carpeta de entrega (ZIP)**. **[Esperado]** Archivo `JB-Activos_ENTREGA_<edif>_<INVn>_<fecha>.zip` con `inventario.xlsx` y `fotos/`; el CONFIG lleva `cod_inventariador` y `plan_*`.

![Mi carpeta de trabajo](figuras/v31/10b_carpeta_trabajo.png)

### 10.15 Funciones y procedimientos por rol (detalle)

**Coordinador (con o sin web).** Prepara y valida: entidad y logo; formato de código; catálogo contable; edificios y ambientes; asignación de ambientes disjuntos por inventariador; carpetas de trabajo; recepción y consolidación; resolución de conflictos; reimpresión de stickers; informes (Asignación, Acta de visita, ficha técnica); exportación Excel y respaldo. En web, vea *Manual de coordinación e inventariadores*.

**Coordinador solo con móvil.** Configura todo en su teléfono y crea *paquetes de trabajo* por edificio/ambientes (*7 · Paquetes*); los inventariadores los importan; recibe *paquetes de resultados* y los combina con **Importar paquetes** (varios a la vez).

**Inventariador.** (1) Instala la APK. (2) Instala su carpeta de trabajo (*8*). (3) Verifica la lista previa. (4) Codifica por ambiente (*4*), completa fichas y 3 fotos (*5*), imprime stickers (*6*). (5) Revisa la lista final y crea la carpeta de entrega (*8*). (6) Envía el ZIP y conserva el respaldo hasta la confirmación.

**Almacén.** Registra ingresos (acta de proveedor con comisión), existencias y salidas (*2 · Almacén*); emite documentos PDF; ver *Manual de la Unidad de Activos Fijos*.

**Reglas que protegen los datos.** Los códigos no se reutilizan; un sticker impreso solo se *anula*; el importador nunca sobrescribe datos distintos con el mismo código (los reporta como conflicto); la reimportación del mismo ZIP no duplica.


### 10.16 Novedades 3.2: código sin punto, recepción de activos codificados y Kardex

**A. Código.** *Configuración → Codificación*: **[Esperado]** `3 · 2 · 2 · 3 · 2`, `Total impreso: 15 / 15 (12 dígitos + 3 separadores)` y ejemplo `025-02-35021-01`. Codifique un activo: el sticker, el QR, la pantalla y el Excel muestran el código **sin punto** (`001-01-01002-01`). Los activos de versiones anteriores conservan su código y se muestran también sin punto.

**B. Recepción de activos ya codificados.**
1. *4 · Codificar*: active **«Nueva adquisición (por ingresar a almacén)»** y genere 3 sillas. (También se puede marcar en la ficha.)
2. Complete la ficha técnica y al menos una foto de **2** de ellas; deje la tercera pendiente.
3. *2 · Almacén → Recepción*. **[Esperado]** «Por recepcionar» muestra las 3; las 2 completas dicen *listo para conformidad* y se pueden marcar; la tercera dice *Falta: ficha técnica y fotografías* y no se puede marcar.
4. Marque las 2 → **Recepcionar (2)** → proveedor `MUEBLES SRL`, documento y comisión → **Generar acta de conformidad e ingreso**.
5. **[Esperado]** Se generan **2 PDF** (Acta `ACP-0001/AAAA` con los códigos y Formulario de Ingreso `IAF-0001/AAAA` con el código asignado); los activos quedan **EN ALMACÉN** y conservan su código y sticker.

**C. Kardex por auxiliar contable.**
1. Pestaña **Kardex**. **[Esperado]** `01002 · SILLAS · Entradas 2 · Salidas 0 · SALDO 2 · Bs 900,00`.
2. Pestaña **Almacén** → marque 1 → **Entregar** → unidad solicitante `SECRETARÍA`, receptor y destino → registre la salida.
3. **[Esperado]** Se generan el Formulario de Salida y el Acta de Conformidad de la unidad solicitante; el Kardex pasa a `Entradas 2 · Salidas 1 · SALDO 1 · Bs 450,00`, con una línea por documento (`IAF-…`, `SAF-…`) y su saldo acumulado.
4. **Kardex PDF** → documento horizontal con una tabla por auxiliar contable: fecha, documento, detalle, códigos, entrada, salida y saldo en cantidad y en bolivianos.

![Kardex](figuras/v32/11f_kardex.png)

**D. Continuidad: cargar la base de la web.** *7 · Paquetes → Continuidad tras la consultoría → Cargar base de la web…* y elija el ZIP completo exportado por la web (*Intercambio → ZIP con Excel + fotos*). **[Esperado]** Mensaje con activos nuevos y «Activos en este teléfono: N»; al codificar en un ambiente ya inventariado, el correlativo **continúa** (si el último era `…-03`, el siguiente es `…-04`); no hay códigos repetidos.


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
| "Permiso de ubicación denegado" | Se negó el permiso | Ajustes → Apps → JB-Activos → Permisos → Ubicación → *Permitir* |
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
adb shell run-as com.jaimeblanco.jbactivos ls app_flutter
# archivo de base: spec_af.db  ·  fotos en la carpeta fotos/  (solo con builds de depuración)
```

---

## 13. Checklist de aceptación

Marque **OK / Falla** y anote observaciones.

| N.º | Prueba | Resultado esperado resumido | OK / Falla | Observaciones |
|---|---|---|---|---|
| 5 | `flutter analyze` y `flutter test` | 0 problemas; todas las pruebas OK | | |
| 10.0 | **Acceso y licencia** | Crear admin, ingresar, 15 días de prueba, activar con código, rechazo de código ajeno | | |
| 10.0b | Pantalla de inicio | Contadores y mosaicos animados según el rol | | |
| 10.1 | Entidad y logo | Se guardan y persisten; logo visible | | |
| 10.1 | Codificación | Impreso 15/15; 16 bloquea Guardar; ejemplo `025-02-35021-01` | | |
| 10.1 | Usuarios | Alta de inventariador y de Unidad de AF; permisos por rol | | |
| 10.2 | Edificio y ambientes | Código sugerido; GPS 6 decimales; validaciones; responsable por lista desplegable | | |
| 10.3 | Catálogo desde la plantilla Excel | 6 cuentas + 11 auxiliares; auxiliar sin código toma el siguiente; reimportar no duplica | | |
| 10.4 | **Codificar lote** | Cuenta automática; `025-03-01.02-01…`; reinicio en 1; atajo *Nuevo auxiliar* | | |
| 10.5 | **Stickers PDF** | Logo, sigla vertical, entidad, edificio, ambiente, auxiliar, código y QR; posición inicial | | |
| 10.5 | QR | Lee el mismo código impreso | | |
| 10.5 | Impresión real | Cabe en hoja 3 × 8 a tamaño real | | |
| 10.6 | Fichas y fotos | Estado obligatorio; 3 fotos ≤ 1200 px; ✔ verde | | |
| 10.6b | **Fichas técnicas** | Vehículo con 4 fotos y PDF de revalúo; inmueble con PDF de avalúo | | |
| 10.7 | **Reporte de asignación** | Pivot, subtotales, total = contador de inicio | | |
| 10.8 | **Acta de visita** | Logos, ambientes, responsables, 6 firmas, pie | | |
| 10.9 | **Paquetes y consolidación** | 3 ambientes/3 equipos sin conflictos; reimportar no duplica | | |
| 10.9 | Conflicto | Se informa y no sobrescribe; resolución funciona | | |
| 10.10 | Excel y ZIP | Hojas completas; `CODIGO_AF` (15 caracteres) y `CODIGO_NUM` correctos | | |
| 10.10 | Respaldo/restauración | Datos y fotos recuperados | | |
| 10.11 | Protecciones de borrado | Bloqueos correctos | | |
| 10.11b | **Eliminar y anular** | Eliminar antes de imprimir renumera; impreso se anula; reporte de anulados | | |
| 10.13 | **Unidad de Activos Fijos** | Acta → ingreso → salida con sus 4 documentos (manual específico) | | |
| 11 | Modo avión | Todo (incluidos los PDF) funciona sin red | | |

Criterio de aceptación sugerido: **100 % OK** en 10.0, 10.4, 10.5, 10.7, 10.9, 10.10, 10.11b y 11
(licencia, códigos de 15 caracteres con reinicio de correlativo, stickers, anulación, reportes, consolidación y operación sin conexión).

---

## 14. Anexo

### 14.1 Estructura del código
```
spec_af_inventario/   (aplicación JB-Activos)
├─ lib/
│  ├─ main.dart · app_theme.dart
│  ├─ core/
│  │  ├─ db/        app_database.dart (esquema v3 y migración), repository.dart, almacen_repository.dart, fusion.dart (consolidación)
│  │  ├─ seguridad/ auth_service.dart (usuarios), licencia_service.dart (prueba 15 días y activación), clave_publica.dart
│  │  ├─ models/    entidad.dart (entidad, logos, equipo, Unidad de AF), ficha_tecnica.dart (vehículo / inmueble)
│  │  ├─ pdf/       etiquetas_pdf.dart, reporte_asignacion.dart, acta_visita_pdf.dart, ficha_activo_pdf.dart,
│  │  │             reporte_anulados_pdf.dart, almacen_pdf.dart, pdf_comun.dart
│  │  ├─ utils/     codificacion.dart (regla de 15 caracteres impresos), excel_service.dart,
│  │  │             paquete_service.dart, reportes_service.dart, foto_service.dart, gps_service.dart, backup_service.dart
│  │  ├─ providers/ providers.dart (Riverpod)
│  │  └─ widgets/   comunes.dart (fotos, logo, selector de auxiliar)
│  └─ features/     inicio (ingreso, licencia) · home · edificios · catalogo · activos · etiquetas · reportes · paquetes · almacen · config · exportar
├─ assets/fonts/    Roboto (PDF con tildes y ñ)
├─ test/            pruebas automáticas y generador de capturas
├─ docs/            manuales (.md/.docx/.pdf), figuras e imágenes, ejemplos
├─ android/  ios/   proyectos nativos (permisos ya configurados)
└─ pubspec.yaml
```

### 14.2 Regla de codificación (resumen)
```
CÓDIGO = EDIF(3) + AMB(2) + CTA(2) + AUX(3) + CORRELATIVO(2) = 12 dígitos
Almacenado: 025023502101             Impreso (sticker, QR, Excel, VSIAF): 025-02-35021-01  → 15 caracteres
```
El código **impreso** no puede pasar de **15 caracteres contando los 3 guiones**, por eso los 5 segmentos suman como máximo 12 dígitos (la cuenta y el auxiliar contable van unidos, sin punto).
Puede redistribuirlos en *Configuración → Codificación* (p. ej. 3-2-2-3-2 o 2-2-2-3-3) mientras la suma sea ≤ 12.
El correlativo se obtiene dentro de una transacción SQLite con:
```sql
SELECT COALESCE(MAX(correlativo), 0) + 1 AS siguiente
FROM activos_fijos
WHERE id_edificio = ? AND id_ambiente = ? AND id_cta = ? AND id_aux_cta = ?;
```
por eso reinicia en 1 en cada combinación distinta. Los correlativos de códigos **anulados** siguen contando (quedan reservados).

### 14.3 Tablas (esquema v3)
`edificios`, `ambientes` (+`responsable`), `cuentas` (+`tipo_ficha`), `aux_cta` (+`tipo_ficha`), `activos_fijos`
(+`color`, `uid`, `inventariador`, `fecha_modificacion`, `ficha_completa`, `sticker_impreso`, `anulado`, `motivo_anulacion`, `fecha_anulacion`,
`anulado_por`, `foto_4`, `tipo_ficha`, `datos_tec`, `situacion`), `config_codificacion`, `config_app`, `actas_visita`, y nuevas:
`usuarios` (contraseñas con sal y hash), `sistema` (ID de equipo y licencia), `almacen_docs` y `almacen_items`.
Las bases de versiones anteriores se migran automáticamente al abrir la nueva versión (y sus códigos de 15 dígitos se recodifican a 11 si caben).

### 14.4 Dónde se guardan los datos en el teléfono
Almacenamiento privado de la app: `spec_af.db`, `fotos/` (imágenes comprimidas) y `config/` (logos).
Desinstalar la app los elimina; haga **respaldo** periódico (10.10) y **paquete de resultados** al final de cada jornada.

### 14.5 Recomendaciones de operación en campo
- Cargue entidad, logo, catálogo, edificios y ambientes **antes** de salir a campo (use el paquete de trabajo).
- Defina la codificación antes del primer activo y úsela igual en todos los teléfonos.
- Lleve hojas autoadhesivas A4 (3 × 8) o una impresora portátil; cargue la batería y libere ≥ 2 GB.
- Al terminar cada jornada: paquete de resultados + respaldo, enviados a otro dispositivo.

### 14.6 Estructura exacta del Excel del catálogo contable (plan de cuentas + auxiliares)

La app importa **un solo libro `.xlsx`** con dos hojas de datos. Descargue la plantilla desde *Catálogo contable → ⬆ → Descargar plantilla Excel*
(también está en `docs/ejemplos/plantilla_catalogo_contable.xlsx`). **Cada auxiliar pertenece a una cuenta** y se relaciona con ella por la columna `COD_CTA`.

**Hoja `PLAN_DE_CUENTAS`** (fila 1 = encabezados; datos desde la fila 2)

| Columna | ¿Obligatoria? | Contenido y reglas |
|---|---|---|
| `COD_CTA` | **Sí** | Código corto de la cuenta: solo dígitos; se completa con ceros al largo configurado (por defecto 2): `1` → `01` |
| `PARTIDA` | No | Partida presupuestaria (ej. `43100`) |
| `DESCRIPCION_PARTIDA` | No | Nombre de la partida |
| `CUENTA` | No | Código contable completo (ej. `1.2.3.01`) |
| `DESCRIPCION_CUENTA` | **Sí** | Nombre de la cuenta (ej. `MUEBLES Y ENSERES DE OFICINA`) |
| `TIPO_FICHA` | No | `GENERAL` (por defecto), `VEHICULO` (ficha de revalúo técnico, 4 fotos) o `INMUEBLE` (avalúo técnico) |

**Hoja `AUXILIARES`**

| Columna | ¿Obligatoria? | Contenido y reglas |
|---|---|---|
| `COD_CTA` | **Sí** | Debe existir en `PLAN_DE_CUENTAS` (o ya estar cargada en la app). Es el vínculo auxiliar → cuenta |
| `COD_AUX` | No | Solo dígitos (por defecto 2). **Si se deja vacío la app asigna el siguiente correlativo de esa cuenta** |
| `DES_AUXILIAR` | **Sí** | Nombre del tipo de activo (SILLAS, MESAS ESCOLARES, CAMILLAS…) |
| `TIPO_FICHA` | No | Vacío = hereda el de la cuenta |

Ejemplo (extracto de la plantilla):

| COD_CTA | PARTIDA | DESCRIPCION_CUENTA | TIPO_FICHA |
|---|---|---|---|
| 01 | 43100 | MUEBLES Y ENSERES DE OFICINA | GENERAL |
| 05 | 43500 | EQUIPO DE TRANSPORTE, TRACCION Y ELEVACION | VEHICULO |
| 06 | 41100 | EDIFICACIONES | INMUEBLE |

| COD_CTA | COD_AUX | DES_AUXILIAR | TIPO_FICHA |
|---|---|---|---|
| 01 | 02 | SILLAS | |
| 01 | *(vacío)* | MESAS ESCOLARES | |
| 05 | 02 | VEHICULOS LIVIANOS (VAGONETAS, MINIBUSES) | VEHICULO |

**Reglas:** los códigos deben tratarse como **texto** (si Excel quita el `0` inicial, la app lo repone) · importar dos veces el mismo archivo **no duplica**
(actualiza por `COD_CTA` y por `COD_CTA + COD_AUX`) · las filas con error se informan al terminar y **las demás se importan** · después de importar,
todo auxiliar nuevo creado en la app recibe el **siguiente correlativo de su cuenta** automáticamente. También se aceptan los dos archivos separados
(*Importar solo Plan de Cuentas / solo Auxiliares*) con las mismas columnas en minúscula (`cod_cta, partida, descripcion_partida, cuenta, descripcion_cuenta` y `cod_cta, cod_aux, des_auxiliar`).
