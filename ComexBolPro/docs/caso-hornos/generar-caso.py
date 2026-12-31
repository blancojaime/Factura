import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "manual"))
from docgen import Manual
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "capturas")
def f(n): return os.path.join(C, n + ".png")

m = Manual("Caso práctico de importación",
           "10 hornos pizzeros a gas desde China hasta El Alto (La Paz): de la cotización al recojo en aduana, aplicado en COMEX JB",
           "1.0", "Diciembre 2026")
m.contenido(["Propósito, alcance y cómo leer este caso", "Resumen ejecutivo", "Contexto normativo y de mercado 2026 (con estado de verificación)",
 "Datos ficticios del caso", "Cronología completa: de la cotización al recojo", "Ejecución en COMEX JB, paso a paso (pantallas reales)",
 "Resultados financieros del caso", "Ventajas del software observadas en el caso", "Limitaciones y hallazgos del software", "Mejoras recomendadas (priorizadas)",
 "Lecciones prácticas para el importador", "Fuentes y datos no verificados", "Anexo: contenido de la Hoja SUMA exportada"])

m.h1("1. Propósito, alcance y cómo leer este caso")
m.p("Este documento simula una importación completa de **10 hornos pizzeros a gas** comprados a un fabricante de China y nacionalizados en la **Aduana Interior La Paz (El Alto)**, desde la cotización hasta el recojo de la mercancía. Su objetivo es **conocer las ventajas y las limitaciones del software COMEX JB** aplicándolo a un caso realista, con pantallas reales de cada registro.")
m.caja("Regla de honestidad.", "Los **nombres, NIT, números de documento y precios son ficticios**; los **procedimientos y las normas son los vigentes que pude consultar**. Cada dato lleva una etiqueta: **[REAL]** = verificado en fuente consultada; **[FUENTE SECUNDARIA]** = prensa, estudios jurídicos o portales no oficiales; **[SUPUESTO]** = inventado para el caso, anclado en rangos de mercado; **[SIN VERIFICAR]** = no se pudo confirmar y debe validarse con la Aduana o el despachante.")
m.bullets([
 "Las capturas son del programa real (versión 1.3.0, compilada para Windows). Se tomaron ejecutándolo con Wine sobre Linux, porque no dispongo de un Windows; en su computadora Windows la apariencia es equivalente, pero las tipografías pueden variar levemente.",
 "El reloj del equipo donde se tomaron las capturas marcaba **31/12/2026**. Por eso la bitácora y la pestaña Ruta muestran esa fecha de registro y no las fechas de la cronología del caso (ver limitación L-06).",
 "El Arancel completo en PDF no estaba disponible en el entorno de captura: la partida 8417.20.90.00 se registró a mano con la función «Nueva partida» (GA 0 %, tal como figuraba en el arancel cargado en pruebas anteriores, que no pude volver a contrastar con el original).",
 "Nada de esto reemplaza al despachante de aduana: la liquidación oficial la determina la Aduana Nacional."])

m.h1("2. Resumen ejecutivo")
m.tabla([["Concepto", "Resultado", "Estado"],
 ["Mercancía", "6 hornos a gas de 2 cámaras/4 bandejas + 4 hornos a gas de 1 cámara/2 bandejas (partida 8417.20.90.00)", "[SUPUESTO] / partida [SIN VERIFICAR] en el arancel oficial"],
 ["Valor FOB", "USD 9.640 (Bs 116.162,00 al TC 12,05)", "[SUPUESTO] anclado en mercado"],
 ["Flete + seguro + embalaje (Art. 8)", "USD 1.650 + 55 + 150", "[SUPUESTO]"],
 ["CIF frontera (valor en aduana)", "Bs 138.514,75", "Calculado por COMEX JB"],
 ["Gravamen Arancelario (GA)", "Bs 0,00 (0 %)", "Según arancel cargado a mano"],
 ["IVA importación (14,94 %)", "Bs 20.694,10", "Calculado; el contraste con la «DIM» coincide"],
 ["Gastos locales (ADA, almacenaje, transporte, otros)", "Bs 24.205,00", "[SUPUESTO]"],
 ["Costo nacionalizado total", "Bs 162.719,75 (factor de importación 1,4008)", "Calculado"],
 ["Costo promedio por horno", "Bs 16.271,98 (Bs 19.917,98 el de 2 cámaras; Bs 10.802,97 el de 1 cámara)", "Calculado"],
 ["Mejor escenario", "LCL (carga suelta) frente a contenedor de 20': el contenedor encarece cada horno en ≈ Bs 5.000", "Comparación en la pestaña Decisión"],
 ["Plazo total del caso", "14/09/2026 (cotización) a 15/12/2026 (levante y retiro): 92 días", "[SUPUESTO] basado en tránsitos usuales"]], anchos=[4.2, 8.3, 4.5])

