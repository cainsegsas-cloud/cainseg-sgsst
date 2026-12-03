from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import decode_token
from app.models import Ticket, Empresa, Usuario, HistorialTicket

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

# 1. Lista de tickets
@router.get("/tickets/lista", response_class=HTMLResponse)
def lista_tickets(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    if user.rol == 'admin':
        tickets = db.query(Ticket).all()
    else:
        tickets = db.query(Ticket).all()
        
    return templates.TemplateResponse("tickets_lista.html", {
        "request": request, "user": user, "tickets": tickets
    })

# 2. Formulario para crear ticket (lo usa el Vigía)
@router.get("/tickets/nuevo", response_class=HTMLResponse)
def form_nuevo_ticket(request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    empresas = db.query(Empresa).all()
    return templates.TemplateResponse("tickets_form.html", {
        "request": request, "user": user, "empresas": empresas, "error": None
    })

# 3. Guardar ticket (AHORA CON HISTORIAL)
@router.post("/tickets/nuevo", response_class=HTMLResponse)
def guardar_ticket(
    request: Request,
    empresa_id: int = Form(...),
    tipo: str = Form(...),
    descripcion: str = Form(...),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    nuevo_ticket = Ticket(
        empresa_id=empresa_id,
        creado_por_id=user.id,
        tipo=tipo,
        descripcion=descripcion,
        estado="Abierto"
    )
    db.add(nuevo_ticket)
    db.commit()
    db.refresh(nuevo_ticket)

    # Guardar en el historial
    historial = HistorialTicket(
        ticket_id=nuevo_ticket.id,
        accion="Creado",
        realizado_por_id=user.id,
        comentario="Ticket reportado inicialmente."
    )
    db.add(historial)
    db.commit()
    
    return RedirectResponse(url="/tickets/lista", status_code=302)

# 4. Ver detalle del ticket (AHORA CON HISTORIAL)
@router.get("/tickets/ver/{ticket_id}", response_class=HTMLResponse)
def ver_ticket(ticket_id: int, request: Request, db: Session = Depends(get_db)):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        return RedirectResponse(url="/tickets/lista", status_code=302)
        
    asesores = db.query(Usuario).filter(Usuario.rol.in_(["asesor_n1", "asesor_n2", "asesor_n3"])).all()
    historial = db.query(HistorialTicket).filter(HistorialTicket.ticket_id == ticket_id).order_by(HistorialTicket.created_at.asc()).all()
    
    return templates.TemplateResponse("tickets_detalle.html", {
        "request": request, "user": user, "ticket": ticket, "asesores": asesores, "historial": historial
    })

# 5. Asignar nivel y asesor al ticket (AHORA CON HISTORIAL)
@router.post("/tickets/asignar/{ticket_id}", response_class=HTMLResponse)
def asignar_ticket(
    ticket_id: int,
    request: Request,
    nivel_requerido: str = Form(...),
    asesor_asignado_id: str = Form(None),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user or user.rol != 'admin':
        return RedirectResponse(url="/dashboard", status_code=302)

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket:
        ticket.nivel_requerido = nivel_requerido
        ticket.asesor_asignado_id = int(asesor_asignado_id) if asesor_asignado_id else None
        ticket.estado = "Asignado"
        db.commit()
        
        # Guardar en el historial
        historial = HistorialTicket(
            ticket_id=ticket.id,
            accion="Asignado",
            realizado_por_id=user.id,
            comentario=f"Ticket asignado al nivel {nivel_requerido}."
        )
        db.add(historial)
        db.commit()
        
    return RedirectResponse(url="/tickets/lista", status_code=302)

# 6. Resolver ticket (AHORA CON HISTORIAL)
@router.post("/tickets/resolver/{ticket_id}", response_class=HTMLResponse)
def resolver_ticket(
    ticket_id: int,
    request: Request,
    comentario_resolucion: str = Form(...),
    db: Session = Depends(get_db)
):
    user = obtener_usuario(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket:
        ticket.descripcion += f"\n\n--- RESOLUCIÓN POR {user.nombre} ---\n{comentario_resolucion}"
        ticket.estado = "Resuelto"
        db.commit()
        
        # Guardar en el historial
        historial = HistorialTicket(
            ticket_id=ticket.id,
            accion="Resuelto",
            realizado_por_id=user.id,
            comentario=comentario_resolucion
        )
        db.add(historial)
        db.commit()
        
    return RedirectResponse(url="/tickets/lista", status_code=302)