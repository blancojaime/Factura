# Genera la presentación de capacitación (PPTX). Uso: python3 build_pptx.py salida.pptx
import sys, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'img'); ESC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'manuales', 'escudo.png')
NAVY = RGBColor(0x16,0x45,0x7A); DARK = RGBColor(0x0F,0x2F,0x57); LIGHT = RGBColor(0xF2,0xF6,0xFB); GRAY = RGBColor(0x55,0x65,0x75); GREEN = RGBColor(0x1F,0x6F,0x3D); ORANGE = RGBColor(0xC2,0x41,0x0C); GOLD = RGBColor(0xF5,0xB4,0x00); WHITE = RGBColor(255,255,255); RED = RGBColor(0xC0,0x39,0x2B); PURPLE = RGBColor(0x3F,0x3D,0x9A); TEAL = RGBColor(0x0F,0x76,0x6E)
prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5); BL = prs.slide_layouts[6]
N = [0]
def tb(s, x, y, w, h, text, size=18, bold=False, color=GRAY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font='Calibri'):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); f = t.text_frame; f.word_wrap = True; f.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, l in enumerate(lines):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph(); p.alignment = align
        r = p.add_run(); r.text = l; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = font
    return t
def box(s, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h)); b.fill.solid(); b.fill.fore_color.rgb = fill
    if line: b.line.color.rgb = line; b.line.width = Pt(1.5)
    else: b.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: b.adjustments[0] = 0.08
    b.shadow.inherit = False; return b
def slide(titulo, notas, fondo=WHITE, num=True, banda=True):
    s = prs.slides.add_slide(BL); N[0] += 1
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = fondo
    if banda:
        box(s, 0, 0, 13.333, 1.05, NAVY, shape=MSO_SHAPE.RECTANGLE); tb(s, 0.5, 0.12, 11.4, 0.8, titulo, 30, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
        if os.path.exists(ESC): s.shapes.add_picture(ESC, Inches(12.25), Inches(0.1), height=Inches(0.85))
    if num: tb(s, 12.4, 7.05, 0.8, 0.35, str(N[0]), 12, False, GRAY, PP_ALIGN.RIGHT)
    tb(s, 0.5, 7.05, 8, 0.35, 'Sistema de Correspondencia — Capacitación', 11, False, RGBColor(0x8A,0x97,0xA6))
    s.notes_slide.notes_text_frame.text = notas
    return s
def foto(s, f, x, y, w, h, marco=True, maxr=None):
    path = os.path.join(IMG, f); im = Image.open(path).convert('RGB'); iw, ih = im.size
    mr = maxr if maxr else (h / w * 1.05)
    if ih > iw * mr and f.startswith(('pa-', 'pb-')):
        y0 = {'pa-05-derivado.jpg': 330}.get(f, 0); im = im.crop((0, y0, iw, min(ih, y0 + int(iw * mr)))); path = '/tmp/crop_' + f.replace('.jpg', '.png'); im.save(path); iw, ih = im.size
    r = min(w / iw, h / ih); pw, ph = iw * r, ih * r
    px = x + (w - pw) / 2; py = y + (h - ph) / 2
    if marco: box(s, px - 0.05, py - 0.05, pw + 0.1, ph + 0.1, RGBColor(0xC5,0xD3,0xE3), shape=MSO_SHAPE.RECTANGLE)
    return s.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))
def pasos(s, items, x, y, w, size=18, gap=0.78, col=NAVY):
    for i, t in enumerate(items):
        o = box(s, x, y + i * gap, 0.5, 0.5, col, shape=MSO_SHAPE.OVAL); f = o.text_frame; f.paragraphs[0].alignment = PP_ALIGN.CENTER; r = f.paragraphs[0].add_run(); r.text = str(i + 1); r.font.size = Pt(18); r.font.bold = True; r.font.color.rgb = WHITE
        tb(s, x + 0.65, y + i * gap - 0.05, w - 0.65, gap, t, size, False, RGBColor(0x1D,0x2B,0x3A), anchor=MSO_ANCHOR.TOP)
def tarjeta(s, x, y, w, h, titulo, texto, color, icono=''):
    box(s, x, y, w, h, WHITE, RGBColor(0xD5,0xDD,0xE8)); box(s, x, y, w, 0.12, color, shape=MSO_SHAPE.RECTANGLE)
    tb(s, x + 0.2, y + 0.25, w - 0.4, 0.9, (icono + ' ' if icono else '') + titulo, 20, True, color); tb(s, x + 0.2, y + 1.1, w - 0.4, h - 1.2, texto, 15, False, GRAY)