m.h1("3. Contexto normativo y de mercado 2026")
m.p("Estos son los elementos externos que condicionan el caso. Se indican las fuentes al final del documento.")
m.tabla([["Tema", "Qué se aplicó en el caso", "Estado"],
 ["Tipo de cambio flexible", "Desde el 29/06/2026 el BCB publica un tipo de cambio de referencia diario (RD BCB 88/2026). Los valores usados (11,53 · 12,26 · 11,73 · 12,05 Bs/USD) se leyeron de la serie histórica 2026 del BCB.", "[REAL] valores BCB; regla exacta del TC que usa la Aduana en la DIM [SIN VERIFICAR]"],
 ["Medidas arancelarias", "D.S. 5646 (desde 06/07/2026: base del GA = valor de transacción + Art. 8 + 10 % de transporte y seguro hasta la frontera, y alícuota −5 puntos; IVA e ICE siguen sobre el CIF completo) y D.S. 5516 (GA 0 % hasta el 31/12/2026 para bienes del anexo).", "[REAL] texto D.S. 5646; anexos del D.S. 5516 no leídos [SIN VERIFICAR]"],
 ["Importador habitual", "Habitual: inscrito en el Padrón de Operadores de la Aduana (formulario F-170/F-171 según la fuente). No habitual: tope USD 2.000 FOB por despacho y USD 4.000 al año. Este caso (USD 9.640) exige ser habitual.", "[FUENTE SECUNDARIA]; monto de la garantía [SIN VERIFICAR]"],
 ["Registro Único del Importador (RUI)", "Registro ante el Viceministerio de Comercio Interno que se tramita con el certificado del Padrón de Importadores.", "[FUENTE SECUNDARIA]; vigencia 2026 [SIN VERIFICAR]"],
 ["ITF", "El Impuesto a las Transacciones Financieras fue eliminado por la Ley 1717/2026 (vigente desde 11/04/2026): no se incluyó costo por ITF en los pagos al exterior.", "[FUENTE SECUNDARIA]"],
 ["Certificación de aparatos a gas", "No se encontró un requisito específico verificable (ANH/IBMETRO) para hornos a gas comerciales. Debe consultarse antes de comprar; en COMEX JB se registraría en «Documento adicional» de la partida.", "[SIN VERIFICAR]"],
 ["Plazos aduaneros", "Pago de tributos en 3 días hábiles tras validar la DIM; depósito temporal 60 días; el manual indica DAM hasta 20 días tras el embarque marítimo.", "[FUENTE SECUNDARIA] / manual del usuario; DAM [SIN VERIFICAR]"],
 ["Mercado de los hornos", "Hornos de pizza a gas de cubierta desde China: FOB USD 242–2.605 (Alibaba 399–1.499). Flete marítimo contenedor 20' China-Chile ≈ USD 5.100–6.930, 25–45 días.", "[FUENTE SECUNDARIA]"]], anchos=[3.2, 9.8, 4.0], tam=9)

m.h1("4. Datos ficticios del caso")
m.tabla([["Dato", "Valor (ficticio)"],
 ["Importador", "HORNEANDO ALTO S.R.L. · NIT 1023456028 · Av. 6 de Marzo esq. Calle 5, Zona 16 de Julio, El Alto · Importador habitual"],
 ["Agencia despachante", "ADA Andina Logística S.A. · código de declarante ADA-0457"],
 ["Proveedor", "Foshan Sunrise Kitchen Equipment Co., Ltd. (Foshan, Guangdong, China)"],
 ["Mercancía A", "6 × horno de pizza a gas (GLP/GN) de 2 cámaras y 4 bandejas, acero inoxidable · modelo SK-GP24 · USD 1.180 c/u · 250 kg embalado c/u (1.500 kg)"],
 ["Mercancía B", "4 × horno de pizza a gas de 1 cámara y 2 bandejas · modelo SK-GP12 · USD 640 c/u · 150 kg c/u (600 kg)"],
 ["Totales", "10 bultos (cajas/jaulas de madera NIMF-15) · 2.100 kg brutos · ≈ 12 m³ · FOB USD 9.640"],
 ["Ruta", "Shenzhen/Guangzhou → Arica (Chile, con transbordo) → tránsito terrestre → Aduana Interior La Paz (El Alto)"],
 ["Partida arancelaria", "8417.20.90.00 «Hornos de panadería, pastelería o galletería · Los demás» (no eléctricos)"],
 ["Venta prevista", "Pizzerías y restaurantes de La Paz y El Alto; precio de mercado supuesto Bs 30.000 (c/IVA) por horno promedio"]], anchos=[3.5, 13.5])

