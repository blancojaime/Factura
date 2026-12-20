# JB-Activos Web (PWA)

Versión en línea de JB-Activos: varios inventariadores trabajan sobre una misma base (Supabase) desde el navegador o instalada como app.
Complementa a la app móvil (`spec_af_inventario/`): usa el mismo formato de paquetes (ZIP con `inventario.xlsx` + `fotos/`) y las mismas reglas de codificación (≤ 15 caracteres impresos).

* **Sin servidor (demo):** deje `config.js` vacío; los datos quedan en el navegador.
* **En línea:** ejecute `supabase/schema.sql` en un proyecto Supabase y complete `config.js` (URL + clave *anon*).
* **Manual completo:** `../jb-activos-web-docs/MANUAL_APLICACION_WEB_JB_ACTIVOS.(pdf|docx|md)`.
* Sin paso de compilación: HTML + JS (módulos ES). Bibliotecas en `vendor/` (Supabase JS, JSZip, SheetJS, jsPDF + autoTable, qrcode-generator).
* Probar localmente: `python3 -m http.server 8000` dentro de esta carpeta y abrir `http://localhost:8000`.
