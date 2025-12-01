import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta, time
from typing import Optional

load_dotenv(dotenv_path='./.env') 

# Credenciales de conexión
DB_HOST = "127.0.0.1" 
DB_PORT = os.getenv("DB_PORT", "3306") 
DB_USER = os.getenv("MYSQL_USER", "user_uch")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "user_secure_password")
DB_NAME = os.getenv("MYSQL_DATABASE", "uch_aulario_db")

def create_db_connection():
    connection = None
    try:
        connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        if connection and connection.is_connected():
            return connection
    except Error as e:
        print(f"Error al conectar a MySQL: {e}")
        return None

def populate_initial_data(connection):
    cursor = connection.cursor()
    try:
        aulas_data = [(f'A{i}', 50) for i in range(1, 11)]
        insert_aulas_query = "INSERT IGNORE INTO Aulas (nombre, capacidad) VALUES (%s, %s)"
        cursor.executemany(insert_aulas_query, aulas_data)

        usuarios_data = [
            ('adminDerecho', 'password123', 'Derecho', 'Admin'),
            ('adminSistemas', 'password123', 'Ing. Sistemas', 'Admin'),
        ]
        insert_users_query = """
        INSERT IGNORE INTO Usuarios (username, password_hash, carrera, rol) 
        VALUES (%s, %s, %s, %s)
        """
        cursor.executemany(insert_users_query, usuarios_data)

        connection.commit()
        print("Datos iniciales (Aulas y Usuarios) poblados/verificados.")

    except Error as e:
        print(f"Error al poblar datos: {e}")
    finally:
        if cursor: cursor.close()

def initialize_db():
    connection = create_db_connection()
    if connection is None:
        print("No se pudo establecer la conexión a la base de datos.")
        return
    
    print("Conexión a la Base de Datos MySQL exitosa.")

    create_tables_sql = """
    
    CREATE TABLE IF NOT EXISTS Usuarios (
        user_id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        carrera VARCHAR(100) NOT NULL,
        rol VARCHAR(50) NOT NULL DEFAULT 'Admin'
    );
    
    CREATE TABLE IF NOT EXISTS Aulas (
        aula_id INT AUTO_INCREMENT PRIMARY KEY,
        nombre VARCHAR(50) NOT NULL UNIQUE,
        capacidad INT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS Asignaciones (
        asignacion_id INT AUTO_INCREMENT PRIMARY KEY,
        aula_id INT,
        hora_inicio_reserva DATETIME NOT NULL,
        hora_fin_reserva DATETIME NOT NULL,
        carrera VARCHAR(100) NOT NULL,
        materia VARCHAR(100) NOT NULL,
        docente VARCHAR(100) NULL,
        fecha_reserva_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (aula_id) REFERENCES Aulas(aula_id)
    );
    """
    
    cursor = connection.cursor()
    try:
        commands = create_tables_sql.split(';')
        for command in commands:
            if command.strip():
                cursor.execute(command)

        connection.commit()
        print("Tablas de la base de datos redefinidas para tiempo flexible.")
        
        populate_initial_data(connection) 

    except Error as e:
        print(f"Error al inicializar tablas: {e}")
    finally:
        if cursor: cursor.close()
        if connection: connection.close()


if __name__ == "__main__":
    initialize_db()