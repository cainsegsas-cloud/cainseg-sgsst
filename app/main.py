from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import engine, Base, get_db
from app.models import Usuario
from app.auth import hash_password, verify_password, create_access_token, decode_token
from app.empresas import router as empresas_router
from app.usuarios import router as usuarios_router
from app.centros import router as centros_router
from app.empleados import router as empleados_router
from app.centros import router as centros_router
from app.empleados import router as empleados_router
from app.examenes import router as examenes_router
from app.documentos import router as documentos_router
from app.tickets import router as tickets_router
from app.prospectos import router as prospectos_router
from app.comisiones import router as comisiones_router
from app.cursos import router as cursos_router
from app.sgsst import router as sgsst_router
from app.cumplimiento import router as cumplimiento_router
from app.planes import router as planes_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Cainseg SAS - SG-SST")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

def crear_admin_inicial():
    db = next(get_db())
    if not db.query(Usuario).filter(Usuario.email == "admin@cainseg.com").first():
        admin = Usuario(
            nombre="Administrador Cainseg",
            email="admin@cainseg.com",
            password_hash=hash_password("Cainseg2024*"),
            rol="admin",
        )
        db.add(admin)
        db.commit()
    db.close()

crear_admin_inicial()

@app.get("/", response_class=HTMLResponse)
def raiz():
    return RedirectResponse(url="/login", status_code=302)

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})

@app.post("/login", response_class=HTMLResponse)
def login_post(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(Usuario).filter(Usuario.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            "login.html", {"request": request, "error": "Credenciales incorrectas"}
        )
    token = create_access_token({"sub": user.email, "rol": user.rol, "nombre": user.nombre})
    response = RedirectResponse(url="/dashboard", status_code=302)
    response.set_cookie(key="access_token", value=token, httponly=True, max_age=28800, samesite="lax")
    return response

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if not token:
        return RedirectResponse(url="/login", status_code=302)
    payload = decode_token(token)
    if not payload:
        return RedirectResponse(url="/login", status_code=302)
    user = db.query(Usuario).filter(Usuario.email == payload.get("sub")).first()
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    from app.models import Empresa, Ticket, ExamenOcupacional
    
    total_empresas = db.query(Empresa).count()
    tickets_abiertos = db.query(Ticket).filter(Ticket.estado != "Resuelto").count()
    total_examenes = db.query(ExamenOcupacional).count()

    return templates.TemplateResponse("dashboard.html", {
        "request": request, 
        "user": user,
        "total_empresas": total_empresas,
        "tickets_abiertos": tickets_abiertos,
        "total_examenes": total_examenes
    })
app.include_router(empresas_router)
app.include_router(usuarios_router)
app.include_router(centros_router)
app.include_router(empleados_router)
app.include_router(centros_router)
app.include_router(empleados_router)
app.include_router(examenes_router)
app.include_router(documentos_router)
app.include_router(tickets_router)
app.include_router(prospectos_router)
app.include_router(comisiones_router)
app.include_router(cursos_router)
app.include_router(sgsst_router)
app.include_router(cumplimiento_router)
app.include_router(planes_router)
@app.get("/test_upload", response_class=HTMLResponse)
def test_upload_form(request: Request):
    return templates.TemplateResponse("test_upload.html", {"request": request})

@app.post("/test_upload")
async def test_upload_post(request: Request):
    form_data = await request.form()
    archivo = form_data.get("mi_archivo")
    print("DEBUG TEST UPLOAD:", archivo, type(archivo))
    return {"mensaje": "Prueba recibida", "archivo": str(archivo)}
@app.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("access_token")
    return response