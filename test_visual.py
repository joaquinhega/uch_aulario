import customtkinter as ctk
import threading
import requests
import time

# --- CONFIGURACIÓN ---
API_URL = "http://localhost:8000"
TARGET_AULA_ID = 1
# Usamos strings de fecha ISO
FECHA_INICIO = "2023-11-20T18:00:00" 
FECHA_FIN = "2023-11-20T20:00:00"

# Credenciales (Usuario, Contraseña)
USERS = [
    ("adminDerecho", "password123"), 
    ("adminSistemas", "password123"),
]

class ConcurrencyVisualizer(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("ClassFlow - Test Visual de Concurrencia (Fair Race)")
        self.geometry("750x650")
        
        # Grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # --- HEADER ---
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")
        
        ctk.CTkLabel(self.header, text="Prueba de Estrés: Exclusión Mutua con Barrera", font=("Arial", 20, "bold")).pack()
        ctk.CTkLabel(self.header, text="Simulación justa: Todos los hilos atacan al unísono").pack()
        
        # --- CONTROLES ---
        self.controls = ctk.CTkFrame(self)
        self.controls.grid(row=2, column=0, padx=20, pady=20, sticky="ew")
        
        # Input de Hilos
        ctk.CTkLabel(self.controls, text="Cantidad de Hilos (Max 100):").pack(side="left", padx=15)
        
        self.threads_entry = ctk.CTkEntry(self.controls, width=80, placeholder_text="20")
        self.threads_entry.insert(0, "45") # Valor por defecto para ver el efecto
        self.threads_entry.pack(side="left", padx=5)
        
        self.btn_run = ctk.CTkButton(
            self.controls, 
            text="🔥 INICIAR ATAQUE SINCRONIZADO", 
            command=self.start_test, 
            fg_color="#DC3545", 
            hover_color="#B02A37",
            font=("Arial", 12, "bold")
        )
        self.btn_run.pack(side="right", padx=15, pady=15)

        # --- ÁREA VISUAL (GRID DE HILOS) ---
        self.scroll_frame = ctk.CTkScrollableFrame(self, label_text="Estado de los Hilos")
        self.scroll_frame.grid(row=1, column=0, padx=20, sticky="nsew")
        
        self.thread_indicators = [] # Lista para guardar los widgets
        self.race_barrier = None # Variable para la barrera

    def start_test(self):
        # Validar Input
        try:
            num_threads = int(self.threads_entry.get())
            if num_threads < 1: num_threads = 1
            if num_threads > 100: 
                num_threads = 100
                self.threads_entry.delete(0, "end")
                self.threads_entry.insert(0, "100")
        except ValueError:
            num_threads = 20
            self.threads_entry.delete(0, "end")
            self.threads_entry.insert(0, "20")

        # 1. Limpiar prueba anterior
        for widget in self.thread_indicators:
            widget.destroy()
        self.thread_indicators.clear()
        
        self.btn_run.configure(state="disabled", text="Limpiando recurso...")
        
        # 2. Liberar el recurso primero (Limpieza) en hilo aparte
        threading.Thread(target=self._cleanup_and_run, args=(num_threads,), daemon=True).start()

    def _cleanup_and_run(self, num_threads):
        """Hilo de orquestación para no congelar la UI al limpiar."""
        try:
            # Intentamos liberar con el primer usuario admin disponible
            requests.delete(
                f"{API_URL}/aulas/liberar/{TARGET_AULA_ID}", 
                params={'h_start': FECHA_INICIO},
                auth=USERS[0],
                timeout=5
            )
        except:
            pass 

        # Volvemos al hilo principal para crear los widgets
        self.after(0, lambda: self._create_grid_and_launch(num_threads))

    def _create_grid_and_launch(self, num_threads):
        self.btn_run.configure(text="Preparando Hilos...")
        
        # 3. Crear la Barrera
        # La barrera bloqueará a los 'num_threads' hasta que todos lleguen a .wait()
        self.race_barrier = threading.Barrier(num_threads)

        # 4. Crear los indicadores visuales
        cols = 5
        for i in range(num_threads):
            frame = ctk.CTkFrame(self.scroll_frame, width=100, height=60, fg_color="gray")
            frame.grid(row=i//cols, column=i%cols, padx=5, pady=5)
            frame.pack_propagate(False) 
            
            lbl = ctk.CTkLabel(frame, text=f"Hilo {i+1}", text_color="white", font=("Arial", 12, "bold"))
            lbl.place(relx=0.5, rely=0.5, anchor="center")
            
            self.thread_indicators.append(frame)
            
        # 5. Lanzar los hilos de ataque
        threading.Thread(target=self.run_threads, args=(num_threads,), daemon=True).start()

    def run_threads(self, num_threads):
        threads = []
        for i in range(num_threads):
            t = threading.Thread(target=self.worker_task, args=(i,))
            threads.append(t)
            t.start()
            # Pequeño delay solo para ver visualmente como se "encienden" en amarillo
            time.sleep(0.01) 
            
        for t in threads:
            t.join()
            
        self.after(0, lambda: self.btn_run.configure(state="normal", text="🔥 INICIAR ATAQUE SINCRONIZADO"))

    def worker_task(self, index):
        # FASE 1: PREPARACIÓN
        self.update_indicator(index, "#FFC107", "Listo\nEsperando") # Amarillo
        
        user = USERS[index % 2] 
        
        payload = {
            "aula_id": TARGET_AULA_ID,
            "hora_inicio_reserva": FECHA_INICIO,
            "hora_fin_reserva": FECHA_FIN,
            "materia": "Stress Test",
            "docente": "Bot Concurrente"
        }
        
        # FASE 2: BARRERA DE SINCRONIZACIÓN (Aquí ocurre la magia)
        try:
            # El hilo se duerme aquí hasta que el último hilo llegue.
            self.race_barrier.wait()
        except threading.BrokenBarrierError:
            return 

        # FASE 3: ATAQUE SIMULTÁNEO
        try:
            response = requests.post(
                f"{API_URL}/aulas/asignar",
                auth=user, 
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                # ÉXITO: GANÓ EL LOCK
                self.update_indicator(index, "#28A745", "GANADOR\n(200 OK)") 
            elif response.status_code == 409:
                # FALLO: REBOTADO CORRECTAMENTE
                self.update_indicator(index, "#DC3545", "Bloqueado\n(409)")
            elif response.status_code == 401:
                self.update_indicator(index, "purple", "401 Auth")
            else:
                self.update_indicator(index, "gray", f"Error {response.status_code}")
                
        except Exception as e:
            self.update_indicator(index, "black", "Error Red")

    def update_indicator(self, index, color, text):
        def _update():
            try:
                frame = self.thread_indicators[index]
                frame.configure(fg_color=color)
                for child in frame.winfo_children():
                    if isinstance(child, ctk.CTkLabel):
                        child.configure(text=text)
            except IndexError:
                pass 
        self.after(0, _update)

if __name__ == "__main__":
    ctk.set_appearance_mode("Dark")
    app = ConcurrencyVisualizer()
    app.mainloop()