def callout(s, x, y, w, h, texto, fill=RGBColor(0xFF,0xF4,0xD6), color=RGBColor(0x6B,0x4E,0x00), size=16):
    box(s, x, y, w, h, fill, GOLD); tb(s, x + 0.2, y + 0.05, w - 0.4, h - 0.1, texto, size, True, color, anchor=MSO_ANCHOR.MIDDLE)

# ---- 1 Portada
s = prs.slides.add_slide(BL); N[0] += 1; s.background.fill.solid(); s.background.fill.fore_color.rgb = DARK
if os.path.exists(ESC): s.shapes.add_picture(ESC, Inches(5.9), Inches(0.7), height=Inches(1.9))
tb(s, 1, 2.8, 11.3, 0.6, 'SISTEMA DE CORRESPONDENCIA', 22, True, RGBColor(0xB9,0xC9,0xDC), PP_ALIGN.CENTER)
tb(s, 1, 3.4, 11.3, 1.6, 'Capacitación práctica: así se trabaja con el sistema', 44, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
tb(s, 1, 5.2, 11.3, 1.0, ['Caso A: el Alcalde deriva y recibe respuestas de distintos cargos', 'Caso B: un proveedor entrega una solicitud de pago en Ventanilla'], 22, False, RGBColor(0xDD,0xE6,0xF0), PP_ALIGN.CENTER)
tb(s, 1, 6.7, 11.3, 0.5, 'Gobierno Autónomo Municipal · Datos de demostración con los cargos y nombres de la entidad', 14, False, RGBColor(0x9F,0xB3,0xC8), PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = 'Bienvenida. Explique que verán dos casos reales y sencillos con los cargos de la entidad. Los datos (proveedor, montos, trámites) son de demostración; los cargos y nombres de los funcionarios son los de la entidad. Duración sugerida: 60 a 75 minutos con preguntas.'

# ---- 2 Problema
s = slide('¿Por qué un sistema de correspondencia?', 'Pregunte al público: ¿cuántas veces se perdió una nota? ¿cuántas veces preguntaron "¿dónde está mi trámite?" y nadie supo responder? Aquí está el problema de fondo: con papel no hay rastro.')
for i, (t, x, c) in enumerate([('Se pierde', 'Una nota se traspapela o se queda en un escritorio y nadie lo sabe.', RED), ('No se sabe dónde está', 'Hay que preguntar de oficina en oficina para saber quién la tiene.', ORANGE), ('Demora', 'Se lleva en mano, se espera al funcionario, se repiten copias.', GOLD), ('Sin prueba', 'No queda constancia de cuándo se entregó ni de quién la recibió.', PURPLE)]):
    tarjeta(s, 0.5 + i * 3.1, 1.5, 2.9, 3.2, t, x, c)
callout(s, 0.5, 5.2, 12.3, 1.3, 'Con el sistema: cada trámite tiene un número (NUR), una hoja de ruta, y se sabe en todo momento DÓNDE está y QUIÉN lo tuvo antes.', size=20)

# ---- 3 Ventajas
s = slide('Seis ventajas de usar el sistema', 'Repase cada ventaja con un ejemplo: la que más valora el público suele ser saber dónde está el trámite sin salir del escritorio.')
V = [('Rápido', 'Un clic envía el documento; llega al instante.', GREEN, '⚡'), ('Seguro', 'Cada persona tiene su usuario; todo queda registrado.', NAVY, '🔒'), ('Trazable', 'Se ve el recorrido completo y los días en cada puesto.', PURPLE, '🧭'), ('Ordenado', 'Archivos digitales junto al trámite, en carpetas.', TEAL, '🗂'), ('Menos papel', 'Se imprime solo lo necesario: hoja de ruta y cargos.', ORANGE, '🌿'), ('Transparente', 'El ciudadano consulta su trámite con NUR y código.', RED, '📱')]
for i, (t, x, c, ic) in enumerate(V): tarjeta(s, 0.5 + (i % 3) * 4.15, 1.4 + (i // 3) * 2.85, 3.95, 2.6, t, x, c, ic)

# ---- 4 Conceptos
s = slide('Cuatro palabras que vamos a usar', 'Cuide que todos entiendan estos cuatro conceptos antes de empezar: son la base de los dos casos. Muestre el ejemplo en pantalla si lo desea.')
C4 = [('NUR', 'Número único del trámite.\nEj.: GAME/2026-00001\nNo cambia nunca.', NAVY), ('CITE', 'Número oficial de cada documento.\nEj.: INS/GAME/DAM Nº 0001/2026', PURPLE), ('Hoja de ruta', 'La “ficha de viaje” del trámite: por quién pasó, cuándo y con qué instrucción.', TEAL), ('Código de control', 'Clave de 6 caracteres. Con el NUR permite al ciudadano consultar su trámite.', ORANGE)]
for i, (t, x, c) in enumerate(C4): tarjeta(s, 0.5 + i * 3.1, 1.5, 2.9, 3.6, t, x, c)
tb(s, 0.5, 5.4, 12.3, 1.2, ['Derivar = enviar el trámite a otra persona (oficial o en copia).', 'Proveído = la instrucción escrita al derivar: “Para su atención…”.'], 20, False, RGBColor(0x1D,0x2B,0x3A))

# ---- 5 Pantalla
s = slide('El sistema: su nombre y su cargo siempre a la vista', 'Muestre la esquina superior derecha: siempre se ve quién ha ingresado. Mencione el menú: Inicio, Bandeja, Documentos, Hojas de Ruta, Seguimiento, Reportes.')
foto(s, 'pa-00-inicio-alcalde.jpg', 0.5, 1.3, 8.2, 5.6)
pasos(s, ['Arriba a la derecha: nombre y cargo de quien trabaja.', 'Menú: Bandeja, Documentos, Hojas de Ruta, Seguimiento.', 'Entrada = lo que llegó. Pendientes = lo que debo atender.'], 9.0, 1.7, 4.0, 18, 1.5)

# ---- 6 Tipos
s = slide('Cada tipo de documento tiene su color', 'Los colores ayudan a reconocer el tipo sin leer: informe azul marino, carta vino, circular verde, instructivo ocre, etc. Es una ayuda visual formal.')
foto(s, 'pa-01-tipos.jpg', 0.5, 1.3, 8.3, 5.6); pasos(s, ['Elija la tarjeta del tipo que necesita.', 'El color se mantiene en el formulario, en las listas y al imprimir.', 'El número de CITE se genera solo.'], 9.1, 1.8, 3.9, 18, 1.5)

# ---- 7 Caso A presentación
s = slide('CASO A · El Alcalde deriva y recibe respuestas', 'Presente la situación: el Alcalde quiere construir una sala comunal en Collo Collo. Necesita saber si hay plata (finanzas y presupuesto) y si el convenio es legalmente correcto (jurídico). Son 6 derivaciones oficiales, ida y vuelta, más una copia.', LIGHT)
tb(s, 0.5, 1.3, 12.3, 0.9, 'Situación: construir una sala comunal en Collo Collo (inversión estimada Bs 153.000). ¿Hay presupuesto? ¿Es legal el convenio?', 20, True, NAVY)
rows = [('Alcalde', 'ALCALDE (SA) MUNICIPAL', 'Yujra Coronado Vicente', NAVY), ('Secretario Administrativo Financiero', 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO', 'Campero Vino Jhonny', PURPLE), ('Jefe de Planificación y Presupuestos', 'JEFE DE UNIDAD DE PLANIFICACION Y PRESUPUESTOS', 'Valencia Mamani Nelzon', TEAL), ('Director Jurídico', 'DIRECTOR (A) JURIDICO', 'Albarracín Troche Anadeiska', RGBColor(0x8B,0x1E,0x3F)), ('Secretario de Obras Públicas (copia)', 'SECRETARIO MUNICIPAL DE OBRAS PUBLICAS', 'Apaza Cocarico José Gonzalo', RGBColor(0xA1,0x62,0x07))]
for i, (r, c, n, col) in enumerate(rows):
    y = 2.35 + i * 0.88; box(s, 0.5, y, 12.3, 0.78, WHITE, RGBColor(0xD5,0xDD,0xE8)); box(s, 0.5, y, 0.18, 0.78, col, shape=MSO_SHAPE.RECTANGLE); tb(s, 0.85, y + 0.05, 4.2, 0.7, r, 17, True, col, anchor=MSO_ANCHOR.MIDDLE); tb(s, 5.0, y + 0.05, 5.0, 0.7, c, 13, False, GRAY, anchor=MSO_ANCHOR.MIDDLE); tb(s, 9.9, y + 0.05, 2.8, 0.7, n, 15, True, RGBColor(0x1D,0x2B,0x3A), anchor=MSO_ANCHOR.MIDDLE)

# ---- 8 Mapa A
s = slide('Caso A · El recorrido en un vistazo', 'Siga las flechas numeradas con el público. Cada número es una derivación. Destaque las dos vueltas: la certificación vuelve al Secretario, y el informe del Secretario vuelve al Alcalde.')
foto(s, 'dg-mapa-A.png', 0.4, 1.2, 12.5, 5.7, False)

# ---- Pasos caso A
def paso(titulo, notas, imgs, textos, extra=None):
    s = slide(titulo, notas)
    if len(imgs) == 1:
        foto(s, imgs[0], 0.5, 1.25, 8.0, 5.7); pasos(s, textos, 8.8, 1.5, 4.2, 17, min(1.3, 4.3 / max(1, len(textos))))
    else:
        foto(s, imgs[0], 0.4, 1.3, 6.2, 4.6); foto(s, imgs[1], 6.8, 1.3, 6.2, 4.6); pasos(s, textos, 0.6, 6.0, 12.2, 15, 0.0) if False else tb(s, 0.5, 6.0, 12.3, 1.0, textos, 16, False, RGBColor(0x1D,0x2B,0x3A))
    if extra: callout(s, 8.8, 6.1, 4.2, 0.8, extra, size=13)
    return s
paso('A1 · El Alcalde crea el documento', 'El Alcalde elige el tipo Instructivo (color ocre), el destinatario, escribe la referencia y el contenido. Todo en una sola pantalla.', ['pa-02-crear.jpg'], ['Elige el tipo: Instructivo.', 'Elige el destinatario: el Secretario Administrativo Financiero.', 'Escribe la referencia y el contenido.', 'Pulsa Guardar.'])
paso('A2 · El sistema entrega los números', 'Destaque: el sistema da el NUR y el CITE automáticamente; no hay que numerar a mano ni llevar un cuaderno.', ['pa-03-creado.jpg'], ['NUR: el número del trámite.', 'CITE: el número oficial del documento.', 'Desde aquí se deriva y se adjuntan archivos.'], 'Nada de numerar a mano.')
paso('A3 · Derivar con instrucción, urgencia y archivo', 'Aquí está la nueva función: adjuntar archivos digitales al derivar. El Alcalde adjunta la planilla de costos en PDF, escribe el proveído y marca urgente.', ['pa-04-derivar.jpg'], ['Destinatario y acción.', 'Archivo digital (PDF, Word, Excel, imágenes).', 'Proveído: la instrucción.', 'Urgente: el destinatario lo verá con etiqueta roja.', 'Derivar oficial.'], 'Nuevo: se pueden adjuntar archivos al derivar.')
paso('A4 · Una derivación oficial y una copia', 'La derivación oficial es para quien debe atender el trámite; la copia solo para conocimiento. Aquí el Secretario de Obras recibe copia.', ['pa-05-derivado.jpg'], ['Oficial: quien debe responder.', 'Copia: solo se entera.', 'Si se equivoca, puede cancelar antes de que lo reciban.'])
paso('A5 · El Secretario recibe', 'El Secretario ve la etiqueta URGENTE y el archivo adjunto, y pulsa Recepcionar. El sistema anota fecha y hora de recepción.', ['pa-06-entrada-smaf.jpg'], ['Etiqueta Urgente.', 'Archivo adjunto de esta derivación.', 'Recepcionar: queda constancia de la hora.'])
paso('A6 · El Secretario pide la certificación', 'El Secretario deriva a Planificación y Presupuestos pidiendo la certificación presupuestaria. Sin papel ni traslado a mano.', ['pa-07-smaf-deriva.jpg'], ['Elige a Planificación y Presupuestos.', 'Escribe qué necesita.', 'Deriva oficial.'])
s = paso('A7 · Planificación responde con el mismo NUR', 'Explique: al responder se conserva el mismo NUR; así todo queda unido en un solo trámite. Tipo de documento: Certificación (gris pizarra).', ['pa-08-pendientes-plan.jpg', 'pa-09-certificacion.jpg'], 'Pendientes con semáforo (verde, amarillo, rojo) → Generar respuesta → la certificación mantiene el mismo NUR.')
s = paso('A8 · La certificación vuelve con su archivo', 'El Jefe de Planificación adjunta el PDF de la certificación y lo devuelve al Secretario; este arma su informe y lo remite al Alcalde.', ['pa-10-plan-devuelve.jpg', 'pa-11-informe-smaf.jpg'], 'Ida y vuelta: Planificación adjunta el PDF y devuelve; el Secretario redacta su informe de disponibilidad financiera.')
s = paso('A9 · El Alcalde recibe y pide revisión legal', 'El Alcalde recibe el informe con la certificación adjunta. Lo siguiente es la revisión legal del convenio, con el borrador adjunto.', ['pa-12-entrada-alcalde.jpg', 'pa-13-alcalde-juridico.jpg'], 'El informe llega con el archivo; el Alcalde deriva al Director Jurídico adjuntando el borrador de convenio.')
paso('A10 · El Director Jurídico emite su informe', 'Informe Legal (color violeta). Se responde sobre el mismo trámite y se devuelve al Alcalde.', ['pa-14-informe-legal.jpg'], ['Generar respuesta: Informe Legal.', 'Mismo NUR del trámite.', 'Derivar de vuelta al Alcalde.'])
paso('A11 · El Alcalde archiva en una carpeta', 'Con el trámite concluido se archiva en una carpeta (por ejemplo, Proyectos 2026). Siempre se puede desarchivar.', ['pa-15-archivar.jpg'], ['Marcar el trámite y pulsar Archivar.', 'Nombre de la carpeta y observación.', 'Se puede desarchivar si hace falta.'])
paso('A12 · Seguimiento: todo el recorrido registrado', 'Muestre el valor de la trazabilidad: quién, cuándo, con qué instrucción y con qué archivos. Esto reemplaza decenas de llamadas preguntando “¿dónde está?”.', ['pa-16-seguimiento.jpg'], ['Datos del trámite y código de control.', 'Cada paso: de quién, a quién, acción, proveído y archivos.', 'Fechas de envío y de recepción.'])
s = slide('Caso A · Resultado', 'Cierre del caso A. Los tiempos son de la demostración, pero muestran la idea: todo quedó registrado y sin perder papeles.', LIGHT)
for i, (n, t, c) in enumerate([('6', 'derivaciones oficiales (ida y vuelta) + 1 copia', NAVY), ('4', 'documentos del trámite: Instructivo, Certificación, Informe e Informe Legal', PURPLE), ('4', 'archivos digitales adjuntados al derivar', TEAL), ('1', 'solo NUR para seguir todo el trámite', ORANGE)]):
    box(s, 0.5 + i * 3.1, 1.6, 2.9, 3.0, WHITE, RGBColor(0xD5,0xDD,0xE8)); tb(s, 0.5 + i * 3.1, 1.75, 2.9, 1.3, n, 64, True, c, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE); tb(s, 0.7 + i * 3.1, 3.1, 2.5, 1.5, t, 15, False, GRAY, PP_ALIGN.CENTER)
callout(s, 0.5, 5.1, 12.3, 1.4, 'Sin perder un papel, sin preguntar “¿dónde está?” y con prueba de cada paso: quién, cuándo y con qué archivo.', size=22)

# ---- Caso B
s = slide('CASO B · Un proveedor entrega una solicitud de pago', 'Situación: Don Marcelo, de la Ferretería Altiplano, trae a Ventanilla una nota solicitando el pago de una factura por materiales entregados, con la factura. Ventanilla lo registra, le da su comprobante y su código de control, y el trámite viaja hasta el pago.', LIGHT)
tb(s, 0.5, 1.3, 12.3, 0.9, 'Situación: la Ferretería Altiplano S.R.L. entrega una nota CE-0381/2026 solicitando el pago de la factura N° 1234 por Bs 18.450,00.', 20, True, NAVY)
rowsB = [('Proveedor (tercero)', 'Ferretería Altiplano S.R.L.', 'Marcelo Quispe Choque (dato ficticio)', RGBColor(0xA1,0x62,0x07)), ('Ventanilla', 'RESPONSABLE DE ARCHIVO', 'Lucas Gironda Elizabeth Goldy', ORANGE), ('Secretario Administrativo Financiero', 'SECRETARIO MUNICIPAL ADMINISTRATIVO FINANCIERO', 'Campero Vino Jhonny', PURPLE), ('Responsable de Almacenes', 'RESPONSABLE DE ALMACENES', 'Pinto Narvaez Macgyver', TEAL), ('Director Administrativo Financiero', 'DIRECTOR (A) ADMINISTRATIVO FINANCIERO', 'Chuca Ordoñez Edwin Tony', NAVY)]
for i, (r, c, n, col) in enumerate(rowsB):
    y = 2.35 + i * 0.88; box(s, 0.5, y, 12.3, 0.78, WHITE, RGBColor(0xD5,0xDD,0xE8)); box(s, 0.5, y, 0.18, 0.78, col, shape=MSO_SHAPE.RECTANGLE); tb(s, 0.85, y + 0.05, 4.2, 0.7, r, 17, True, col, anchor=MSO_ANCHOR.MIDDLE); tb(s, 5.0, y + 0.05, 5.0, 0.7, c, 13, False, GRAY, anchor=MSO_ANCHOR.MIDDLE); tb(s, 9.9, y + 0.05, 2.8, 0.7, n, 15, True, RGBColor(0x1D,0x2B,0x3A), anchor=MSO_ANCHOR.MIDDLE)
s = slide('Caso B · El recorrido de la solicitud de pago', 'Siga el recorrido: Ventanilla registra y entrega comprobante; el Secretario pide la conformidad de almacén; vuelve; el Director tramita el pago y se archiva. El proveedor puede consultar en cualquier momento desde su celular.')
foto(s, 'dg-mapa-B.png', 0.4, 1.3, 12.5, 5.4, False)
paso('B1 · Ventanilla registra la nota del proveedor', 'Formulario de cuatro secciones de colores: remitente, documento, derivación y observaciones. Se escanean la nota y la factura como archivos digitales.', ['pb-01-ventanilla.jpg'], ['1. Quién trae la nota (y su celular).', '2. Qué documento es, fojas, anexos y referencia.', '3. A quién se deriva; se suben los escaneos.', '4. Registrar y derivar.'], 'Se pueden adjuntar los escaneos.')
paso('B2 · Comprobante con escudo y código QR', 'El cargo se entrega al proveedor: lleva el NUR, el código de control y el QR con los datos de recepción. Dos etiquetas se pegan en la nota original.', ['pb-03-cargo.jpg', 'pb-02-registrado.jpg'], 'Cargo de recepción con escudo, NUR, código de control y QR. Etiquetas para la nota original. Registro exitoso.')
paso('B3 · Sello QR sobre la copia de la nota', 'La encargada marca con casillas dónde hay espacio libre en la copia y el sistema imprime solo el sello (escudo + NUR + QR + fecha) en esa posición.', ['pb-04-sello-form.jpg', 'pb-05-sello-sobre-copia.jpg'], 'Se eligen las casillas de posición (arriba, medio, abajo, derecha o izquierda). Se imprime solo el sello sobre la copia que se devuelve al proveedor.')
paso('B4 · Se pide la conformidad de almacén', 'El Secretario recibe y deriva a Almacenes para verificar que los materiales ingresaron. Almacenes responde con una certificación de conformidad.', ['pb-06-smaf-deriva.jpg', 'pb-08-conformidad.jpg'], 'El Secretario pide verificar el ingreso de materiales; Almacenes emite la conformidad y adjunta el acta.')
paso('B5 · El proveedor consulta desde su celular', 'Sin usuario ni clave: solo NUR y código de control. Ve en qué oficina está su trámite (oficina y cargo; nunca nombres de personas ni el contenido).', ['pb-07-consulta-en-almacen.jpg'], ['Ingresa el NUR y el código de control.', 'Ve dónde está el trámite ahora.', 'Ve todo el recorrido y los días en cada puesto.'], 'Privacidad: solo oficinas y cargos.')
paso('B6 · Pago tramitado y trámite archivado', 'Cuando el Director tramita el pago y archiva, el proveedor ve en su consulta “Concluido / archivado”. No tuvo que llamar ni ir a preguntar.', ['pb-09-consulta-concluido.jpg'], ['Estado: Concluido / archivado.', 'Trazabilidad completa.', 'Todo desde un celular, a cualquier hora.'])
paso('B7 · Vista interna del seguimiento', 'Internamente el seguimiento muestra además los nombres, los proveídos y los archivos de cada derivación.', ['pb-10-seguimiento.jpg'], ['Internos: ven nombres, proveídos y archivos.', 'El ciudadano: solo oficinas y cargos.'])

# ---- Antes vs ahora
s = slide('Antes y ahora', 'Resuma: la diferencia no es tecnología por tecnología; es tener control, rapidez y prueba. Los tiempos son referenciales: cada entidad los medirá.', LIGHT)
filas = [('', 'Antes (papel)', 'Ahora (sistema)'), ('Numeración', 'Cuaderno, a mano', 'Automática: NUR y CITE'), ('Envío', 'Se lleva en mano', 'Un clic, llega al instante'), ('¿Dónde está?', 'Preguntar de oficina en oficina', 'Seguimiento en pantalla'), ('Archivos', 'Fotocopias y carpetas', 'Adjuntos digitales en el trámite'), ('Constancia', 'Firma en un cuaderno', 'Fecha y hora automáticas'), ('Ciudadano', 'Viene a preguntar', 'Consulta con NUR + código'), ('Respaldo', 'No existe', 'Copia de seguridad diaria')]
for i, f in enumerate(filas):
    y = 1.3 + i * 0.68
    for j, (t, x, w) in enumerate(zip(f, [0.5, 3.6, 8.2], [3.0, 4.5, 4.6])):
        if i == 0: box(s, x, y, w, 0.6, NAVY if j else LIGHT); tb(s, x + 0.1, y, w - 0.2, 0.6, t, 17, True, WHITE, anchor=MSO_ANCHOR.MIDDLE)
        else: box(s, x, y, w, 0.6, WHITE if j != 2 else RGBColor(0xE8,0xF5,0xEC), RGBColor(0xD5,0xDD,0xE8)); tb(s, x + 0.1, y, w - 0.2, 0.6, t, 16, j == 0, GREEN if j == 2 else (RED if j == 1 else NAVY), anchor=MSO_ANCHOR.MIDDLE)

# ---- Reglas de oro
s = slide('Reglas de oro', 'Cierre práctico: seis reglas que evitan casi todos los problemas.')
pasos(s, ['Mire siempre arriba a la derecha: ¿trabajo con mi propio usuario?', 'Anote el NUR de todo trámite importante.', 'Nunca preste su clave.', 'Antes de derivar, revise a quién y con qué proveído.', 'Si se equivoca, cancele la derivación antes de que la reciban.', 'Archive lo concluido: la bandeja Pendientes debe quedar ordenada.'], 0.8, 1.5, 11.5, 22, 0.88)

# ---- Soporte
s = slide('Para seguir aprendiendo', 'Indique dónde encontrar los materiales y a quién acudir. Anime a practicar con los usuarios de demostración antes de usar el sistema en serio.', LIGHT)
for i, (t, x, c) in enumerate([('Manual de Capacitación', 'Cuaderno paso a paso con ejemplos para principiantes.', NAVY), ('18 videos', 'Cada tarea en 1 a 2 minutos, con voz y subtítulos.', PURPLE), ('Manual de Pruebas', 'Lista de casos para comprobar que todo funciona.', TEAL), ('Soporte', 'Responsable del sistema en la entidad y hoja de problemas.', ORANGE)]): tarjeta(s, 0.5 + i * 3.1, 1.6, 2.9, 3.4, t, x, c)
callout(s, 0.5, 5.4, 12.3, 1.2, 'Practique primero con datos de prueba. Equivocarse al practicar es parte de aprender.', size=22)
s = prs.slides.add_slide(BL); N[0] += 1; s.background.fill.solid(); s.background.fill.fore_color.rgb = DARK
if os.path.exists(ESC): s.shapes.add_picture(ESC, Inches(5.9), Inches(1.0), height=Inches(1.9))
tb(s, 1, 3.4, 11.3, 1.2, '¡Gracias!', 60, True, WHITE, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE); tb(s, 1, 4.9, 11.3, 1.0, ['Menos papel, más control y mejor atención al ciudadano.', '¿Preguntas?'], 24, False, RGBColor(0xDD,0xE6,0xF0), PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = 'Abra espacio de preguntas. Ofrezca una práctica guiada con los usuarios de demostración.'
prs.save(sys.argv[1]); print('slides:', len(prs.slides))
