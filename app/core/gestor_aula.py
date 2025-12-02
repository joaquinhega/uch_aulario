import threading
from typing import List, Dict, Any, Optional
from datetime import time, datetime, timedelta
from mysql.connector import Error

from app.data.database import create_db_connection
from app.data.models import AsignacionRequest

class LockManager:
    def __init__(self):
        self.locks: Dict[int, threading.Lock] = {} 
        self._lock_access = threading.Lock()

    def get_lock(self, aula_id: int) -> threading.Lock:
        with self._lock_access:
            if aula_id not in self.locks:
                self.locks[aula_id] = threading.Lock()
            return self.locks[aula_id]

class GestorAulas:
    def __init__(self):
        self.lock_manager = LockManager()

    def _execute_query(self, query: str, params: tuple = None) -> List[Dict[str, Any]]:
        connection = create_db_connection()
        if not connection:
            return []
            
        cursor = connection.cursor(dictionary=True)
        results = []
        try:
            cursor.execute(query, params or ())
            results = cursor.fetchall()
        except Exception as e:
            print(f"Error en consulta SQL: {e}")
        finally:
            if cursor: cursor.close()
            if connection: connection.close()
            
        return results

    def get_estado_aulario(self, dia_semana: Optional[str] = None, 
                           hora_inicio: Optional[time] = None, 
                           hora_fin: Optional[time] = None) -> List[Dict[str, Any]]:

        target_day = next((i for i, day in enumerate(['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes']) if day == dia_semana), None)
        if target_day is None or hora_inicio is None or hora_fin is None:
            query = "SELECT aula_id, nombre AS aula_nombre, 0 AS reservado FROM Aulas ORDER BY aula_id"
            return self._execute_query(query)
        
        now = datetime.now()
        current_day = now.weekday() 
        days_ahead = target_day - current_day
        
        if days_ahead < 0: days_ahead += 7 
            
        target_date = now + timedelta(days=days_ahead)
        
        dt_start = target_date.replace(hour=hora_inicio.hour, minute=hora_inicio.minute, second=0, microsecond=0)
        dt_end = target_date.replace(hour=hora_fin.hour, minute=hora_fin.minute, second=0, microsecond=0)

        query = """
        SELECT 
            A.aula_id, A.nombre AS aula_nombre,
            S.asignacion_id, S.carrera, S.materia,
            S.hora_inicio_reserva, S.hora_fin_reserva
        FROM Aulas AS A
        LEFT JOIN Asignaciones AS S
            ON A.aula_id = S.aula_id AND (
                S.hora_inicio_reserva < %s AND S.hora_fin_reserva > %s
            )
        ORDER BY A.aula_id
        """
        params = (dt_end.strftime('%Y-%m-%d %H:%M:%S'), 
                  dt_start.strftime('%Y-%m-%d %H:%M:%S'))
                  
        db_results = self._execute_query(query, params)
        
        estado_aulario: List[Dict[str, Any]] = [] 
        
        for row in db_results:
            estado = "Libre"
            materia = None
            carrera = None
            
            if row['asignacion_id'] is not None:
                estado = "Ocupada"
                materia = row['materia']
                carrera = row['carrera']
            
            estado_aulario.append({
                'aula_id': row['aula_id'],
                'aula_nombre': row['aula_nombre'],
                'estado': estado,
                'materia_asignada': materia,
                'carrera_asignada': carrera,
                'reserva_inicio': row.get('hora_inicio_reserva'),
                'reserva_fin': row.get('hora_fin_reserva')
            })
        return estado_aulario

    # ejecuta consultas que modifican datos (INSERT, UPDATE, DELETE), sirve para asignar y liberar aulas
    def _execute_commit_query(self, query: str, params: tuple = None) -> bool:
        connection = create_db_connection()
        if not connection:
            return False
            
        cursor = connection.cursor()
        success = False
        try:
            cursor.execute(query, params or ())
            connection.commit()
            success = True
        except Error as e:
            print(f"Error en consulta de COMMIT: {e}") 
            connection.rollback()
        finally:
            if cursor: cursor.close()
            if connection: connection.close()
            
        return success

    def asignar_aula(self, request: AsignacionRequest, carrera: str) -> bool:
        aula_id = request.aula_id
        dt_start = request.hora_inicio_reserva
        dt_end = request.hora_fin_reserva
        
        resource_lock = self.lock_manager.get_lock(aula_id)

        with resource_lock:
            check_query = """
            SELECT asignacion_id FROM Asignaciones 
            WHERE aula_id = %s AND (
                hora_inicio_reserva < %s AND hora_fin_reserva > %s
            )
            LIMIT 1
            """
            params = (aula_id, dt_end.strftime('%Y-%m-%d %H:%M:%S'), dt_start.strftime('%Y-%m-%d %H:%M:%S'))
            
            if self._execute_query(check_query, params):
                return False 

            insert_query = """
            INSERT INTO Asignaciones 
            (aula_id, hora_inicio_reserva, hora_fin_reserva, carrera, materia, docente)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            params = (
                aula_id, 
                dt_start.strftime('%Y-%m-%d %H:%M:%S'), 
                dt_end.strftime('%Y-%m-%d %H:%M:%S'), 
                carrera, 
                request.materia, 
                request.docente
            )
            
            if self._execute_commit_query(insert_query, params):
                print(f"Asignación exitosa: Aula {aula_id} de {dt_start} a {dt_end}")
                return True
            else:
                return False
            

    def liberar_aula(self, aula_id: int, dt_start: datetime) -> bool: 
        resource_lock = self.lock_manager.get_lock(aula_id)
        
        with resource_lock:
            delete_query = """
            DELETE FROM Asignaciones 
            WHERE aula_id = %s AND hora_inicio_reserva = %s
            """
            params = (aula_id, dt_start.strftime('%Y-%m-%d %H:%M:%S'))
            
            if self._execute_commit_query(delete_query, params):
                print(f"Liberación exitosa: Aula {aula_id} desde {dt_start}")
                return True
            return False