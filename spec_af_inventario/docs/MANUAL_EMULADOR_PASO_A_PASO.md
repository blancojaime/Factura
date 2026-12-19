---
title: "Manual paso a paso: probar una aplicación Flutter en un emulador Android"
subtitle: "Para personas que no programan · Windows 10/11 · Visual Studio Code + Android Studio · Versión 1.0"
lang: es
---

# 0. Qué conseguirá con este manual

Al terminar tendrá **un celular virtual (emulador) dentro de su computadora** con la aplicación instalada y funcionando,
para probarla y anotar las modificaciones antes de generar el APK definitivo.
Este manual es **reutilizable**: sirve para cualquier aplicación hecha con Flutter. Solo cambian el enlace de GitHub y el nombre de la carpeta (ver sección 12).

**Tiempo estimado:** primera vez 2 a 3 horas (casi todo son descargas). Las veces siguientes: **5 minutos**.

**Lo que necesita:**

| Requisito | Detalle |
|---|---|
| Computadora | Windows 10/11 de 64 bits, 8 GB de RAM (mejor 16 GB), 25 GB libres en disco |
| Internet | Solo para instalar y descargar. La app funciona sin internet |
| Cuenta de GitHub | Si el repositorio es privado (use la misma cuenta del dueño del proyecto) |
| Paciencia | Los programas son grandes y las primeras descargas tardan |

# 1. Cómo leer este manual

**Glosario mínimo**

| Palabra | Significado sencillo |
|---|---|
| **Terminal** | Ventana donde se escriben órdenes (comandos). Aquí usaremos la terminal de Visual Studio Code |
| **Comando** | Una línea de texto que se pega en la terminal y se ejecuta con **Enter** |
| **Flutter** | Herramienta de Google para construir aplicaciones de celular |
| **Android Studio** | Programa de Google que instala las piezas de Android y crea los celulares virtuales |
| **Visual Studio Code (VS Code)** | Editor donde abrimos el proyecto y escribimos los comandos |
| **SDK** | Paquete de piezas necesarias para construir apps (viene con Android Studio) |
| **Emulador** | Celular virtual que se ve como una ventana en la computadora |
| **Repositorio / GitHub** | Sitio en internet donde está guardado el código de la app |
| **APK** | Instalador de la app para celulares Android (se genera al final) |

**Cómo copiar y pegar un comando**

1. Seleccione el texto del cuadro gris y copie (**Ctrl + C**).
2. Haga clic dentro de la terminal y pegue (**Ctrl + V** o clic derecho).
3. Pulse **Enter** y **espere** a que termine (aparece de nuevo la línea con `PS C:\...>` esperando).
4. Pegue **un comando a la vez**.

**Cómo distinguir un aviso de un error**

| Lo que ve | Qué es | Qué hacer |
|---|---|---|
| Texto con `WARNING`, `Warning`, `Tip` | **Aviso**, no es error | Ignorarlo |
| Texto con `FAILURE`, `error`, `Exception`, `[X]` rojo | **Error** | Ir a la sección 11 (problemas frecuentes) |
| Líneas rojas pero sin esas palabras | Muchas veces la terminal pinta avisos en rojo | Mirar si al final dice que terminó bien |

# 2. Instalar los programas (una sola vez)

Instale en este orden. **No avance** si el paso anterior no dio el resultado esperado.

## 2.1 Git

1. Entre a <https://git-scm.com/download/win> y descargue la versión de 64 bits.
2. Ejecútela y pulse **Next** en todas las pantallas, hasta **Install** y **Finish**.
3. Abra una terminal (*Inicio → escriba* `PowerShell` *→ Enter*) y escriba:

```powershell
git --version
```

**Esperado:** `git version 2.xx.x`.

## 2.2 Flutter

1. Entre a <https://docs.flutter.dev/get-started/install/windows> y descargue el **Flutter SDK** (archivo `.zip`).
2. Cree la carpeta `C:\src` (Explorador de archivos → disco **C:** → clic derecho → *Nuevo → Carpeta* → `src`).
3. Descomprima el `.zip` dentro de `C:\src`. Debe quedar `C:\src\flutter\bin`. (No use *Archivos de programa* ni rutas con espacios o tildes.)
4. Agregue Flutter al *Path*:
   1. *Inicio* → escriba **variables de entorno** → abra *Editar las variables de entorno del sistema*.
   2. Botón **Variables de entorno…**
   3. En *Variables de usuario* seleccione **Path** → **Editar…** → **Nuevo** → escriba `C:\src\flutter\bin` → **Aceptar** en todas las ventanas.
5. **Cierre todas las terminales** y abra una nueva:

