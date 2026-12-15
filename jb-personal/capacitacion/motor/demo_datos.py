import requests, io
B="http://127.0.0.1:8777/api"
r=requests.post(B+"/auth/setup",json={"username":"admin","password":"Admin#2026!","nombre":"Administrador"}); r.raise_for_status()
H={"Authorization":"Bearer "+r.json()["token"]}
def P(path,**k):
    x=requests.post(B+path,headers=H,**k)
    assert x.status_code<300,(path,x.status_code,x.text)
    return x.json()
def Pu(path,**k):
    x=requests.put(B+path,headers=H,**k); assert x.status_code<300,(path,x.text); return x.json()
Pu("/entidad",json={"nombre":"Gobierno Autónomo Municipal de Villa Ejemplo","sigla":"GAMVE","ciudad":"Villa Ejemplo","direccion":"Plaza Principal s/n","mae_nombre":"Roberto Ejemplo Alcalde","mae_cargo":"Alcalde Municipal","rrhh_nombre":"Carla Modelo Rojas","rrhh_cargo":"Responsable de Recursos Humanos"}) if False else None
ys=2026
gente=[("9001","9000001","Lucía","Mamani Quispe","Técnico en Planificación","EVENTUAL"),("9002","9000002","Rodrigo","Choque Vargas","Consultor en Línea - Sistemas","CONSULTOR_LINEA"),
       ("9003","9000003","Elena","Flores Rojas","Auxiliar Administrativo","EVENTUAL"),("9004","9000004","Marco","Gutiérrez Pinto","Jefe de Recursos Humanos","PERMANENTE")]
emp={}
for cod,ci,n,a,c,m in gente:
    if m=="PERMANENTE":
        e=P("/empleados",json={"d":{"codigo":cod,"ci":ci,"nombres":n,"apellidos":a,"cargo":c,"domicilio":"Av. Bolívar 123","profesion":"Administrador de Empresas","estado_civil":"Casado(a)"},"c":{"modalidad":"PERMANENTE","haber_basico":6200,"fecha_inicio":"2024-02-01","partida":"11000"}})
        emp[ci]=e["id"]
def contrato(ci,n,a,cargo,mod,ini,plazo,monto,obj,dom,prof,civ,emitir=True):
    d=P("/contratos-doc",json={"tipo":"PRINCIPAL","empleado_nuevo":{"ci":ci,"expedido":"LP","nombres":n,"apellidos":a,"domicilio":dom,"profesion":prof,"estado_civil":civ,"telefono":"70011223","correo":"demo@example.com"},
        "modalidad":mod,"cargo":cargo,"unidad":"Dirección de Planificación","monto":monto,"fecha_inicio":ini,"fecha_suscripcion":ini,"plazo_valor":plazo,"plazo_unidad":"MESES","objeto":obj})
    if emitir: d=P(f"/contratos-doc/{d['id']}/emitir")
    return d
c1=contrato("9000001","Lucía","Mamani Quispe","Técnico en Planificación","EVENTUAL","2026-01-05",3,4800,"Apoyar la elaboración y el seguimiento del Plan Operativo Anual conforme al manual de funciones.","Calle Sucre N° 45","Ingeniera Comercial","Soltero(a)")
c2=contrato("9000002","Rodrigo","Choque Vargas","Consultor en Línea - Sistemas","CONSULTOR_LINEA","2026-02-01",6,9500,"Mantener y desarrollar los sistemas informáticos de la entidad.","Zona Central, Calle 3 N° 12","Ingeniero de Sistemas","Casado(a)")
c3=contrato("9000003","Elena","Flores Rojas","Auxiliar Administrativo","EVENTUAL","2026-06-01",6,3200,"Apoyo administrativo en la Unidad de Recursos Humanos.","Av. Los Pinos 77","Técnico Superior en Secretariado","Soltero(a)")
a1=P("/contratos-doc",json={"tipo":"ADENDA","principal_id":c1["id"],"plazo_valor":3,"plazo_unidad":"MESES","objeto":"Ampliación de plazo del contrato por necesidad institucional."})
P(f"/contratos-doc/{a1['id']}/emitir")
a2=P("/contratos-doc",json={"tipo":"ADENDA","principal_id":c1["id"],"plazo_valor":2,"plazo_unidad":"MESES","objeto":"Segunda ampliación de plazo del contrato."})
P(f"/contratos-doc/{a2['id']}/emitir")
contrato("9000005","Natalia","Quiroga Salas","Técnico en Catastro","EVENTUAL","2026-12-01",6,4100,"Actualizar el registro catastral urbano.","Calle Potosí 210","Arquitecta","Soltero(a)",emitir=False)
# archivo
PDF=b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
pers=requests.get(B+"/archivo/personal",headers=H).json()
for p in pers:
    f=requests.get(B+f"/archivo/personal/{p['empleado_id']}",headers=H).json()
    docs=f["documentos"]
    n={"9000001":9,"9000002":99,"9000003":4,"9000004":6}.get(p["ci"].split("-")[0],0)
    for d in docs[:n]:
        if d["obligatorio"]:
            body={"estado":"ENTREGADO"}
            if d["requiere_vencimiento"]: body["vence"]="2027-06-30" if p["ci"]!="9000003" else "2026-08-01"
            if d["clave"]: continue
            requests.put(B+f"/archivo/personal/{p['empleado_id']}/docs/{d['requisito_id']}",headers=H,json=body)
            if d["requisito_id"]%2==0:
                requests.post(B+f"/archivo/personal/{p['empleado_id']}/docs/{d['requisito_id']}/archivo",headers=H,files={"archivo":("doc.pdf",PDF)},data={"folio":str(d["requisito_id"])})
print("ok")

# --- asistencia de noviembre 2026 (omitir con DEMO_MINIMO=1: el video de importación de marcaciones la hace en pantalla) ---
import os, pathlib
if not os.environ.get("DEMO_MINIMO"):
    dat = pathlib.Path(__file__).resolve().parent.parent / "datos" / "marcas_demo_nov2026.dat"
    x = requests.post(B+"/biometrico/importar", headers=H, files={"archivo": (dat.name, dat.read_bytes())}, data={"orden_fecha": "ymd"}); print("marcas", x.status_code)
    ids = {e["codigo"]: e["id"] for e in requests.get(B+"/empleados", headers=H).json()}
    x = requests.post(B+"/permisos", headers=H, json={"empleado_id": ids["9000001"], "tipo_codigo": "LIC_MEDICA", "fecha_desde": "2026-11-24", "fecha_hasta": "2026-11-24", "motivo": "Consulta médica", "doc_respaldo": "Certificado CNS", "aprobar": True}); print("permiso", x.status_code, x.text[:100])
    x = requests.post(B+"/ajustes", headers=H, json={"anio": 2026, "mes": 11, "empleado_id": ids["9000002"], "tipo": "MULTA", "concepto": "Incumplimiento de entrega de informe", "monto": 150, "referencia": "MEMO-101/2026"}); print("multa", x.status_code, x.text[:100])
    x = requests.post(B+"/periodos/2026/11/procesar", headers=H); print("procesar", x.status_code)
