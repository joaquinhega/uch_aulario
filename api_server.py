from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import JSONResponse
import uvicorn
from dotenv import load_dotenv
from typing import List, Optional, Dict, Any

from app.data.models import AsignacionRequest, AsignacionResponse, UserLogged
from app.data.database import initialize_db, create_db_connection 
from app.core.gestor_aula import GestorAulas
from datetime import time, datetime

load_dotenv()
initialize_db() 

app = FastAPI(
    title="UCH Aulario",
    description="Backend gestión de aulario.",
    version="1.0.0"
)

gestor = GestorAulas()
security = HTTPBasic() 

# AUTENTICACION
def authenticate_user(credentials: HTTPBasicCredentials = Depends(security)) -> UserLogged:
    conn = create_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Error de conexión al servidor.")
    
    cursor = conn.cursor(dictionary=True)
    try:
        query = "SELECT username, carrera, rol, password_hash FROM Usuarios WHERE username = %s"
        cursor.execute(query, (credentials.username,))
        user_data = cursor.fetchone()

        if user_data and user_data['password_hash'] == credentials.password:
            token = f"TOKEN_{user_data['username']}_{datetime.now().timestamp()}"
            return UserLogged(
                username=user_data['username'], 
                carrera=user_data['carrera'], 
                rol=user_data['rol'], 
                token=token
            )
        
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas",
            headers={"WWW-Authenticate": "Basic"},
        )
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# LOGIN
@app.post("/login", response_model=UserLogged)
def login(user: UserLogged = Depends(authenticate_user)):
    return user

# FILTRO POR RANGO HORARIO Y DÍA
@app.get("/aulas/estado", response_model=List[Dict[str, Any]]) 
async def get_estado_aulario(
    dia: Optional[str] = None, 
    h_start: Optional[str] = None,  
    h_end: Optional[str] = None,    
    user: UserLogged = Depends(authenticate_user) 
):
    h_start_obj = None
    h_end_obj = None
    
    if h_start:
        try:
            h_start_obj = time.fromisoformat(h_start)
            h_end_obj = time.fromisoformat(h_end)
        except ValueError:
            raise HTTPException(status_code=400, detail="Formato de hora invalido.")
            
    try:
        estado = gestor.get_estado_aulario(
            dia_semana=dia, 
            hora_inicio=h_start_obj, 
            hora_fin=h_end_obj
        )
        
        if not estado:
            return JSONResponse(content={"message": "No se encontraron datos para los filtros aplicados."}, status_code=200)

        return estado
        
    except Exception as e:
        print(f"Error al obtener estado del aulario: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor.")


# ASIGNACIÓN DE AULA
@app.post("/aulas/asignar", response_model=AsignacionResponse)
def asignar_aula(
    request: AsignacionRequest,
    user: UserLogged = Depends(authenticate_user)
):
    if request.hora_fin_reserva <= request.hora_inicio_reserva:
        raise HTTPException(status_code=400, detail="La hora de fin debe ser posterior a la hora de inicio.")

    try:
        if gestor.asignar_aula(request, user.carrera):
            
            return AsignacionResponse(
                asignacion_id=0,
                aula_nombre=f"Aula ID {request.aula_id}",
                horario=f"De {request.hora_inicio_reserva.strftime('%H:%M')} a {request.hora_fin_reserva.strftime('%H:%M')}",
                materia=request.materia,
                fecha_reserva=datetime.now(),
                mensaje="Asignación confirmada."
            )
        else:
            raise HTTPException(status_code=409, detail="El aula ya está asignada y se solapa con el rango solicitado.")
            
    except Exception as e:
        print(f"Error en asignación: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor durante la asignación.")


# LIBERACIÓN
@app.delete("/aulas/liberar/{aula_id}")
def liberar_aula(
    aula_id: int, 
    h_start: str,
    user: UserLogged = Depends(authenticate_user)
):
    try:
        dt_start = datetime.fromisoformat(h_start)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha y hora invalido.")

    try:
        if gestor.liberar_aula(aula_id, dt_start):
            return {"message": f"Aula ID {aula_id} liberada exitosamente."}
        else:
            raise HTTPException(status_code=404, detail="La reserva no fue encontrada o la liberación falló.")
            
    except Exception as e:
        print(f"Error en liberación: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor durante la liberación.")

if __name__ == "__main__":
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)