m.h1("5. Cronología completa: de la cotización al recojo")
m.tabla([["Fecha", "Hito", "Paso de la Guía", "TC BCB"],
 ["14/09/2026", "Cotización y proforma del proveedor; consulta de clasificación con la ADA", "P-03 / P-04", "11,53"],
 ["21/09/2026", "Contrato de compra y confirmación de la proforma (Incoterm FOB)", "P-04", "—"],
 ["24/09/2026", "Pago del anticipo 30 % (USD 2.892) por transferencia SWIFT", "P-04", "12,26"],
 ["25/09–20/10", "Producción y pruebas en fábrica (≈ 25 días)", "P-05", "—"],
 ["21/10/2026", "Pago del saldo 70 % (USD 6.748) contra copia del B/L", "P-04", "11,73"],
 ["≈ 28/10/2026", "Embarque en Shenzhen (documento de embarque)", "P-05", "—"],
 ["≈ 12/11/2026", "Registro de la DAM en el sistema de la Aduana (antes del arribo)", "P-06", "—"],
 ["≈ 05/12/2026", "Arribo a Arica, desconsolidación y liberación", "P-06", "—"],
 ["≈ 09/12/2026", "Tránsito terrestre y entrega en depósito de la Aduana Interior La Paz; Parte de Recepción", "P-06 / P-07", "—"],
 ["10/12/2026", "DAV y DIM validadas en el sistema; TC de la DIM Bs 12,05", "P-08", "12,05"],
 ["11/12/2026", "Canal Amarillo (revisión documental); entrega del legajo", "P-09", "—"],
 ["14/12/2026", "Pago de tributos (IVA Bs 20.694,10) dentro de los 3 días hábiles", "P-09", "—"],
 ["15/12/2026", "Levante, pago de almacenaje, pase de salida y recojo de los 10 hornos", "P-10", "—"],
 ["Después", "Recepción en bodega, costeo real, crédito fiscal y facturación", "P-11", "—"]], anchos=[2.6, 9.4, 2.8, 2.2], tam=9)
m.caja("Observación.", "La fecha de levante (15/12/2026) cae antes del 31/12/2026, fin del beneficio del D.S. 5516. Si el arribo se hubiera retrasado después de esa fecha, el cálculo debería rehacerse con el GA vigente de la partida. Las fechas intermedias son **[SUPUESTO]** basadas en tránsitos usuales; no son plazos garantizados.")

