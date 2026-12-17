from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import Empleado, Empresa, CentroTrabajo, Usuario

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

# 1. Lista de empleados
@router.get("/empleados/lista", response_class=HTMLResponse)
def lista_empleados(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empleados = db.query(Empleado).all()
    return templates.TemplateResponse("empleados_lista.html", {
        "request": request, "user": user, "empleados": empleados
    })

# 2. Formulario nuevo empleado
@router.get("/empleados/nuevo", response_class=HTMLResponse)
def form_nuevo_empleado(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    centros = db.query(CentroTrabajo).all()
    return templates.TemplateResponse("empleados_form.html", {
        "request": request, "user": user, "empresas": empresas, "centros": centros, "error": None
    })

# 3. Guardar empleado
@router.post("/empleados/nuevo", response_class=HTMLResponse)
def guardar_empleado(
    request: Request,
    empresa_id: int = Form(...),
    centro_trabajo_id: int = Form(...),
    nombre_completo: str = Form(...),
    tipo_documento: str = Form(...),
    numero_documento: str = Form(...),
    fecha_nacimiento: str = Form(None),
    sexo: str = Form(None),
    direccion: str = Form(None),
    barrio: str = Form(None),
    localidad: str = Form(None),
    celular: str = Form(None),
    cargo: str = Form(None),
    tipo_contrato: str = Form(None),
    fecha_ingreso: str = Form(None),
    arl: str = Form(None),
    eps: str = Form(None),
    nombre_contacto: str = Form(None),
    parentesco: str = Form(None),
    celular_contacto: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    # Verificar si el documento ya existe
    existe = db.query(Empleado).filter(Empleado.numero_documento == numero_documento).first()
    if existe:
        empresas = db.query(Empresa).all()
        centros = db.query(CentroTrabajo).all()
        return templates.TemplateResponse("empleados_form.html", {
            "request": request, "user": user, "empresas": empresas, "centros": centros,
            "error": f"Ya existe un empleado con el documento {numero_documento}"
        })

    nuevo_empleado = Empleado(
        empresa_id=empresa_id, centro_trabajo_id=centro_trabajo_id,
        nombre_completo=nombre_completo, tipo_documento=tipo_documento,
        numero_documento=numero_documento, fecha_nacimiento=fecha_nacimiento,
        sexo=sexo, direccion=direccion, barrio=barrio, localidad=localidad,
        celular=celular, cargo=cargo, tipo_contrato=tipo_contrato,
        fecha_ingreso=fecha_ingreso, arl=arl, eps=eps,
        nombre_contacto=nombre_contacto, parentesco=parentesco,
        celular_contacto=celular_contacto
    )
    db.add(nuevo_empleado)
    db.commit()
    return RedirectResponse(url="/empleados/lista", status_code=302)

# 4. Ruta para ELIMINAR un empleado (solo admin)
@router.post("/empleados/eliminar/{empleado_id}", response_class=HTMLResponse)
def eliminar_empleado(empleado_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/empleados/lista", status_code=302)
    
    db.query(Empleado).filter(Empleado.id == empleado_id).delete()
    db.commit()
    
    return RedirectResponse(url="/empleados/lista", status_code=302)