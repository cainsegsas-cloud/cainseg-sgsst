from fastapi import APIRouter, Request, Depends, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os
import shutil
from app.database import get_db
from app.auth import decode_token
from app.models import PlanActividad, Empresa, Usuario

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

# 1. Lista de empresas
@router.get("/planes/lista", response_class=HTMLResponse)
def lista_planes(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    return templates.TemplateResponse("planes_lista.html", {
        "request": request, "user": user, "empresas": empresas
    })

# 2. Ver / editar planes de una empresa
@router.get("/planes/ver/{empresa_id}", response_class=HTMLResponse)
def ver_planes(empresa_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresa = db.query(Empresa).filter(Empresa.id == empresa_id).first()
    if not empresa:
        return RedirectResponse(url="/planes/lista", status_code=302)
    
    actividades = db.query(PlanActividad).filter(PlanActividad.empresa_id == empresa_id).all()
    asesores = db.query(Usuario).filter(Usuario.rol.in_(["asesor_n1", "asesor_n2", "asesor_n3"])).all()
    
    total_anual = [a for a in actividades if a.tipo_plan == "Anual"]
    total_cap = [a for a in actividades if a.tipo_plan == "Capacitaciones"]
    
    pct_anual = round((sum(1 for a in total_anual if a.estado == "Realizado") / len(total_anual)) * 100) if total_anual else 0
    pct_cap = round((sum(1 for a in total_cap if a.estado == "Realizado") / len(total_cap)) * 100) if total_cap else 0
    
    return templates.TemplateResponse("planes_form.html", {
        "request": request, "user": user, "empresa": empresa,
        "actividades": actividades, "asesores": asesores,
        "pct_anual": pct_anual, "pct_cap": pct_cap
    })

# 3. Agregar nueva actividad CON ARCHIVO
@router.post("/planes/agregar/{empresa_id}", response_class=HTMLResponse)
async def agregar_actividad(
    empresa_id: int,
    request: Request,
    tipo_plan: str = Form(...),
    mes: str = Form(...),
    actividad: str = Form(...),
    asesor_id: str = Form(None),
    archivo: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url=f"/planes/ver/{empresa_id}", status_code=302)
    
    asesor = int(asesor_id) if asesor_id and asesor_id != "" else None
    ruta_guardada = None
    if archivo and archivo.filename != "":
        os.makedirs("app/static/uploads", exist_ok=True)
        nombre_seguro = f"plan_{empresa_id}_{archivo.filename}"
        ruta_guardada = f"/static/uploads/{nombre_seguro}"
        with open(f"app/static/uploads/{nombre_seguro}", "wb") as buffer:
            shutil.copyfileobj(archivo.file, buffer)
    
    nueva = PlanActividad(
        empresa_id=empresa_id,
        tipo_plan=tipo_plan,
        mes=mes,
        actividad=actividad,
        asesor_id=asesor,
        archivo=ruta_guardada,
        estado="Pendiente"
    )
    db.add(nueva)
    db.commit()
    return RedirectResponse(url=f"/planes/ver/{empresa_id}", status_code=302)

# 4. Cambiar estado
@router.post("/planes/cambiar_estado/{actividad_id}", response_class=HTMLResponse)
def cambiar_estado(actividad_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/planes/lista", status_code=302)
    
    actividad = db.query(PlanActividad).filter(PlanActividad.id == actividad_id).first()
    if actividad:
        actividad.estado = "Realizado" if actividad.estado == "Pendiente" else "Pendiente"
        db.commit()
        return RedirectResponse(url=f"/planes/ver/{actividad.empresa_id}", status_code=302)
    
    return RedirectResponse(url="/planes/lista", status_code=302)

# 5. Eliminar actividad (solo admin)
@router.post("/planes/eliminar/{actividad_id}", response_class=HTMLResponse)
def eliminar_actividad(actividad_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/planes/lista", status_code=302)
    
    actividad = db.query(PlanActividad).filter(PlanActividad.id == actividad_id).first()
    if actividad:
        empresa_id = actividad.empresa_id
        db.query(PlanActividad).filter(PlanActividad.id == actividad_id).delete()
        db.commit()
        return RedirectResponse(url=f"/planes/ver/{empresa_id}", status_code=302)
    
    return RedirectResponse(url="/planes/lista", status_code=302)

# 6. Formulario para EDITAR actividad
@router.get("/planes/editar/{actividad_id}", response_class=HTMLResponse)
def form_editar_actividad(actividad_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/planes/lista", status_code=302)
    
    actividad = db.query(PlanActividad).filter(PlanActividad.id == actividad_id).first()
    if not actividad:
        return RedirectResponse(url="/planes/lista", status_code=302)
    
    asesores = db.query(Usuario).filter(Usuario.rol.in_(["asesor_n1", "asesor_n2", "asesor_n3"])).all()
    return templates.TemplateResponse("planes_editar.html", {
        "request": request, "user": user, "actividad": actividad, "asesores": asesores
    })

# 7. Guardar edición CON ARCHIVO
@router.post("/planes/editar/{actividad_id}", response_class=HTMLResponse)
async def guardar_edicion_actividad(
    actividad_id: int,
    request: Request,
    tipo_plan: str = Form(...),
    mes: str = Form(...),
    actividad: str = Form(...),
    asesor_id: str = Form(None),
    estado: str = Form(...),
    archivo: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/planes/lista", status_code=302)
    
    act = db.query(PlanActividad).filter(PlanActividad.id == actividad_id).first()
    if act:
        act.tipo_plan = tipo_plan
        act.mes = mes
        act.actividad = actividad
        act.asesor_id = int(asesor_id) if asesor_id and asesor_id != "" else None
        act.estado = estado
        
        if archivo and archivo.filename != "":
            os.makedirs("app/static/uploads", exist_ok=True)
            nombre_seguro = f"plan_{act.empresa_id}_{archivo.filename}"
            ruta_guardada = f"/static/uploads/{nombre_seguro}"
            with open(f"app/static/uploads/{nombre_seguro}", "wb") as buffer:
                shutil.copyfileobj(archivo.file, buffer)
            act.archivo = ruta_guardada
        
        db.commit()
        return RedirectResponse(url=f"/planes/ver/{act.empresa_id}", status_code=302)
    
    return RedirectResponse(url="/planes/lista", status_code=302)