m.h1("6. Ejecución en COMEX JB, paso a paso (pantallas reales)")
m.h2("Paso 1. Ingreso y creación del administrador (P-01)")
m.p("En el primer uso el programa pide crear el usuario administrador. Se registró a la responsable del caso (Carla Mamani Quispe, ficticia).")
m.figura(f("c01-login"), "Primer uso: creación del usuario administrador.", 7)
m.figura(f("c02-panel"), "Panel de control vacío: avisa que falta el arancel, el tipo de cambio y el perfil del importador.", 14)
m.h2("Paso 2. Perfil del importador (P-01 y P-02)")
m.p("En Configuración → Perfil del importador se cargaron razón social, NIT, domicilio y la agencia despachante, y se dejó el tipo **Habitual**, necesario porque el FOB (USD 9.640) supera el tope de USD 2.000 por despacho de un importador no habitual.")
m.figura(f("c03-perfil"), "Perfil del importador guardado.", 14)
m.h2("Paso 3. Tipos de cambio, UFV y parámetros (P-04)")
m.p("Se registraron los TC oficiales del BCB de las fechas que importan: cotización, pago de anticipo, pago de saldo y **fecha de la DIM**. El programa usa el TC vigente a la fecha de la operación. La UFV (Bs 3,3981 al 21/12/2026) permite expresar el valor en UFV. En Parámetros se fijó la tarifa de almacenaje (Bs 25 por tonelada y día) y 3 días sin cobro; estos dos valores son **[SUPUESTO]**.")
m.figura(f("c04-tipos-cambio"), "Tipos de cambio USD del BCB registrados por fecha.", 14)
m.figura(f("c05-ufv"), "UFV registrada.", 12)
m.figura(f("c06-parametros"), "Parámetros tributarios: IVA efectivo 14,94 %, alícuota máxima del GA, tarifa de almacenaje, márgenes.", 14)
m.h2("Paso 4. Clasificación arancelaria (P-03)")
m.p("Como el arancel oficial no estaba cargado, se usó Arancel → **Nueva partida** para registrar 8417209000 con GA 0 % y unidad «u». En un uso normal se importaría el PDF oficial y este paso no sería necesario.")
m.figura(f("c08-arancel-nueva-partida"), "Alta manual de la partida 8417209000.", 14)
m.figura(f("c09-arancel-partida-guardada"), "Partida guardada; el origen aparece como MANUAL.", 14)
m.h2("Paso 5. Creación de la operación")
m.p("Se creó la carpeta **IMP-2026-HA-001** con Incoterm FOB. El panel lateral lista las operaciones y a la derecha se completan las diez pestañas del expediente.")
m.figura(f("c10-nueva-importacion"), "Carpeta creada. Se ven los dos campos de entrada: número de carpeta e Incoterm.", 14)
m.h2("Paso 6. Mercancías: partida, ítems y costos de la operación")
m.p("El campo de partida busca por código o por nombre («hornos de panader…») y completa solo la descripción. Se cargaron dos ítems. El Valor, la Cantidad y el Peso bruto son por ítem. El flete (USD 1.650) y el seguro (USD 55) son **de la operación**, no del ítem: cada vez que se agrega un ítem el programa guarda los últimos valores digitados (ver L-04).")
m.figura(f("c11-selector-partida"), "Buscador de partidas con autocompletado.", 14)
m.figura(f("c12-item1-lleno"), "Ítem 1 listo para agregar: 6 hornos, USD 7.080, 1.500 kg, origen China.", 14)
m.figura(f("c15-items-calculados"), "Dos ítems registrados; la barra inferior informa «Liquidado: tributos Bs 18.227,73» antes del ajuste de valoración.", 14)
m.h2("Paso 7. Valoración aduanera (DAV)")
m.p("El cuestionario del Primer Método (valor de transacción) se responde marcando solo lo que ocurre. Como no hay vinculación, restricciones, condiciones ni reversión, el programa confirma que **el valor de transacción es aplicable**. En ajustes del Art. 8 se añadieron USD 150 de embalaje de exportación (jaulas NIMF-15 cobradas por separado, no incluidas en el precio FOB). El validador de precios no pudo comparar porque no hay historial: «Sin referencia».")
m.figura(f("v8-cuestionario-ok"), "Resultado verde: «Valor de transacción APLICABLE (Primer Método)».", 14)
m.figura(f("v5-guardada"), "Ajuste Art. 8 de USD 150 con su nota de sustento.", 14)
m.figura(f("v6-validador"), "Validador previo de precios: sin referencias históricas para la partida.", 14)
m.h2("Paso 8. Liquidación de tributos")
m.p("Con el TC de la fecha de la DIM (12,05) el programa arma el CIF: FOB 116.162,00 + flete 19.882,50 + seguro 662,75 + Art. 8 1.807,50 = **Bs 138.514,75**. Por D.S. 5646 la base del GA es menor, pero la alícuota de la partida es 0 %, por lo que el GA es cero y los tributos se reducen al **IVA de Bs 20.694,10**. El panel «Cómo se calculó» muestra las fórmulas por ítem y un aviso de respaldo bancario obligatorio cuando el FOB supera Bs 50.000.")
m.figura(f("c16-liquidacion"), "Liquidación: CIF, tributos y fórmulas por ítem.", 14)
m.h2("Paso 9. Costeo nacionalizado y precio sugerido")
m.p("En la sección 5 se anotaron los gastos en bolivianos: agencia despachante Bs 4.800, transporte interno Arica–El Alto Bs 9.800, otros gastos Bs 9.500 y 5 días en almacén (el botón «Estimar almacenaje» calculó Bs 105). El programa calcula el **costo nacionalizado Bs 162.719,75**, el factor de importación 1,4008, el costo unitario y el precio sugerido con margen del 30 % y IVA de venta 13 %. También informa el **flujo de caja** necesario para los tributos y gastos (Bs 44.899,10).")
m.figura(f("liq-s5c"), "Gastos de despacho, costo unitario y precio sugerido por ítem.", 14)
m.h2("Paso 10. Decisión: comparación de escenarios (P-04)")
m.p("En la pestaña Decisión se compararon tres ofertas para las 10 unidades, con gastos locales de Bs 24.500, precio de mercado supuesto de Bs 30.000 con IVA y margen objetivo de 15 %:")
m.tabla([["Escenario", "Incoterm", "Valor ofertado (USD)", "Flete (USD)", "Costo unitario (Bs)", "Margen"],
 ["C. CIF Arica cotizado por el proveedor", "CIF", "11.200", "0", "16.126,75", "39,3 %"],
 ["A. FOB LCL (carga suelta)", "FOB", "9.640", "1.650", "16.301,48", "38,6 %"],
 ["B. FOB contenedor de 20'", "FOB", "9.640", "5.800", "21.302,23", "19,8 %"]], anchos=[5.2, 1.8, 2.8, 2.0, 3.0, 2.2])
