# 🎓 UCh Aulario — Sistema de Gestión de Aulas en Tiempo Real

**Gestión inteligente de espacios físicos, control de concurrencia y visualización en tiempo real.**

**UCh Aulario** (anteriormente conocido como *ClassFlow* durante el desarrollo) es una solución tecnológica diseñada para modernizar y optimizar la administración de aulas en instituciones educativas. Permite a múltiples administradores (bedeles y personal de sistemas) visualizar la disponibilidad, realizar reservas y liberar espacios de manera simultánea, garantizando la integridad de los datos mediante técnicas avanzadas de concurrencia.

**Objetivos del Proyecto:**
- 🖥️ **Centralizar** la gestión de recursos físicos en una sola plataforma.
- 🔄 **Sincronizar** el estado del aulario en tiempo real para todos los usuarios.
- 🛡️ **Evitar conflictos** de horarios (dobles reservas) mediante exclusión mutua.
- 📊 **Simplificar** la tarea administrativa con una interfaz visual intuitiva.

---

## 🛑 El Problema a Resolver

La gestión tradicional de aulas mediante planillas de cálculo o sistemas no concurrentes presenta desafíos críticos:

- **Conflictos de Horarios:** Dos administradores pueden asignar la misma aula al mismo tiempo sin saberlo.
- **Información Desactualizada:** La visualización del estado de las aulas no refleja los cambios al instante.
- **Falta de Control:** Dificultad para auditar quién reservó qué y cuándo.
- **Procesos Lentos:** Verificar disponibilidad requiere cruzar múltiples fuentes de información manualmente.

---

## 💡 Solución: Arquitectura Robusta y Concurrente

**UCh Aulario** resuelve estos problemas mediante una arquitectura Cliente-Servidor desacoplada que prioriza la consistencia de datos.

**Funcionalidades Clave:**
- **Mapa Interactivo:** Visualización gráfica del plano de la universidad con indicadores de estado (Libre/Ocupada) en tiempo real.
- **Gestión Concurrente:** Uso de **Locks (Semáforos)** en el backend para proteger la sección crítica de asignación y evitar condiciones de carrera.
- **Feedback Inmediato:** Sistema de notificaciones y "cortina de carga" para informar al usuario sobre el estado de sus peticiones.
- **Persistencia Segura:** Base de datos relacional que mantiene el historial de reservas incluso ante reinicios del sistema.

---

## ✨ Características Principales

### 🔹 Gestión de Aulas y Reservas
- Visualización de grilla de aulas (A1 - A10).
- Reserva flexible por rangos horarios (ej: 15:00 a 17:00).
- Liberación rápida de recursos.

### 🔹 Control de Concurrencia (Core)
- Implementación de `LockManager` para exclusión mutua por recurso.
- Manejo de colas de peticiones HTTP mediante servidor asíncrono.
- **Prueba de Estrés Visual:** Herramienta incluida para simular ataques de concurrencia y validar la robustez del sistema.

### 🔹 Interfaz de Usuario (UI) Moderna
- Desarrollada con `CustomTkinter` para una experiencia de escritorio nativa y elegante.
- Diseño responsivo y adaptado a modo oscuro/claro.
- Actualización automática (Polling) sin bloquear la interfaz principal (Multithreading).

### 🔹 Seguridad y Acceso
- Autenticación básica de usuarios (Admin/Bedel).
- Validación de credenciales contra base de datos cifrada (simulación).

---

## 🛠️ Stack Tecnológico

| Capa               | Tecnología                          | Uso Principal                                      |
|--------------------|-------------------------------------|---------------------------------------------------|
| **Frontend** | Python + CustomTkinter              | Interfaz gráfica de usuario (GUI) y lógica cliente. |
| **Backend** | Python + FastAPI                    | API REST, lógica de negocio y control de locks.    |
| **Base de Datos** | MySQL                               | Persistencia de usuarios, aulas y asignaciones.    |
| **Contenedor** | Docker                              | Orquestación del servicio de base de datos.        |
| **Concurrencia** | `threading`, `requests`             | Manejo de hilos en cliente y pruebas de estrés.    |

---

## 🧩 Diagrama de Arquitectura

El sistema sigue un modelo de tres capas estricto para garantizar la escalabilidad y el mantenimiento.

```mermaid
graph LR
    A[Cliente Desktop] -- API REST (HTTP) --> B[Servidor FastAPI]
    B -- TCP/IP --> C[(Base de Datos MySQL)]
    
    subgraph "Docker Container"
    C
    end
    
    style C fill:#f9f,stroke:#333,stroke-width:2px,stroke-dasharray: 5 5
