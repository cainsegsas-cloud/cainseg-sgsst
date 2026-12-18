from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import json
import os
import shutil
from app.database import get_db
from app.auth import decode_token
from app.models import Evaluacion0312, RespuestaEstandar, Empresa, Usuario

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")

def obtener_usuario(request: Request, db: Session):
    token = request.cookies.get("access_token")
    if not token:
        return None
    payload = decode_token(token)
    if not payload:
        return None
    return db.query(Usuario).filter(Usuario.email == payload.get("sub")).first()

def cargar_estandares():
    ruta = "app/estandares_0312.json"
    if not os.path.exists(ruta):
        return {}
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)

# 1. Lista de empresas con su % de cumplimiento
@router.get("/cumplimiento/lista", response_class=HTMLResponse)
def lista_cumplimiento(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    evaluaciones = {}
    for emp in empresas:
        ultima = db.query(Evaluacion0312).filter(Evaluacion0312.empresa_id == emp.id).order_by(Evaluacion0312.id.desc()).first()
        evaluaciones[emp.id] = ultima
    
    return templates.TemplateResponse("cumplimiento_lista.html", {
        "request": request, "user": user, "empresas": empresas, "evaluaciones": evaluaciones
    })

# 2. Formulario para evaluar una empresa
@router.get("/cumplimiento/evaluar/{empresa_id}", response_class=HTMLResponse)
def form_evaluar(empresa_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/cumplimiento/lista", status_code=302)
    
    empresa = db.query(Empresa).filter(Empresa.id == empresa_id).first()
    if not empresa:
        return RedirectResponse(url="/cumplimiento/lista", status_code=302)
    
    estandares = cargar_estandares()
    
    evaluacion = db.query(Evaluacion0312).filter(Evaluacion0312.empresa_id == empresa_id).order_by(Evaluacion0312.id.desc()).first()
    respuestas = {}
    if evaluacion:
        for r in db.query(RespuestaEstandar).filter(RespuestaEstandar.evaluacion_id == evaluacion.id).all():
            respuestas[r.codigo_estandar] = r
    
    # Validación de "No Aplica" según la norma:
    # Solo aplica para empresas con menos de 50 trabajadores y riesgo I, II o III
    permite_no_aplica = (empresa.num_empleados < 50 and empresa.nivel_riesgo in ["I", "II", "III"])
    
    return templates.TemplateResponse("cumplimiento_form.html", {
        "request": request, "user": user, "empresa": empresa, 
        "estandares": estandares, "evaluacion": evaluacion, "respuestas": respuestas,
        "permite_no_aplica": permite_no_aplica, "error": None
    })

# 3. Guardar evaluación
@router.post("/cumplimiento/evaluar/{empresa_id}", response_class=HTMLResponse)
async def guardar_evaluacion(
    empresa_id: int,
    request: Request,
    anio: int = Form(...),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/cumplimiento/lista", status_code=302)

    form_data = await request.form()
    estandares = cargar_estandares()

    nueva_eval = Evaluacion0312(
        empresa_id=empresa_id,
        anio=anio,
        evaluado_por_id=user.id,
        fecha_evaluacion=str(form_data.get("fecha_evaluacion", "")),
    )
    db.add(nueva_eval)
    db.commit()
    db.refresh(nueva_eval)

    porcentaje_total = 0

    for ciclo, items in estandares.items():
        for item in items:
            codigo = item["codigo"]
            cumple = form_data.get(f"cumple_{codigo}") == "on"
            no_aplica = form_data.get(f"no_aplica_{codigo}") == "on"

            # Leer el archivo directamente del form_data
            archivo = form_data.get(f"archivo_{codigo}")
            ruta_guardada = None
            if archivo and hasattr(archivo, "filename") and archivo.filename != "":
                os.makedirs("app/static/uploads", exist_ok=True)
                nombre_seguro = f"est_{nueva_eval.id}_{codigo}_{archivo.filename}"
                ruta_guardada = f"/static/uploads/{nombre_seguro}"
                with open(f"app/static/uploads/{nombre_seguro}", "wb") as buffer:
                    shutil.copyfileobj(archivo.file, buffer)

            if cumple or no_aplica:
                porcentaje_total += item["peso"]

            respuesta = RespuestaEstandar(
                evaluacion_id=nueva_eval.id,
                codigo_estandar=codigo,
                ciclo=ciclo,
                cumple=cumple,
                no_aplica=no_aplica,
                documento_soporte=ruta_guardada,
                observacion=form_data.get(f"obs_{codigo}", "")
            )
            db.add(respuesta)

    nueva_eval.porcentaje_total = round(porcentaje_total)
    if nueva_eval.porcentaje_total >= 85:
        nueva_eval.estado = "Aceptable"
    elif nueva_eval.porcentaje_total >= 60:
        nueva_eval.estado = "Moderadamente Aceptable"
    else:
        nueva_eval.estado = "Crítico"

    db.commit()
    return RedirectResponse(url="/cumplimiento/lista", status_code=302)

# 4. Ruta para ELIMINAR una evaluación (solo admin)
@router.post("/cumplimiento/eliminar/{evaluacion_id}", response_class=HTMLResponse)
def eliminar_evaluacion(evaluacion_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/cumplimiento/lista", status_code=302)
    
    db.query(RespuestaEstandar).filter(RespuestaEstandar.evaluacion_id == evaluacion_id).delete()
    db.query(Evaluacion0312).filter(Evaluacion0312.id == evaluacion_id).delete()
    db.commit()
    
    return RedirectResponse(url="/cumplimiento/lista", status_code=302)