m.p("Lectura: el contenedor completo no se justifica para 12 m³; entre CIF y FOB-LCL la diferencia es solo de Bs 174,73 por horno (1 %), así que la decisión pasa a ser de **riesgo y servicio** (quién responde por el flete y el seguro hasta Arica), no de costo. El programa no sabe que un CIF a Arica y un FOB-LCL tienen gastos locales distintos: se asumió el mismo monto en los tres.")
m.figura(f("e1-decision-comparar"), "Comparación de escenarios; el programa marca el de menor costo unitario.", 14)
m.h2("Paso 11. Despacho: datos de la DIM, validación, canal y levante (P-06 a P-10)")
m.p("En Despacho se cargaron aduana de ingreso (Tambo Quemado, por tránsito desde Arica), aduana de destino (Aduana Interior La Paz), código del declarante, modalidad carretera, documento de embarque, MIC/DTA, 10 bultos, 2.100 kg, número de DAV y de DIM. El validador comparó el peso de los ítems con el del manifiesto (**OK**) y avisó dos faltantes: respaldo bancario (D.S. 772) y seis documentos del legajo.")
m.figura(f("d2-dim-validada"), "Datos de la DIM y validación previa con alertas.", 14)
m.p("Se asignó el **canal Amarillo** (revisión documental) y el programa generó la lista de control correspondiente, que se fue marcando. Después se registró el **levante el 15/12/2026**.")
m.figura(f("d3-canal"), "Canal asignado y lista de control del canal Amarillo.", 14)
m.figura(f("d4-levante"), "Levante registrado: 15/12/2026.", 14)
m.h2("Paso 12. Contraste con la DIM real, costos y seguimiento")
m.p("Con el IVA que liquidó la Aduana (Bs 20.694,10) el contraste confirmó que el cálculo **coincide con la DIM** dentro de la tolerancia. En Costos se contrastó lo proyectado con lo realmente pagado y se obtuvo una diferencia de solo Bs 105 en el total (agencia +300, almacenaje +105, otros −300).")
m.figura(f("k4-contraste"), "Contraste del cálculo del programa con los tributos de la DIM.", 14)
m.figura(f("k3-costos-real"), "Hoja de costos: proyectado frente a real.", 14)
m.figura(f("r1-ruta"), "Ruta del expediente: cuatro etapas marcadas como cumplidas.", 14)
m.figura(f("l0-legajo"), "Legajo: documentos exigidos y bitácora del proceso (solo consulta).", 14)
m.h2("Paso 13. Guía del procedimiento y Hoja SUMA")
m.p("La Guía recorre los 11 pasos del manual de procedimientos (P-01 a P-11) con qué hacer, plazo, responsable, documentos, normativa y consejo práctico; se marcaron los once. Finalmente, el botón **Hoja SUMA** exportó un libro de Excel con los datos de la DAV y la DIM listos para transcribir al sistema de la Aduana (ver Anexo).")
m.figura(f("g2-guia-marcada"), "Guía del procedimiento: 11 de 11 pasos cumplidos.", 14)
m.figura(f("s0-suma-guardada"), "Hoja de transcripción para el SUMA guardada.", 14)
m.figura(f("z1-panel"), "Panel de control al final del caso.", 14)