```powershell
flutter --version
```

**Esperado:** `Flutter 3.xx.x` (la primera vez tarda unos minutos).

## 2.3 Android Studio

1. Descargue de <https://developer.android.com/studio> e instale con las opciones por defecto.
2. Ábralo. En el asistente elija **Standard → Next → Finish** y espere a que descargue el SDK (varios minutos).
3. Entre a su administrador de componentes. **Hay dos casos** según la pantalla que vea:
   - *Pantalla de bienvenida (sin proyecto):* **More Actions → SDK Manager**.
   - *Ya hay un proyecto abierto:* menú **File → Settings → Languages & Frameworks → Android SDK**.
4. Pestaña **SDK Platforms:** marque **Android 14 (API 34)** o superior.
5. Pestaña **SDK Tools:** marque
   - **Android SDK Command-line Tools (latest)**
   - **Android SDK Build-Tools**
   - **Android SDK Platform-Tools**
   - **Android Emulator**
   - **NDK (Side by side)** *(para ver las versiones, marque abajo **Show Package Details**; elija la que indique el error si luego Flutter pide una específica, por ejemplo `28.2.13676358`)*
6. Pulse **Apply → OK** y espere a que termine → **Finish**.

> **Cuidado:** en la lista aparecen muchas versiones de *Build-Tools* (28.0.2, 29.0.1…). No necesita marcarlas todas. Solo las indicadas arriba.

## 2.4 Visual Studio Code

1. Descargue de <https://code.visualstudio.com/> e instale (marque *Agregar al PATH*).
2. Ábralo. Pulse el icono de **Extensiones** (cuatro cuadritos a la izquierda) o `Ctrl + Shift + X`.
3. Busque **Flutter** → **Install** (instala también *Dart*). Cierre y abra VS Code.

## 2.5 Licencias de Android

Abra PowerShell **como administrador** (*Inicio → PowerShell → clic derecho → Ejecutar como administrador*):

```powershell
flutter doctor --android-licenses
```

En las versiones nuevas verá solo avisos como *"sdkmanager is deprecated"* y *"The --licenses option is no longer needed"*.
**Eso es normal.** Pase al siguiente paso.

## 2.6 Verificar todo con flutter doctor

```powershell
flutter doctor -v
```

| Símbolo | Significado |
|---|---|
| **[√]** verde | Correcto |
| **[!]** amarillo | Aviso: léalo, muchas veces es opcional |
| **[X]** rojo | Falta algo |

**Debe tener [√]** en: *Flutter*, *Android toolchain* y *Android Studio*.
Puede dejar con [X] sin problema: *Visual Studio* (solo para programas de escritorio) y *Xcode*.
Si *Android toolchain* dice `All Android licenses accepted`, está listo.

# 3. Descargar la aplicación (una sola vez por aplicación)

1. Cree una carpeta de trabajo sin espacios ni tildes: `C:\proyectos`.
2. Abra **Visual Studio Code**.
3. Abra la terminal: menú **Terminal → Nueva terminal**. Se abre un panel abajo.
4. Copie y pegue **un comando a la vez**:

```powershell
mkdir C:\proyectos
```
*(si dice que ya existe, ignórelo)*

```powershell
cd C:\proyectos
```

```powershell
git clone https://github.com/blancojaime/Factura.git
```

```powershell
cd Factura
```

```powershell
git checkout claude/gifted-archimedes-4rkerx
```

**Esperado:** al clonar, `Cloning into 'Factura'...`; al cambiar de rama, `branch ... set up to track ...` o `Switched to a new branch ...`.
Si pide iniciar sesión en GitHub, inicie sesión con su cuenta en la ventana que se abre.

> **Alternativa sin comandos:** en la página del repositorio de GitHub pulse **Code → Download ZIP** (con la rama `claude/gifted-archimedes-4rkerx` elegida) y descomprima en `C:\proyectos`.

# 4. Abrir la carpeta de la app en Visual Studio Code

1. Menú **Archivo → Abrir carpeta…**
2. Elija `C:\proyectos\Factura\spec_af_inventario`. **Debe ser la carpeta que contiene el archivo `pubspec.yaml`.**
3. Pulse **Seleccionar carpeta**. Si pregunta *¿Confía en los autores?* → **Sí, confío**.
4. A la izquierda verá las carpetas `lib`, `test`, `docs`, `pubspec.yaml`, etc.
5. Abra una terminal nueva (**Terminal → Nueva terminal**). La línea debe terminar en:

```
PS C:\proyectos\Factura\spec_af_inventario>
```

Si termina en otra carpeta, escriba:

