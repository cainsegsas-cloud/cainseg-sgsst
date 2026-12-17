from fastapi import APIRouter, Request, Depends, Form, File, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import shutil
import os
from app.database import get_db
from app.auth import decode_token
from app.models import DocumentoEmpresa, Empresa, Usuario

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

# 1. Lista de documentos
@router.get("/documentos/lista", response_class=HTMLResponse)
def lista_documentos(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    documentos = db.query(DocumentoEmpresa).all()
    return templates.TemplateResponse("documentos_lista.html", {
        "request": request, "user": user, "documentos": documentos
    })

# 2. Formulario para subir documento
@router.get("/documentos/nuevo", response_class=HTMLResponse)
def form_nuevo_documento(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    return templates.TemplateResponse("documentos_form.html", {
        "request": request, "user": user, "empresas": empresas, "error": None
    })

# 3. Guardar documento
@router.post("/documentos/nuevo", response_class=HTMLResponse)
def guardar_documento(
    request: Request,
    empresa_id: int = Form(...),
    tipo_documento: str = Form(...),
    nombre_documento: str = Form(...),
    fecha_vencimiento: str = Form(None),
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    os.makedirs("app/static/uploads", exist_ok=True)
    nombre_seguro = f"doc_{empresa_id}_{archivo.filename}"
    ruta_archivo = f"/static/uploads/{nombre_seguro}"
    
    with open(f"app/static/uploads/{nombre_seguro}", "wb") as buffer:
        shutil.copyfileobj(archivo.file, buffer)

    nuevo_doc = DocumentoEmpresa(
        empresa_id=empresa_id,
        tipo_documento=tipo_documento,
        nombre_documento=nombre_documento,
        fecha_vencimiento=fecha_vencimiento,
        archivo=ruta_archivo
    )
    db.add(nuevo_doc)
    db.commit()
    return RedirectResponse(url="/documentos/lista", status_code=302)

# 4. Ruta para ELIMINAR un documento (solo admin)
@router.post("/documentos/eliminar/{documento_id}", response_class=HTMLResponse)
def eliminar_documento(documento_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/documentos/lista", status_code=302)
    
    db.query(DocumentoEmpresa).filter(DocumentoEmpresa.id == documento_id).delete()
    db.commit()
    
    return RedirectResponse(url="/documentos/lista", status_code=302)