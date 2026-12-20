// Carga jsPDF solo cuando se usa (la app abre más rápido). El service worker lo deja guardado para usarlo sin internet.
const mod = () => import('./reportes')
export const pdfCierre = async (d, f) => (await mod()).pdfCierre(d, f)
export const pdfTraspaso = async (d, f) => (await mod()).pdfTraspaso(d, f)
export const compartirPdf = async (doc, n, o) => (await mod()).compartirPdf(doc, n, o)
