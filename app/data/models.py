from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, time

# Autenticación
class UserAuth(BaseModel):
    username: str
    password: str

# Login
class UserLogged(BaseModel):
    username: str
    carrera: str
    rol: str
    token: str = Field(..., description="Token simple para simular autenticación.")

#  Aula (Recurso Fijo)
class Aula(BaseModel):
    aula_id: int
    nombre: str
    capacidad: int

#  Bloque Horario
class BloqueHorario(BaseModel):
    bloque_id: int
    dia_semana: str
    hora_inicio: time
    hora_fin: time

# Estado General de un Aula
class EstadoAula(BaseModel):
    aula_id: int
    bloque_id: int
    aula_nombre: str
    horario_inicio: time
    horario_fin: time
    dia_semana: str
    estado: str 
    materia_asignada: Optional[str] = None
    carrera_asignada: Optional[str] = None 

# POST
class AsignacionRequest(BaseModel):
    aula_id: int = Field(..., description="ID del aula a reservar")
    hora_inicio_reserva: datetime = Field(..., description="Inicio de la reserva")
    hora_fin_reserva: datetime = Field(..., description="Fin de la reserva")
    materia: str = Field(..., description="Materia")
    docente: Optional[str] = Field(None, description="Docente")

# Response de la asignación
class AsignacionResponse(BaseModel):
    asignacion_id: int = Field(..., description="ID asignación")
    aula_nombre: str
    horario: str 
    materia: str
    fecha_reserva: datetime
    mensaje: str = "Asignación exitosa."