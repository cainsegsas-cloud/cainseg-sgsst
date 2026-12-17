from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import Curso, InscripcionCurso, Usuario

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

# 1. Lista de cursos (Catálogo)
@router.get("/cursos/lista", response_class=HTMLResponse)
def lista_cursos(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    cursos = db.query(Curso).all()
    return templates.TemplateResponse("cursos_lista.html", {
        "request": request, "user": user, "cursos": cursos
    })

# 2. Formulario para nuevo curso (solo admin)
@router.get("/cursos/nuevo", response_class=HTMLResponse)
def form_nuevo_curso(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/cursos/lista", status_code=302)
    return templates.TemplateResponse("cursos_form.html", {
        "request": request, "user": user, "error": None
    })

# 3. Guardar curso
@router.post("/cursos/nuevo", response_class=HTMLResponse)
def guardar_curso(
    request: Request,
    nombre: str = Form(...),
    descripcion: str = Form(None),
    precio: int = Form(...),
    duracion: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/cursos/lista", status_code=302)

    nuevo_curso = Curso(
        nombre=nombre, descripcion=descripcion,
        precio=precio, duracion=duracion
    )
    db.add(nuevo_curso)
    db.commit()
    return RedirectResponse(url="/cursos/lista", status_code=302)

# 4. Formulario para inscribir a un participante
@router.get("/cursos/inscribir/{curso_id}", response_class=HTMLResponse)
def form_inscribir(curso_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    curso = db.query(Curso).filter(Curso.id == curso_id).first()
    return templates.TemplateResponse("cursos_inscribir.html", {
        "request": request, "user": user, "curso": curso, "error": None
    })

# 5. Guardar inscripción
@router.post("/cursos/inscribir/{curso_id}", response_class=HTMLResponse)
def guardar_inscripcion(
    curso_id: int,
    request: Request,
    nombre_participante: str = Form(...),
    documento: str = Form(None),
    telefono: str = Form(None),
    email: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    nueva_inscripcion = InscripcionCurso(
        curso_id=curso_id, nombre_participante=nombre_participante,
        documento=documento, telefono=telefono, email=email
    )
    db.add(nueva_inscripcion)
    db.commit()
    return RedirectResponse(url="/cursos/lista", status_code=302)

# 6. Ruta para ELIMINAR un curso (solo admin)
@router.post("/cursos/eliminar/{curso_id}", response_class=HTMLResponse)
def eliminar_curso(curso_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/cursos/lista", status_code=302)
    
    db.query(Curso).filter(Curso.id == curso_id).delete()
    db.commit()
    
    return RedirectResponse(url="/cursos/lista", status_code=302)