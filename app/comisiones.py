from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import Comision, Usuario, Prospecto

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

# 1. Lista de comisiones
@router.get("/comisiones/lista", response_class=HTMLResponse)
def lista_comisiones(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    # Admin ve todas, asesor solo las suyas
    if user.rol == 'admin':
        comisiones = db.query(Comision).all()
    else:
        comisiones = db.query(Comision).filter(Comision.asesor_id == user.id).all()
        
    return templates.TemplateResponse("comisiones_lista.html", {
        "request": request, "user": user, "comisiones": comisiones
    })

# 2. Formulario para nueva comisión (solo admin)
@router.get("/comisiones/nueva", response_class=HTMLResponse)
def form_nueva_comision(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/dashboard", status_code=302)
    
    asesores = db.query(Usuario).filter(Usuario.rol.in_(["asesor_n1", "asesor_n2", "asesor_n3"])).all()
    return templates.TemplateResponse("comisiones_form.html", {
        "request": request, "user": user, "asesores": asesores, "error": None
    })

# 3. Guardar comisión
@router.post("/comisiones/nueva", response_class=HTMLResponse)
def guardar_comision(
    request: Request,
    asesor_id: int = Form(...),
    monto_contrato: int = Form(...),
    porcentaje: int = Form(...),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/dashboard", status_code=302)

    monto_comision = int(monto_contrato * (porcentaje / 100))

    nueva_comision = Comision(
        asesor_id=asesor_id,
        monto_contrato=monto_contrato,
        porcentaje=porcentaje,
        monto_comision=monto_comision,
        estado="Pendiente"
    )
    db.add(nueva_comision)
    db.commit()
    return RedirectResponse(url="/comisiones/lista", status_code=302)