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

# 3. Guardar empleado nuevo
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
    nivel_educativo: str = Form(None),
    estrato: int = Form(None),
    etnia: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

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
        celular_contacto=celular_contacto,
        nivel_educativo=nivel_educativo, estrato=estrato, etnia=etnia
    )
    db.add(nuevo_empleado)
    db.commit()
    return RedirectResponse(url="/empleados/lista", status_code=302)

# 4. Ver detalle de un empleado
@router.get("/empleados/ver/{empleado_id}", response_class=HTMLResponse)
def ver_empleado(empleado_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empleado = db.query(Empleado).filter(Empleado.id == empleado_id).first()
    if not empleado:
        return RedirectResponse(url="/empleados/lista", status_code=302)
    
    return templates.TemplateResponse("empleados_detalle.html", {
        "request": request, "user": user, "empleado": empleado
    })

# 5. Formulario para EDITAR empleado
@router.get("/empleados/editar/{empleado_id}", response_class=HTMLResponse)
def form_editar_empleado(empleado_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/empleados/lista", status_code=302)
    
    empleado = db.query(Empleado).filter(Empleado.id == empleado_id).first()
    if not empleado:
        return RedirectResponse(url="/empleados/lista", status_code=302)
    
    empresas = db.query(Empresa).all()
    centros = db.query(CentroTrabajo).all()
    return templates.TemplateResponse("empleados_editar.html", {
        "request": request, "user": user, "empleado": empleado,
        "empresas": empresas, "centros": centros, "error": None
    })

# 6. Guardar edición de empleado
@router.post("/empleados/editar/{empleado_id}", response_class=HTMLResponse)
def guardar_edicion_empleado(
    empleado_id: int,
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
    nivel_educativo: str = Form(None),
    estrato: int = Form(None),
    etnia: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url="/empleados/lista", status_code=302)
    
    emp = db.query(Empleado).filter(Empleado.id == empleado_id).first()
    if emp:
        emp.empresa_id = empresa_id
        emp.centro_trabajo_id = centro_trabajo_id
        emp.nombre_completo = nombre_completo
        emp.tipo_documento = tipo_documento
        emp.numero_documento = numero_documento
        emp.fecha_nacimiento = fecha_nacimiento
        emp.sexo = sexo
        emp.direccion = direccion
        emp.barrio = barrio
        emp.localidad = localidad
        emp.celular = celular
        emp.cargo = cargo
        emp.tipo_contrato = tipo_contrato
        emp.fecha_ingreso = fecha_ingreso
        emp.arl = arl
        emp.eps = eps
        emp.nombre_contacto = nombre_contacto
        emp.parentesco = parentesco
        emp.celular_contacto = celular_contacto
        emp.nivel_educativo = nivel_educativo
        emp.estrato = estrato
        emp.etnia = etnia
        db.commit()
        return RedirectResponse(url=f"/empleados/ver/{empleado_id}", status_code=302)
    
    return RedirectResponse(url="/empleados/lista", status_code=302)

# 7. Eliminar empleado (solo admin)
@router.post("/empleados/eliminar/{empleado_id}", response_class=HTMLResponse)
def eliminar_empleado(empleado_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/empleados/lista", status_code=302)
    
    db.query(Empleado).filter(Empleado.id == empleado_id).delete()
    db.commit()
    
    return RedirectResponse(url="/empleados/lista", status_code=302)