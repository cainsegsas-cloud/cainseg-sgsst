from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    rol = Column(String, nullable=False)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class Empresa(Base):
    __tablename__ = "empresas"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    nit = Column(String, unique=True, index=True, nullable=False)
    representante_legal = Column(String)
    num_empleados = Column(Integer, default=0)
    nivel_riesgo = Column(String)
    vigia_global_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    activa = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
class CentroTrabajo(Base):
    __tablename__ = "centros_trabajo"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    nombre_sede = Column(String, nullable=False)
    direccion = Column(String, nullable=False)
    telefono = Column(String, nullable=True)
    vigia_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
class Empleado(Base):
    __tablename__ = "empleados"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    centro_trabajo_id = Column(Integer, ForeignKey("centros_trabajo.id"), nullable=False)
    
    # Datos personales
    nombre_completo = Column(String, nullable=False)
    tipo_documento = Column(String, nullable=False)
    numero_documento = Column(String, unique=True, index=True, nullable=False)
    fecha_nacimiento = Column(String, nullable=True)
    sexo = Column(String, nullable=True)
    
    # Contacto
    direccion = Column(String, nullable=True)
    barrio = Column(String, nullable=True)
    localidad = Column(String, nullable=True)
    celular = Column(String, nullable=True)
    
    # Datos laborales
    cargo = Column(String, nullable=True)
    tipo_contrato = Column(String, nullable=True)
    fecha_ingreso = Column(String, nullable=True)
    arl = Column(String, nullable=True)
    eps = Column(String, nullable=True)
    
    # Contacto de emergencia
    nombre_contacto = Column(String, nullable=True)
    parentesco = Column(String, nullable=True)
    celular_contacto = Column(String, nullable=True)

    # Perfil sociodemográfico
    nivel_educativo = Column(String, nullable=True)
    estrato = Column(Integer, nullable=True)
    etnia = Column(String, nullable=True)
    
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class ExamenOcupacional(Base):

    __tablename__ = "examenes_ocupacionales"

    id = Column(Integer, primary_key=True, index=True)
    empleado_id = Column(Integer, ForeignKey("empleados.id"), nullable=False)
    tipo = Column(String, nullable=False)  # ingreso, periódico, egreso
    fecha_examen = Column(String, nullable=False)
    fecha_vencimiento = Column(String, nullable=True)
    concepto = Column(String, nullable=True) # apto, con restricciones, no apto
    archivo = Column(String, nullable=True)  # Aquí guardaremos la ruta del PDF
    created_at = Column(DateTime, server_default=func.now())

class DocumentoEmpresa(Base):

    __tablename__ = "documentos_empresa"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    tipo_documento = Column(String, nullable=False)
    nombre_documento = Column(String, nullable=False)
    fecha_vencimiento = Column(String, nullable=True)
    archivo = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    creado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    tipo = Column(String, nullable=False) # accidente, enfermedad, solicitud
    descripcion = Column(String, nullable=False)
    estado = Column(String, default="Abierto") # Abierto, Asignado, En Proceso, Resuelto, Cerrado
    nivel_requerido = Column(String, nullable=True) # 1, 2 o 3 (lo asigna el admin)
    asesor_asignado_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class Prospecto(Base):
    __tablename__ = "prospectos"

    id = Column(Integer, primary_key=True, index=True)
    asesor_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    nombre_empresa = Column(String, nullable=False)
    nit = Column(String, nullable=True)
    contacto = Column(String, nullable=False)
    telefono = Column(String, nullable=True)
    email = Column(String, nullable=True)
    num_empleados = Column(Integer, nullable=True)
    estado = Column(String, default="Nuevo") # Nuevo, Valoración, Estudio, Cotización, Ganado, Perdido
    created_at = Column(DateTime, server_default=func.now())

class ActividadProspecto(Base):
    __tablename__ = "actividades_prospecto"

    id = Column(Integer, primary_key=True, index=True)
    prospecto_id = Column(Integer, ForeignKey("prospectos.id"), nullable=False)
    tipo = Column(String, nullable=False) # llamada, visita, estudio, cotizacion
    descripcion = Column(String, nullable=True)
    archivo = Column(String, nullable=True) # Para subir el estudio o la cotización
    created_at = Column(DateTime, server_default=func.now())

class Comision(Base):
    __tablename__ = "comisiones"

    id = Column(Integer, primary_key=True, index=True)
    asesor_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    prospecto_id = Column(Integer, ForeignKey("prospectos.id"), nullable=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=True)
    monto_contrato = Column(Integer, nullable=False)
    porcentaje = Column(Integer, nullable=False) # Ej: 10 para 10%
    monto_comision = Column(Integer, nullable=False)
    estado = Column(String, default="Pendiente") # Pendiente, Pagada
    created_at = Column(DateTime, server_default=func.now())

class Curso(Base):
    __tablename__ = "cursos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, nullable=False)
    descripcion = Column(String, nullable=True)
    precio = Column(Integer, nullable=False)
    duracion = Column(String, nullable=True) # Ej: "50 horas", "2 días"
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

class InscripcionCurso(Base):
    __tablename__ = "inscripciones_cursos"

    id = Column(Integer, primary_key=True, index=True)
    curso_id = Column(Integer, ForeignKey("cursos.id"), nullable=False)
    nombre_participante = Column(String, nullable=False)
    documento = Column(String, nullable=True)
    telefono = Column(String, nullable=True)
    email = Column(String, nullable=True)
    estado = Column(String, default="Inscrito") # Inscrito, Aprobado, Reprobado
    created_at = Column(DateTime, server_default=func.now())

class RegistroSGSST(Base):
    __tablename__ = "registros_sgsst"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    creado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    tipo_registro = Column(String, nullable=False) # Matriz Riesgos, Inspeccion, Plan Emergencia, Indicador, Accidente
    titulo = Column(String, nullable=False)
    descripcion = Column(String, nullable=False)
    fecha = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class HistorialTicket(Base):
    __tablename__ = "historial_tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    accion = Column(String, nullable=False) # Creado, Asignado, Resuelto
    realizado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    comentario = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class Evaluacion0312(Base):
    __tablename__ = "evaluaciones_0312"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    anio = Column(Integer, nullable=False)
    fecha_evaluacion = Column(String, nullable=True)
    porcentaje_total = Column(Integer, default=0)
    estado = Column(String, default="Crítico")
    evaluado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

class RespuestaEstandar(Base):
    __tablename__ = "respuestas_estandar"

    id = Column(Integer, primary_key=True, index=True)
    evaluacion_id = Column(Integer, ForeignKey("evaluaciones_0312.id"), nullable=False)
    codigo_estandar = Column(String, nullable=False)
    ciclo = Column(String, nullable=False)  # Planear, Hacer, Verificar, Actuar
    cumple = Column(Boolean, default=False)
    no_aplica = Column(Boolean, default=False)
    documento_soporte = Column(String, nullable=True)
    observacion = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

class PlanActividad(Base):
    __tablename__ = "plan_actividades"

    id = Column(Integer, primary_key=True, index=True)
    empresa_id = Column(Integer, ForeignKey("empresas.id"), nullable=False)
    tipo_plan = Column(String, nullable=False)
    mes = Column(String, nullable=False)
    actividad = Column(String, nullable=False)
    estado = Column(String, default="Pendiente")
    asesor_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())