m.h1("7. Resultados financieros del caso")
m.tabla([["Concepto", "Bs", "USD (TC 12,05)"],
 ["Pagos al proveedor (30 % a 12,26 + 70 % a 11,73)", "114.609,96", "9.511,25"],
 ["Valor FOB que usa la Aduana (TC de la DIM)", "116.162,00", "9.640,00"],
 ["Flete, seguro y embalaje (CIF − FOB)", "22.352,75", "1.855,00"],
 ["CIF aduana", "138.514,75", "11.495,00"],
 ["GA / ICE / IEHD", "0,00", "0,00"],
 ["IVA importación (crédito fiscal recuperable)", "20.694,10", "1.717,35"],
 ["Gastos locales (ADA 4.800 + almacén 105 + transporte 9.800 + otros 9.500)", "24.205,00", "2.008,71"],
 ["**Costo nacionalizado** (CIF + GA + gastos; el IVA es crédito)", "**162.719,75**", "13.503,73"],
 ["Costo promedio por horno", "16.271,98", "1.350,37"],
 ["Precio de venta sugerido, margen 30 % (promedio ponderado, sin IVA)", "23.245,68", "1.929,12"],
 ["Flujo de caja para tributos y gastos (sin contar al proveedor)", "44.899,10", "3.726,20"]], anchos=[10, 3.2, 3.8])
m.caja("Hallazgo del caso.", "El proveedor se pagó con TC distintos (12,26 y 11,73) pero la Aduana valora el FOB con el TC de la fecha de la DIM (12,05): hay una diferencia de **Bs 1.552,04** entre lo que salió del banco y el valor declarado. COMEX JB solo admite un TC por operación, así que esa diferencia cambiaria no se ve en el costeo (ver L-07).")

m.h1("8. Ventajas del software observadas en el caso")
m.bullets([
 "**Una sola carpeta para todo el proceso**: partida, valoración, tributos, despacho, costos, ruta y guía están enlazados; un cambio en el flete o el TC recalcula la liquidación.",
 "**Liquidación transparente**: muestra cómo se calculó cada tributo por ítem, con las fórmulas escritas, y el efecto del D.S. 5646 frente al régimen anterior. Fue la pantalla que más ayudó a entender el caso.",
 "**Valoración guiada**: el cuestionario del Primer Método y los ajustes del Art. 8 dejan constancia de por qué el valor de transacción es aplicable.",
 "**Comparación de escenarios** (Incoterm, LCL/FCL) con costo unitario puesto en almacén y margen; en el caso descartó el contenedor completo en minutos.",
 "**Costeo útil para vender**: factor de importación, costo unitario y precio sugerido por ítem, más el flujo de caja que hay que tener listo.",
 "**Validación previa de la DIM** (peso contra manifiesto, respaldo bancario, documentos faltantes) y **canales** con su lista de control.",
 "**Contraste con la DIM real**: convierte la liquidación oficial en una auditoría del propio cálculo.",
 "**Guía P-01 a P-11** con plazos y consejos, útil para un emprendedor que importa por primera vez.",
 "**Hoja SUMA en Excel** que reduce errores de transcripción; bitácora automática de cada cambio con usuario y hora.",
 "Interfaz clara, con roles de usuario y todo guardado localmente en el equipo."])

