from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token, hash_password
from app.models import Usuario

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

# 1. Lista de usuarios
@router.get("/usuarios/lista", response_class=HTMLResponse)
def lista_usuarios(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/dashboard", status_code=302)
    
    usuarios = db.query(Usuario).all()
    return templates.TemplateResponse("usuarios_lista.html", {
        "request": request, "user": user, "usuarios": usuarios
    })

# 2. Formulario para nuevo usuario
@router.get("/usuarios/nuevo", response_class=HTMLResponse)
def form_nuevo_usuario(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse("usuarios_form.html", {"request": request, "user": user, "error": None})

# 3. Guardar usuario
@router.post("/usuarios/nuevo", response_class=HTMLResponse)
def guardar_usuario(
    request: Request,
    nombre: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    rol: str = Form(...),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/dashboard", status_code=302)

    # Verificar si el correo ya existe
    existe = db.query(Usuario).filter(Usuario.email == email).first()
    if existe:
        return templates.TemplateResponse("usuarios_form.html", {
            "request": request, "user": user, 
            "error": f"El correo {email} ya está registrado."
        })

    # Crear usuario con contraseña encriptada
    nuevo_usuario = Usuario(
        nombre=nombre,
        email=email,
        password_hash=hash_password(password),
        rol=rol
    )
    db.add(nuevo_usuario)
    db.commit()
    
    return RedirectResponse(url="/usuarios/lista", status_code=302)