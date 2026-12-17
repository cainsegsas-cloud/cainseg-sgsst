from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import Empresa, Usuario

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

# 1. Formulario para NUEVA empresa
@router.get("/empresas/nueva", response_class=HTMLResponse)
def form_nueva_empresa(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    # Buscamos a todos los usuarios que tengan el rol de "vigia"
    vigias = db.query(Usuario).filter(Usuario.rol == "vigia").all()
    return templates.TemplateResponse("empresas_form.html", {"request": request, "user": user, "vigias": vigias, "empresa": None, "error": None})

# 2. Guardar NUEVA empresa
@router.post("/empresas/nueva", response_class=HTMLResponse)
def guardar_empresa(
    request: Request,
    nombre: str = Form(...),
    nit: str = Form(...),
    representante_legal: str = Form(...),
    num_empleados: int = Form(...),
    nivel_riesgo: str = Form(...),
    vigia_global_id: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    existe = db.query(Empresa).filter(Empresa.nit == nit).first()
    if existe:
        vigias = db.query(Usuario).filter(Usuario.rol == "vigia").all()
        return templates.TemplateResponse("empresas_form.html", {
            "request": request, "user": user, "vigias": vigias, "empresa": None,
            "error": f"Ya existe una empresa con el NIT {nit}"
        })

    # Convertimos el ID del vigía (si se seleccionó uno)
    vigia_id = int(vigia_global_id) if vigia_global_id and vigia_global_id != "" else None

    nueva_empresa = Empresa(
        nombre=nombre, nit=nit, representante_legal=representante_legal,
        num_empleados=num_empleados, nivel_riesgo=nivel_riesgo,
        vigia_global_id=vigia_id
    )
    db.add(nueva_empresa)
    db.commit()
    return RedirectResponse(url="/empresas/lista", status_code=302)

# 3. Lista de empresas
@router.get("/empresas/lista", response_class=HTMLResponse)
def lista_empresas(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    return templates.TemplateResponse("empresas_lista.html", {
        "request": request, "user": user, "empresas": empresas
    })

# 4. Formulario para EDITAR empresa
@router.get("/empresas/editar/{empresa_id}", response_class=HTMLResponse)
def form_editar_empresa(empresa_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresa = db.query(Empresa).filter(Empresa.id == empresa_id).first()
    vigias = db.query(Usuario).filter(Usuario.rol == "vigia").all()
    return templates.TemplateResponse("empresas_form.html", {
        "request": request, "user": user, "vigias": vigias, "empresa": empresa, "error": None
    })

# 5. Guardar EDICIÓN de empresa
@router.post("/empresas/editar/{empresa_id}", response_class=HTMLResponse)
def guardar_edicion_empresa(
    empresa_id: int,
    request: Request,
    nombre: str = Form(...),
    nit: str = Form(...),
    representante_legal: str = Form(...),
    num_empleados: int = Form(...),
    nivel_riesgo: str = Form(...),
    vigia_global_id: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    empresa = db.query(Empresa).filter(Empresa.id == empresa_id).first()
    if not empresa:
        return RedirectResponse(url="/empresas/lista", status_code=302)

    # Verificar si el NIT ya existe en OTRA empresa
    existe = db.query(Empresa).filter(Empresa.nit == nit, Empresa.id != empresa_id).first()
    if existe:
        vigias = db.query(Usuario).filter(Usuario.rol == "vigia").all()
        return templates.TemplateResponse("empresas_form.html", {
            "request": request, "user": user, "vigias": vigias, "empresa": empresa,
            "error": f"El NIT {nit} ya está registrado en otra empresa"
        })

    vigia_id = int(vigia_global_id) if vigia_global_id and vigia_global_id != "" else None

    empresa.nombre = nombre
    empresa.nit = nit
    empresa.representante_legal = representante_legal
    empresa.num_empleados = num_empleados
    empresa.nivel_riesgo = nivel_riesgo
    empresa.vigia_global_id = vigia_id
    
    db.commit()
    return RedirectResponse(url="/empresas/lista", status_code=302)

# 6. Ruta para ELIMINAR una empresa (solo admin)
@router.post("/empresas/eliminar/{empresa_id}", response_class=HTMLResponse)
def eliminar_empresa(empresa_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/empresas/lista", status_code=302)
    
    # Nota: si la empresa tiene centros/empleados, habría que borrarlos en cascada.
    # Por ahora solo borramos la empresa.
    db.query(Empresa).filter(Empresa.id == empresa_id).delete()
    db.commit()
    
    return RedirectResponse(url="/empresas/lista", status_code=302)