m.h1("9. Limitaciones y hallazgos del software")
m.p("Lista honesta de lo que el caso mostró. Gravedad: **Alta** = puede inducir a error o bloquea una parte del proceso; **Media** = obliga a trabajos manuales; **Baja** = comodidad.")
m.tabla([["Cód.", "Limitación o hallazgo", "Gravedad"],
 ["L-01", "**No hay módulos propios para la DAM, el Parte de Recepción ni el pago de tributos**: solo existen como pasos de la Guía, etapas de la Ruta o casillas. No se puede registrar el número de DAM, la fecha de arribo ni el comprobante de pago.", "Alta"],
 ["L-02", "**El Legajo es de solo consulta**: lista los seis documentos exigidos como «FALTA», pero no ofrece adjuntar archivos ni marcarlos como recibidos, de modo que la alerta «faltan 6 documentos» no se pudo resolver.", "Alta"],
 ["L-03", "**No existen campos para el pago bancario** (entidad, número de SWIFT, fecha): la Hoja SUMA los deja vacíos y la alerta del D.S. 772 permanece.", "Alta"],
 ["L-04", "**Flete, seguro y carga son de la operación pero se piden en cada ítem**: la última captura sobrescribe a las anteriores. Al cargar el ítem 1 con USD 1.180 de flete, el ítem 2 lo reemplazó con USD 470 y el CIF salió mal (Bs 122.006,25 en lugar de 138.514,75) hasta que se corrigió.", "Alta"],
 ["L-05", "**El botón «Cargar proyectado desde la liquidación» no trae los gastos locales** (agencia, almacenaje, transporte, otros quedaron en 0): hubo que digitarlos a mano en Costos aunque ya estaban en la liquidación.", "Media"],
 ["L-06", "**La Ruta se calcula desde la fecha de registro** con duraciones fijas; no toma las fechas reales (embarque, arribo, DIM). Con el reloj en 31/12 mostró «31/12 a 02/01» aunque el caso era de septiembre a diciembre.", "Media"],
 ["L-07", "**Un solo tipo de cambio por operación**: no se pueden registrar los pagos al proveedor con su TC de cada fecha (Bs 1.552,04 de diferencia en el caso).", "Media"],
 ["L-08", "**El arancel debe importarse del PDF oficial** o cargarse partida por partida. En este entorno no se contó con el PDF, por lo que la partida y su GA 0 % quedaron sin verificar contra el original.", "Media"],
 ["L-09", "**La Decisión usa los mismos gastos locales en todos los escenarios**: no refleja que un contenedor o un CIF tienen gastos distintos; el costo de unidad de cada escenario se debe ajustar a mano.", "Media"],
 ["L-10", "**El Contraste exige digitar** el GA, ICE, IEHD e IVA de la DIM real; no importa la DIM. El validador de precios es útil solo cuando hay historial propio.", "Baja"],
 ["L-11", "La etiqueta del documento de embarque cambia a «CRT» con transporte carretero y a «MIC/DTA» el siguiente campo; la Hoja SUMA coloca el B/L en «CRT». Peso neto = peso bruto (no se captura el neto).", "Baja"],
 ["L-12", "Reglas que el software no puede resolver por sí mismo: certificaciones técnicas de aparatos a gas (ANH/IBMETRO), garantía del importador habitual, y el TC que la Aduana aplica a la DIM en el nuevo régimen cambiario. Quedan para el despachante.", "Informativa"]], anchos=[1.4, 13.4, 2.2], tam=9)
m.caja("Nota sobre las capturas.", "En Wine las fechas de los selectores se teclean con el formato de EE. UU. (mes/día/año); en Windows en español se verán como día/mes/año. No es un defecto del programa.", "E8F4EE")

m.h1("10. Mejoras recomendadas (priorizadas)")
m.bullets([
 "**1.** Mover flete, seguro y carga a una sección de la operación (no del ítem) o repartirlos automáticamente. Corrige L-04.",
 "**2.** Crear los módulos **DAM**, **Parte de Recepción** y **Pago de tributos** con sus fechas, números y comprobantes. Corrige L-01.",
 "**3.** Permitir **adjuntar documentos al Legajo** y registrar el **pago bancario** (entidad, SWIFT, fecha, monto). Corrige L-02 y L-03.",
 "**4.** Aceptar **varios pagos con su propio TC** y mostrar la diferencia cambiaria en Costos. Corrige L-07.",
 "**5.** Que «Cargar proyectado» incluya los gastos locales. Corrige L-05.",
 "**6.** Calcular la Ruta con las **fechas reales de cada hito** y alertar el vencimiento del beneficio D.S. 5516 y del plazo de pago. Corrige L-06.",
 "**7.** En Decisión permitir gastos locales distintos por escenario y exportar la comparación. Corrige L-09.",
 "**8.** Importar la DIM o el PDF de liquidación para el Contraste, y mantener actualizado el arancel con los decretos. Corrige L-10 y L-08."])

m.h1("11. Lecciones prácticas para el importador")
m.bullets([
 "Confirme la **partida y el GA con su despachante antes de transferir** dinero; el beneficio del D.S. 5516 vence el 31/12/2026.",
 "Con un FOB de USD 9.640 usted debe ser **importador habitual**: tramite el Padrón y la garantía con anticipación.",
 "Para 12 m³ conviene **carga suelta (LCL)**; el contenedor de 20' encarece cada horno en alrededor de 30 %.",
 "Guarde el **SWIFT** y los comprobantes de cada pago: la Aduana exige respaldo bancario desde Bs 50.000.",
 "Con el nuevo régimen cambiario, **registre el TC de cada fecha**: el valor en aduana usa el de la DIM y su caja puede diferir.",
 "Prevea **capital de trabajo** para tributos y gastos (≈ Bs 45.000) además del pago al proveedor.",
 "Consulte antes a ANH/IBMETRO si hornos a gas comerciales requieren certificación o autorización previa.",
 "Revise el canal: con canal Amarillo o Rojo, lleve catálogos y fichas técnicas; asuma 2 a 4 días más."])