```powershell
cd C:\proyectos\Factura\spec_af_inventario
```

6. Descargue las librerías de la app (necesita internet):

```powershell
flutter pub get
```

**Esperado:** `Got dependencies!`.

> **Desde ahora**, todos los comandos se escriben en **esta terminal de VS Code**, dentro de `spec_af_inventario`.

# 5. Crear el celular virtual (emulador)

Se hace **una sola vez**. Hay dos formas de llegar al administrador de celulares virtuales.

**Forma A (con un proyecto abierto en Android Studio):**
**Tools → Device Manager** (o el icono de celular en la barra lateral derecha, llamado *Device Manager*).

**Forma B (pantalla de bienvenida de Android Studio):**
**More Actions → Virtual Device Manager**. Si ya tiene un proyecto abierto y no ve *More Actions*: **File → Close Project**.

Luego:

1. Pulse el botón **+** (**Create Virtual Device**).
2. Elija **Phone → Pixel 6** → **Next**.
3. Elija una imagen del sistema, **API 34** o superior. Si junto al nombre hay un icono o enlace **Download**, púlselo, acepte la licencia y espere la descarga. Cuando termine pulse **Next**.
4. Deje el nombre propuesto → **Finish**.
5. El nuevo celular aparece en la lista. No necesita encenderlo desde ahí; lo haremos desde VS Code.

# 6. Encender el emulador desde VS Code

1. En la terminal de VS Code, vea qué emuladores tiene:

```powershell
flutter emulators
```

Aparece una tabla. **La primera columna (`Id`) es el nombre exacto** que debe usar, por ejemplo:

```
Id                   • Name                 • Manufacturer • Platform
Medium_Phone_API_37.0• Medium Phone API 37.0• Generic      • android
Pixel_6              • Pixel 6              • Google       • android
```

2. Encienda uno con **su** Id (cambie `Pixel_6` por el suyo):

```powershell
flutter emulators --launch Pixel_6
```

3. Se abre una ventana con un celular. **Espere 1 a 3 minutos** hasta ver la pantalla de inicio de Android (la primera vez es más lento).
4. Verifique que Flutter lo reconoce:

```powershell
flutter devices
```

**Esperado:** aparece una línea como `sdk gphone64 x86 64 (mobile) • emulator-5554 • android-x64 • Android 14 (API 34)`.
Anote la **segunda columna** (por ejemplo `emulator-5554`): es el identificador del emulador.

> **Importante:** también aparecen *Windows (desktop)*, *Chrome (web)* y *Edge (web)*. **No pruebe la app en ellos**: la aplicación usa cámara, GPS y base de datos de celular y allí falla. Use solo la línea del emulador.

# 7. Ejecutar la aplicación en el emulador

Con el emulador encendido y reconocido, en la terminal:

```powershell
flutter run -d emulator-5554
```

(cambie `emulator-5554` por el identificador que vio en `flutter devices`).

**Qué verá:**

| Mensaje | Qué significa |
|---|---|
| `Running Gradle task 'assembleDebug'...` | Está compilando. La **primera vez tarda 3 a 15 minutos**, no cierre nada |
| `Installing build\app\outputs\...apk` | Instalando en el emulador |
| `Syncing files to device...` | Casi listo |
| `Flutter run key commands.` y `r Hot reload` | **Terminó.** La app ya está abierta en el emulador |

La aplicación se abre sola en el celular virtual. Para usarla, haga clic con el mouse sobre la pantalla del emulador como si fuera un dedo.

**Teclas útiles en la terminal mientras la app corre:**

| Tecla | Efecto |
|---|---|
| `r` | Recarga los cambios de código sin perder los datos (*hot reload*) |
| `R` | Reinicia la app desde cero |
| `q` | Cierra la ejecución (la app queda instalada en el emulador) |

# 8. Probar la aplicación (SPEC-AF Inventario)

Siga el orden. Si algo no se comporta como se indica, anótelo en la tabla de la sección 9.

## 8.1 Permisos y cámara/GPS del emulador

- **Permisos:** la primera vez que use la cámara o el GPS, el emulador pregunta *"¿Permitir…?"*. Elija **Mientras la app está en uso**.
- **Cámara:** en la barra lateral del emulador pulse **… (Extended controls) → Camera**: use *Virtual scene* o la *webcam* de la PC.
- **GPS:** **… → Location** → escriba latitud y longitud (ej. `-16.5000` y `-68.1500`) → **Set Location**.
- **Fotos de la galería:** arrastre archivos `.jpg` (por ejemplo `docs\ejemplos\foto_ejemplo_1.jpg`) desde el Explorador de archivos **sobre la ventana del emulador**.
- **Para pasar archivos Excel/logo al emulador:** arrastre `plan_de_cuentas_ejemplo.xlsx`, `auxiliares_ejemplo.xlsx` y `logo_ejemplo.png` (carpeta `docs\ejemplos`) sobre el emulador; quedan en *Descargas*.

