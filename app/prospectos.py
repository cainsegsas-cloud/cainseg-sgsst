from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import Prospecto, Usuario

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

# 1. Lista de prospectos
@router.get("/prospectos/lista", response_class=HTMLResponse)
def lista_prospectos(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    # Si es admin ve todos, si es asesor solo los suyos
    if user.rol == 'admin':
        prospectos = db.query(Prospecto).all()
    else:
        prospectos = db.query(Prospecto).filter(Prospecto.asesor_id == user.id).all()
        
    return templates.TemplateResponse("prospectos_lista.html", {
        "request": request, "user": user, "prospectos": prospectos
    })

# 2. Formulario para nuevo prospecto
@router.get("/prospectos/nuevo", response_class=HTMLResponse)
def form_nuevo_prospecto(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    return templates.TemplateResponse("prospectos_form.html", {
        "request": request, "user": user, "error": None
    })

# 3. Guardar prospecto
@router.post("/prospectos/nuevo", response_class=HTMLResponse)
def guardar_prospecto(
    request: Request,
    nombre_empresa: str = Form(...),
    nit: str = Form(None),
    contacto: str = Form(...),
    telefono: str = Form(None),
    email: str = Form(None),
    num_empleados: int = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    nuevo_prospecto = Prospecto(
        asesor_id=user.id,
        nombre_empresa=nombre_empresa,
        nit=nit,
        contacto=contacto,
        telefono=telefono,
        email=email,
        num_empleados=num_empleados
    )
    db.add(nuevo_prospecto)
    db.commit()
    return RedirectResponse(url="/prospectos/lista", status_code=302)

# 4. Ruta para ELIMINAR un prospecto (solo admin)
@router.post("/prospectos/eliminar/{prospecto_id}", response_class=HTMLResponse)
def eliminar_prospecto(prospecto_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/prospectos/lista", status_code=302)
    
    db.query(Prospecto).filter(Prospecto.id == prospecto_id).delete()
    db.commit()
    
    return RedirectResponse(url="/prospectos/lista", status_code=302)