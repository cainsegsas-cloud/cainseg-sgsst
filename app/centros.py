from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import CentroTrabajo, Empresa, Usuario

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

# 1. Lista de centros de trabajo
@router.get("/centros/lista", response_class=HTMLResponse)
def lista_centros(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    centros = db.query(CentroTrabajo).all()
    return templates.TemplateResponse("centros_lista.html", {
        "request": request, "user": user, "centros": centros
    })

# 2. Formulario para nuevo centro
@router.get("/centros/nuevo", response_class=HTMLResponse)
def form_nuevo_centro(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    vigias = db.query(Usuario).filter(Usuario.rol == "vigia").all()
    return templates.TemplateResponse("centros_form.html", {
        "request": request, "user": user, "empresas": empresas, "vigias": vigias, "error": None
    })

# 3. Guardar centro
@router.post("/centros/nuevo", response_class=HTMLResponse)
def guardar_centro(
    request: Request,
    empresa_id: int = Form(...),
    nombre_sede: str = Form(...),
    direccion: str = Form(...),
    telefono: str = Form(None),
    vigia_id: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    v_id = int(vigia_id) if vigia_id and vigia_id != "" else None

    nuevo_centro = CentroTrabajo(
        empresa_id=empresa_id,
        nombre_sede=nombre_sede,
        direccion=direccion,
        telefono=telefono,
        vigia_id=v_id
    )
    db.add(nuevo_centro)
    db.commit()
    return RedirectResponse(url="/centros/lista", status_code=302)

# 4. Ruta para ELIMINAR un centro de trabajo (solo admin)
@router.post("/centros/eliminar/{centro_id}", response_class=HTMLResponse)
def eliminar_centro(centro_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/centros/lista", status_code=302)
    
    db.query(CentroTrabajo).filter(CentroTrabajo.id == centro_id).delete()
    db.commit()
    
    return RedirectResponse(url="/centros/lista", status_code=302)