## 8.2 Recorrido de prueba (20 a 30 minutos)

| N.º | Qué hacer | Resultado esperado |
|---|---|---|
| 1 | Abrir la app | Pantalla *SPEC-AF Inventario* con contadores en 0 y 9 botones |
| 2 | **Configuración → Entidad:** escribir `Gobierno Autónomo Municipal de Sorata`, sigla `GAMS`, elegir el logo (`logo_ejemplo.png`) → **Guardar** | "Datos guardados"; se ve la miniatura del logo |
| 3 | **Configuración → Codificación** | Suma 15/15 y ejemplo `025-02-35.021-00001`. Si sube a 16, no deja guardar |
| 4 | **Configuración → Equipo:** código `INV1` y su nombre | Se guarda |
| 5 | **Catálogo contable → ⬆:** importar el plan de cuentas y luego los auxiliares | "7 nuevos" y "20 nuevos" |
| 6 | **Edificios y ambientes:** crear edificio `105` y ambiente `03` | Aparecen en la lista |
| 7 | **Codificar ambiente:** elegir edificio/ambiente, **Agregar** → buscar `silla` → cantidad `4` → **Generar códigos** | Códigos como `105-03-01.004-00001`, con correlativo que sube |
| 8 | **Etiquetas:** elegir los activos → **Generar PDF** | Se abre la hoja de compartir; guarde y abra el PDF: stickers con logo, código y QR |
| 9 | **Fichas de activos:** abrir un activo pendiente → **Editar**, llenar estado, color, material, medidas y tomar 3 fotos | La ficha se marca completa (✔ verde) |
| 10 | **Reportes y actas:** generar **Reporte de Asignación** (PDF) y **Acta de Visita** (PDF) | Los PDF se crean con los datos ingresados |
| 11 | **Exportar:** Excel y Excel + fotos (ZIP) | Archivos generados y compartibles |
| 12 | Cerrar y volver a abrir la app | Los datos siguen allí |

Para el detalle completo con resultados esperados vea la **sección 10 del Manual de instalación y pruebas**.

**Cómo ver los archivos generados (PDF, Excel) desde el emulador:** al pulsar *Compartir*, guárdelos en *Descargas* o envíelos a una app del emulador (Gmail, Drive) si está configurada. También puede abrirlos en el mismo emulador con la app *Files*.

# 9. Anotar las modificaciones que necesite

Use una tabla como esta y envíela al desarrollador (o pásela a Claude) con **capturas de pantalla**.
Para capturar el emulador: botón de **cámara** (📷) en la barra lateral del emulador, o `Ctrl + S` dentro de la ventana.

| N.º | Pantalla | Qué hice | Qué pasó | Qué esperaba | Captura (nombre de archivo) |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |

**Para reportar un error de la terminal:** seleccione el texto rojo, copie y pegue completo. Lo más útil está en las **últimas líneas**, después de `What went wrong:` o `FAILURE:`.

# 10. Usar las modificaciones que le entreguen (actualizar la app)

Cuando el desarrollador suba cambios a GitHub, en la terminal de VS Code (carpeta `spec_af_inventario`):

```powershell
git pull
```

```powershell
flutter pub get
```

```powershell
flutter run -d emulator-5554
```

Si Flutter se queda con datos viejos o hay errores raros después de actualizar:

```powershell
flutter clean
```

y luego repita `flutter pub get` y `flutter run`.

> Para **borrar todos los datos** de prueba y empezar de cero: en el emulador mantenga pulsado el icono de la app → **Información de la app → Almacenamiento → Borrar datos**; o ejecute `flutter run` después de desinstalar la app del emulador.

# 11. Problemas frecuentes

