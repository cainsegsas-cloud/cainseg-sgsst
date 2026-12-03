from fastapi import APIRouter, Request, Depends, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import shutil
import os
from app.database import get_db
from app.auth import decode_token
from app.models import ExamenOcupacional, Empleado, Usuario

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

# 1. Formulario para subir examen de un empleado
@router.get("/examenes/nuevo/{empleado_id}", response_class=HTMLResponse)
def form_nuevo_examen(empleado_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empleado = db.query(Empleado).filter(Empleado.id == empleado_id).first()
    if not empleado:
        return RedirectResponse(url="/empleados/lista", status_code=302)
        
    return templates.TemplateResponse("examenes_form.html", {
        "request": request, "user": user, "empleado": empleado, "error": None
    })

# 2. Guardar el examen y el archivo
@router.post("/examenes/nuevo/{empleado_id}", response_class=HTMLResponse)
def guardar_examen(
    empleado_id: int,
    request: Request,
    tipo: str = Form(...),
    fecha_examen: str = Form(...),
    fecha_vencimiento: str = Form(None),
    concepto: str = Form(...),
    archivo: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    ruta_archivo = None
    if archivo and archivo.filename != "":
        os.makedirs("app/static/uploads", exist_ok=True)
        nombre_seguro = f"emp_{empleado_id}_{archivo.filename}"
        ruta_archivo = f"/static/uploads/{nombre_seguro}"
        
        with open(f"app/static/uploads/{nombre_seguro}", "wb") as buffer:
            shutil.copyfileobj(archivo.file, buffer)

    nuevo_examen = ExamenOcupacional(
        empleado_id=empleado_id,
        tipo=tipo,
        fecha_examen=fecha_examen,
        fecha_vencimiento=fecha_vencimiento,
        concepto=concepto,
        archivo=ruta_archivo
    )
    db.add(nuevo_examen)
    db.commit()
    
    return RedirectResponse(url="/empleados/lista", status_code=302)

# 3. Ruta para ver los exámenes de un empleado específico
@router.get("/examenes/ver/{empleado_id}", response_class=HTMLResponse)
def ver_examenes(empleado_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empleado = db.query(Empleado).filter(Empleado.id == empleado_id).first()
    examenes = db.query(ExamenOcupacional).filter(ExamenOcupacional.empleado_id == empleado_id).all()
    
    return templates.TemplateResponse("examenes_lista.html", {
        "request": request, "user": user, "empleado": empleado, "examenes": examenes
    })

# 4. Ruta para ver TODOS los exámenes (Menú principal)
@router.get("/examenes/todos", response_class=HTMLResponse)
def todos_examenes(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    examenes = db.query(ExamenOcupacional).all()
    empleados = {e.id: e.nombre_completo for e in db.query(Empleado).all()}
    
    return templates.TemplateResponse("examenes_todos.html", {
        "request": request, "user": user, "examenes": examenes, "empleados": empleados
    })