from fastapi import APIRouter, Request, Depends, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os
import shutil
from app.database import get_db
from app.auth import decode_token
from app.models import CasoAccidente, Empresa, Ticket, Usuario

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

# 1. Lista de empresas para ver accidentalidad
@router.get("/accidentes/lista", response_class=HTMLResponse)
def lista_accidentes(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    return templates.TemplateResponse("accidentes_lista.html", {
        "request": request, "user": user, "empresas": empresas
    })

# 2. Ver / registrar casos de una empresa + indicadores
@router.get("/accidentes/ver/{empresa_id}", response_class=HTMLResponse)
def ver_accidentes(empresa_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresa = db.query(Empresa).filter(Empresa.id == empresa_id).first()
    if not empresa:
        return RedirectResponse(url="/accidentes/lista", status_code=302)
    
    casos = db.query(CasoAccidente).filter(CasoAccidente.empresa_id == empresa_id).all()
    tickets = db.query(Ticket).filter(Ticket.empresa_id == empresa_id).all()
    
    # Cálculo de indicadores
    total_trabajadores = empresa.num_empleados or 1
    total_casos = len(casos)
    accidentes = [c for c in casos if c.tipo == "Accidente"]
    incidentes = [c for c in casos if c.tipo == "Incidente"]
    enfermedades = [c for c in casos if c.tipo == "Enfermedad"]
    dias_perdidos = sum(c.dias_perdidos or 0 for c in casos)
    
    frecuencia = round((len(accidentes) / total_trabajadores) * 100, 2) if total_trabajadores else 0
    severidad = round((dias_perdidos / total_trabajadores) * 100, 2) if total_trabajadores else 0
    mortalidad = round((sum(1 for c in casos if c.gravedad == "Mortal") / total_trabajadores) * 100, 2) if total_trabajadores else 0
    prevalencia = round((len(enfermedades) / total_trabajadores) * 100, 2) if total_trabajadores else 0
    incidencia = round((len(accidentes) / total_trabajadores) * 100, 2) if total_trabajadores else 0
    ausentismo = round((dias_perdidos / (total_trabajadores * 30)) * 100, 2) if total_trabajadores else 0
    
    return templates.TemplateResponse("accidentes_form.html", {
        "request": request, "user": user, "empresa": empresa,
        "casos": casos, "tickets": tickets,
        "total_casos": total_casos, "accidentes": len(accidentes),
        "incidentes": len(incidentes), "enfermedades": len(enfermedades),
        "frecuencia": frecuencia, "severidad": severidad,
        "mortalidad": mortalidad, "prevalencia": prevalencia,
        "incidencia": incidencia, "ausentismo": ausentismo
    })

# 3. Agregar nuevo caso (solo admin y asesores)
@router.post("/accidentes/agregar/{empresa_id}", response_class=HTMLResponse)
async def agregar_caso(
    empresa_id: int,
    request: Request,
    tipo: str = Form(...),
    fecha: str = Form(...),
    descripcion: str = Form(...),
    gravedad: str = Form(None),
    dias_perdidos: int = Form(0),
    ticket_id: str = Form(None),
    archivo: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol not in ['admin', 'asesor_n1', 'asesor_n2', 'asesor_n3']:
        return RedirectResponse(url=f"/accidentes/ver/{empresa_id}", status_code=302)
    
    ruta_guardada = None
    if archivo and archivo.filename != "":
        os.makedirs("app/static/uploads", exist_ok=True)
        nombre_seguro = f"acc_{empresa_id}_{archivo.filename}"
        ruta_guardada = f"/static/uploads/{nombre_seguro}"
        with open(f"app/static/uploads/{nombre_seguro}", "wb") as buffer:
            shutil.copyfileobj(archivo.file, buffer)
    
    nuevo_caso = CasoAccidente(
        empresa_id=empresa_id,
        ticket_id=int(ticket_id) if ticket_id and ticket_id != "" else None,
        tipo=tipo,
        fecha=fecha,
        descripcion=descripcion,
        gravedad=gravedad,
        dias_perdidos=dias_perdidos,
        archivo=ruta_guardada,
        creado_por_id=user.id
    )
    db.add(nuevo_caso)
    db.commit()
    return RedirectResponse(url=f"/accidentes/ver/{empresa_id}", status_code=302)

# 4. Eliminar caso (solo admin)
@router.post("/accidentes/eliminar/{caso_id}", response_class=HTMLResponse)
def eliminar_caso(caso_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/accidentes/lista", status_code=302)
    
    caso = db.query(CasoAccidente).filter(CasoAccidente.id == caso_id).first()
    if caso:
        empresa_id = caso.empresa_id
        db.query(CasoAccidente).filter(CasoAccidente.id == caso_id).delete()
        db.commit()
        return RedirectResponse(url=f"/accidentes/ver/{empresa_id}", status_code=302)
    
    return RedirectResponse(url="/accidentes/lista", status_code=302)