m.h1("12. Fuentes y datos no verificados")
m.p("Las fuentes se consultaron en diciembre de 2026; las oficiales prevalecen sobre cualquier cifra de este documento.")
m.tabla([["Dato", "Fuente consultada"],
 ["TC oficial 2026", "BCB, Tipos de cambio históricos: https://www.bcb.gob.bo/tiposDeCambioHistorico/pdf.php?anio=2026"],
 ["Régimen cambiario flexible", "BCB, RD N.º 88/2026 (26/06/2026): https://www.bcb.gob.bo/webdocs/01_resoluciones/RD%20N%C2%B0%2088-2026%20%2826-06-2026%29%20%283%29.pdf · Ferrere: https://www.ferrere.com/noticias/bolivia-adopta-un-regimen-cambiario-flexible-principales-cambios-e-implicancias-para-las-empresas/"],
 ["Medidas arancelarias (D.S. 5646 y D.S. 5516)", "Ferrere: https://www.ferrere.com/noticias/medidas-arancelarias-para-mitigar-el-impacto-del-nuevo-regimen-cambiario/ · https://ferrere.com/es/novedades/beneficios-arancelarios-vigentes-para-2026/"],
 ["UFV", "BCB: https://www.bcb.gob.bo/librerias/indicadores/ufv/anualpdf.php?gestion=2026 (valor al 21/12/2026: 3,3981)"],
 ["Eliminación del ITF (Ley 1717/2026)", "Ferrere: https://www.ferrere.com/noticias/eliminacion-del-itf-y-restitucion-completa-del-credito-fiscal-en-combustibles/ · Correo del Sur (12/04/2026)"],
 ["Registro Único del Importador", "Ferrere: https://www.ferrere.com/noticias/procedimiento-de-registro-unico-del-importador-rui/ (no se pudo leer el texto completo)"],
 ["Importador habitual / no habitual", "Fuentes secundarias (portales de comercio exterior); formulario F-170/F-171 y garantía no confirmados"],
 ["Manual de procedimientos", "«Manual de Procedimientos de Importación de Maquinaria a Bolivia 2026» (documento del usuario) y su carga en la Guía de COMEX JB"],
 ["Precios y fletes de referencia", "Catálogos B2B (Alibaba, Made-in-China) y cotizaciones de referencia de fletes China-Chile; solo orientativos"]], anchos=[4.5, 12.5], tam=8.5)
m.p("**No se pudo verificar:** anexos del D.S. 5516; regla vigente del TC en la DIM; plazo de la DAM; monto de la garantía del importador habitual; tarifas de ALBO/Aduana Interior La Paz; honorarios de ADA; requisito ANH/IBMETRO para hornos a gas; vigencia 2026 del RUI. Todos los montos de flete, gastos locales, precio de venta y plazos intermedios son **[SUPUESTO]**.", italic=True)

m.h1("Anexo: contenido de la Hoja SUMA exportada")
m.tabla([["Hoja", "Datos principales"],
 ["DAV", "Importador, Incoterm FOB, USD 9.640; cuestionario respondido en COMEX JB (todo «NO»); flete 1.650, seguro 55, embalaje 150; valor en aduana Bs 138.514,75. Quedaron vacíos: entidad financiera y N.º de SWIFT."],
 ["DIM-General", "Despacho General, régimen 10 · aduana de ingreso Tambo Quemado · destino Aduana Interior La Paz · DAV-2026-000731 · DIM 2026-C-000931 · canal Amarillo · levante 2026-12-15 · 10 bultos · 2.100 kg · IVA Bs 20.694,10 · total tributos Bs 20.694,10."],
 ["DIM-Ítems", "Ítem 1: 8417209000, 6 u., USD 7.080, CIF Bs 101.730,75, IVA 15.198,57. Ítem 2: 8417209000, 4 u., USD 2.560, CIF Bs 36.784,00, IVA 5.495,53."],
 ["Nota", "«Borrador de transcripción generado por COMEX JB. Verifique cada dato contra la normativa y el instructivo vigente del SUMA antes de declarar.»"]], anchos=[3, 14], tam=9)
m.guardar(os.path.join(os.path.dirname(os.path.abspath(__file__)), "Caso-Importacion-10-Hornos-Pizzeros-China-El-Alto.docx"))
print("ok")
