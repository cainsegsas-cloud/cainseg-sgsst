from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import json
import os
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

# Función para cargar los estándares desde el JSON
def cargar_estandares():
    ruta = "app/estandares_0312.json"
    if not os.path.exists(ruta):
        return {}
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)

# 1. Lista de empresas con su % de cumplimiento (el tablero principal)
@router.get("/cumplimiento/lista", response_class=HTMLResponse)
def lista_cumplimiento(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    # Buscamos la última evaluación de cada empresa
    evaluaciones = {}
    for emp in empresas:
        ultima = db.query(Evaluacion0312).filter(Evaluacion0312.empresa_id == emp.id).order_by(Evaluacion0312.id.desc()).first()
        evaluaciones[emp.id] = ultima
    
    return templates.TemplateResponse("cumplimiento_lista.html", {
        "request": request, "user": user, "empresas": empresas, "evaluaciones": evaluaciones
    })

# 2. Formulario para evaluar una empresa (solo asesor o admin)
@router.get("/cumplimiento/evaluar/{empresa_id}", response_class=HTMLResponse)
def form_evaluar(empresa_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/cumplimiento/lista", status_code=302)
    
    empresa = db.query(Empresa).filter(Empresa.id == empresa_id).first()
    if not empresa:
        return RedirectResponse(url="/cumplimiento/lista", status_code=302)
    
    estandares = cargar_estandares()
    
    # Buscamos si ya existe una evaluación para esta empresa
    evaluacion = db.query(Evaluacion0312).filter(Evaluacion0312.empresa_id == empresa_id).order_by(Evaluacion0312.id.desc()).first()
    respuestas = {}
    if evaluacion:
        for r in db.query(RespuestaEstandar).filter(RespuestaEstandar.evaluacion_id == evaluacion.id).all():
            respuestas[r.codigo_estandar] = r
    
    return templates.TemplateResponse("cumplimiento_form.html", {
        "request": request, "user": user, "empresa": empresa, 
        "estandares": estandares, "evaluacion": evaluacion, "respuestas": respuestas, "error": None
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

    # Obtenemos todos los datos del formulario
    form_data = await request.form()
    
    estandares = cargar_estandares()
    
    # Crear evaluación nueva
    nueva_eval = Evaluacion0312(
        empresa_id=empresa_id,
        anio=anio,
        evaluado_por_id=user.id,
        fecha_evaluacion=str(form_data.get("fecha_evaluacion", "")),
    )
    db.add(nueva_eval)
    db.commit()
    db.refresh(nueva_eval)

    # Recorrer cada ítem del JSON y guardar su respuesta
    porcentaje_total = 0
    for ciclo, items in estandares.items():
        for item in items:
            codigo = item["codigo"]
            cumple = form_data.get(f"cumple_{codigo}") == "on"
            no_aplica = form_data.get(f"no_aplica_{codigo}") == "on"
            
            # Calcular si suma o no
            if cumple or no_aplica:
                porcentaje_total += item["peso"]
            
            # Guardar respuesta
            respuesta = RespuestaEstandar(
                evaluacion_id=nueva_eval.id,
                codigo_estandar=codigo,
                ciclo=ciclo,
                cumple=cumple,
                no_aplica=no_aplica,
                documento_soporte=form_data.get(f"archivo_{codigo}", ""),
                observacion=form_data.get(f"obs_{codigo}", "")
            )
            db.add(respuesta)
    
    # Actualizar el % total y el estado
    nueva_eval.porcentaje_total = round(porcentaje_total)
    if nueva_eval.porcentaje_total >= 85:
        nueva_eval.estado = "Aceptable"
    elif nueva_eval.porcentaje_total >= 60:
        nueva_eval.estado = "Moderadamente Aceptable"
    else:
        nueva_eval.estado = "Crítico"
    
    db.commit()
    return RedirectResponse(url="/cumplimiento/lista", status_code=302)