| Problema | Causa | Solución |
|---|---|---|
| `'flutter' no se reconoce como un comando` | Path mal configurado o terminal vieja | Revise la sección 2.2, cierre todas las terminales y abra una nueva (o reinicie la PC) |
| `flutter devices` solo muestra Windows, Chrome y Edge | El emulador no está encendido | `flutter emulators` y luego `flutter emulators --launch <Id>` |
| `No emulator found that matches 'Pixel_6_API_34'` | Usó un nombre de ejemplo | Use el `Id` exacto de la primera columna de `flutter emulators` |
| `No supported devices found with name or id matching 'emulator-5554'` | El identificador no es el suyo o el emulador aún está arrancando | Espere a ver la pantalla de inicio, ejecute `flutter devices` y use el identificador mostrado |
| `Package ndk not found` / `NDK … not installed` | Falta el NDK de Android | Android Studio → SDK Manager → **SDK Tools** → marque **Show Package Details** → **NDK (Side by side)** → marque la versión que indica el error → **Apply**. Luego `flutter clean` y `flutter run` |
| `Android license status unknown` o `licenses not accepted` | Licencias de Android pendientes | PowerShell como administrador: `flutter doctor --android-licenses` y `y` + Enter a cada pregunta; si no hay preguntas, revise `flutter doctor -v` |
| `cmdline-tools component is missing` | Falta el componente de línea de comandos | SDK Manager → SDK Tools → **Android SDK Command-line Tools (latest)** |
| El emulador queda en pantalla negra o muy lento | Poca RAM o virtualización apagada | Cierre otros programas; en el emulador haga *Cold Boot Now* (Device Manager → ⋮ → Cold Boot Now). Active la virtualización (VT-x/AMD-V) en la BIOS si el emulador no inicia |
| `HAXM`/`Hyper-V`/`virtualización` | Windows necesita habilitar la virtualización | Active en Windows: *Características de Windows → Plataforma de máquina virtual* y *Plataforma del hipervisor de Windows*; reinicie |
| La compilación es muy lenta | Es normal la primera vez | Espere hasta 15 minutos; las siguientes veces tarda segundos |
| `Gradle` se queda trabajando mucho tiempo | Descargando dependencias | Revise que tenga internet y espere |
| `Waiting for another flutter command to release the startup lock` | Otro comando Flutter está abierto | Cierre otras terminales o espere; luego repita |
| `git` pide usuario y contraseña | Repositorio privado | Inicie sesión con su cuenta de GitHub en la ventana que se abre |
| La app falla al abrir la cámara | No dio permiso o la cámara virtual no está configurada | Dé el permiso en *Ajustes del emulador → Apps → su app → Permisos*; configure *Extended controls → Camera* |
| Los archivos que arrastré no aparecen | Se guardan en *Descargas* | Use la app *Files* del emulador o el selector de archivos de la app → *Descargas* |
| `Error: Unable to find git in your PATH` | Git no está instalado o no está en el Path | Reinstale Git (sección 2.1) y abra una terminal nueva |

# 12. Reutilizar este manual con otra aplicación Flutter

Todos los programas de las secciones 2 y 5 se instalan **una sola vez**. Para una aplicación nueva solo repita:

1. **Descargar el código** (sección 3), cambiando el enlace por el de la nueva app:

```powershell
cd C:\proyectos
git clone https://github.com/USUARIO/NOMBRE-DEL-REPOSITORIO.git
cd NOMBRE-DEL-REPOSITORIO
```

   Si el desarrollador indica una *rama* específica, agregue `git checkout NOMBRE-DE-LA-RAMA`.

2. **Abrir la carpeta** que contiene `pubspec.yaml` en VS Code (sección 4) y ejecutar `flutter pub get`.

3. **Encender el emulador** (sección 6) y **ejecutar** (sección 7) con `flutter run -d IDENTIFICADOR`.

4. **Probar y anotar** (secciones 8 y 9) y **actualizar** con `git pull` (sección 10).

**Hoja de datos de esta computadora** (complete una vez y consérvela):

| Dato | Valor |
|---|---|
| Carpeta de Flutter | `C:\src\flutter` |
| Carpeta de proyectos | `C:\proyectos` |
| Nombre (`Id`) de mi emulador | ____________________ |
| Identificador del emulador (flutter devices) | ____________________ |
| Cuenta de GitHub usada | ____________________ |

# 13. Resumen de una página (cuando ya instaló todo)

| Paso | Dónde | Comando o acción |
|---|---|---|
| 1 | VS Code | Archivo → Abrir carpeta → `C:\proyectos\Factura\spec_af_inventario` |
| 2 | Terminal de VS Code | `git pull` *(si hay cambios nuevos)* |
| 3 | Terminal | `flutter pub get` |
| 4 | Terminal | `flutter emulators --launch Pixel_6` *(use su Id)* |
| 5 | Esperar | Ver la pantalla de inicio del celular virtual (1-3 min) |
| 6 | Terminal | `flutter devices` *(anote el identificador)* |
| 7 | Terminal | `flutter run -d emulator-5554` *(use el suyo)* |
| 8 | Emulador | Probar la app y anotar cambios |
| 9 | Terminal | `q` para salir |
