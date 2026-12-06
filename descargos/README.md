# Descargos Municipales (PWA)

Aplicación web instalable (Android y iPhone) para elaborar **descargos de Viáticos, Fondo en Avance y Fondo Rotativo** de municipios de Bolivia a partir de fotografías de los comprobantes.

- Fotografía la factura → el OCR (en el teléfono, sin internet) y el QR llenan NIT, N° de factura, CUF, fecha, proveedor y monto. El usuario solo revisa.
- Genera **PDF y Word**: formulario de descargo, informe de descargo y anexo fotográfico.
- Revisión automática en lenguaje sencillo (datos faltantes, facturas repetidas, fechas fuera de periodo, plazo, saldo a devolver/reembolso, boleta de depósito).
- Todos los datos quedan en el teléfono (IndexedDB). Copia de seguridad en JSON desde *Ajustes*.
- Sin compilación: HTML + JS puro. Librerías incluidas en `vendor/` (jsPDF, docx, Tesseract.js + idioma español) para que funcione sin internet.

## Publicar
Basta con servir la carpeta `descargos/` por **HTTPS** (GitHub Pages, Netlify, Cloudflare Pages o cualquier hosting). Abrir el enlace en el celular → «Instalar» / «Agregar a pantalla de inicio».
Prueba local: `python3 -m http.server 8765` dentro de `descargos/` y abrir `http://localhost:8765`.

## Importante: configuración por municipio
Las **tarifas de viáticos, porcentajes y plazos** que trae por defecto son **de ejemplo**. Cada municipio debe cargar en *Ajustes* su escala y plazos vigentes (reglamento específico) y marcar la casilla de confirmación.

## Estructura
`js/reglas.js` reglas y validaciones · `js/ocr.js` lectura de comprobantes · `js/docs.js` PDF/Word · `js/app.js` interfaz · `sw.js` modo sin conexión.
