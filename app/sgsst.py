from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import RegistroSGSST, Empresa, Usuario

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

# 1. Lista de registros
@router.get("/sgsst/lista", response_class=HTMLResponse)
def lista_registros(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    registros = db.query(RegistroSGSST).all()
    return templates.TemplateResponse("sgsst_lista.html", {
        "request": request, "user": user, "registros": registros
    })

# 2. Formulario para nuevo registro
@router.get("/sgsst/nuevo", response_class=HTMLResponse)
def form_nuevo_registro(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    return templates.TemplateResponse("sgsst_form.html", {
        "request": request, "user": user, "empresas": empresas, "error": None
    })

# 3. Guardar registro
@router.post("/sgsst/nuevo", response_class=HTMLResponse)
def guardar_registro(
    request: Request,
    empresa_id: int = Form(...),
    tipo_registro: str = Form(...),
    titulo: str = Form(...),
    descripcion: str = Form(...),
    fecha: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    nuevo_registro = RegistroSGSST(
        empresa_id=empresa_id,
        creado_por_id=user.id,
        tipo_registro=tipo_registro,
        titulo=titulo,
        descripcion=descripcion,
        fecha=fecha
    )
    db.add(nuevo_registro)
    db.commit()
    return RedirectResponse(url="/sgsst/lista", status_code=302)

# 4. Ruta para ELIMINAR un registro SG-SST (solo admin)
@router.post("/sgsst/eliminar/{registro_id}", response_class=HTMLResponse)
def eliminar_registro(registro_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/sgsst/lista", status_code=302)
    
    db.query(RegistroSGSST).filter(RegistroSGSST.id == registro_id).delete()
    db.commit()
    
    return RedirectResponse(url="/sgsst/lista", status_code=302)