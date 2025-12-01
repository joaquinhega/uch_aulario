import customtkinter as ctk
from tkinter import messagebox
from PIL import Image
import requests
import base64
import threading
import json

class LoginFrame(ctk.CTkFrame):
    def __init__(self, master, login_callback):
        super().__init__(master, corner_radius=0, fg_color="#F8F9FA")
        self.master = master
        self.login_callback = login_callback
        self.API_URL = "http://localhost:8000"

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.loading_spinner = None

        self._create_widgets()

    def _create_widgets(self):
        main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="#F8F9FA")
        main_container.grid(row=0, column=0, sticky="nsew")
        main_container.grid_rowconfigure(0, weight=1)
        main_container.grid_columnconfigure(0, weight=1)

        center_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        center_frame.grid(row=0, column=0)

        header_frame = ctk.CTkFrame(center_frame, corner_radius=12, fg_color="#2B4B8C", width=400, height=140)
        header_frame.pack(pady=(0, 30), padx=40)
        header_frame.pack_propagate(False)

        try:
            logo_image = ctk.CTkImage(
                light_image=Image.open("app/assets/logo_uch.png"),
                dark_image=Image.open("app/assets/logo_uch.png"),
                size=(60, 60)
            )
            logo_label = ctk.CTkLabel(header_frame, image=logo_image, text="")
            logo_label.pack(pady=(15, 5))
        except:
            logo_label = ctk.CTkLabel(
                header_frame, 
                text="🎓",
                font=ctk.CTkFont(size=48, weight="bold"),
                text_color="white"
            )
            logo_label.pack(pady=(20, 5))

        ctk.CTkLabel(
            header_frame,
            text="UNIVERSIDAD CHAMPAGNAT",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        ).pack()

        ctk.CTkLabel(
            header_frame,
            text="AULARIO VIRTUAL",
            font=ctk.CTkFont(size=11),
            text_color="#B8C5D9"
        ).pack(pady=(2, 0))

        login_card = ctk.CTkFrame(center_frame, corner_radius=12, fg_color="white", width=400, height=405)
        login_card.pack(pady=0, padx=40)
        login_card.pack_propagate(False)

        ctk.CTkLabel(
            login_card,
            text="INICIAR SESIÓN",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#2B4B8C"
        ).pack(pady=(30, 5))

        user_label = ctk.CTkLabel(
            login_card,
            text="Usuario",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#495057",
            anchor="w"
        )
        user_label.pack(pady=(0, 5), padx=40, fill="x")

        self.username_entry = ctk.CTkEntry(
            login_card,
            placeholder_text_color="#495057",
            width=320,
            height=40,
            corner_radius=8,
            border_color="#CED4DA",
            fg_color="white",
            text_color="#212529",
            border_width=2,
            font=ctk.CTkFont(size=13, weight="normal")
        )
        self.username_entry.pack(pady=(0, 20), padx=40)

        pass_label = ctk.CTkLabel(
            login_card,
            text="Contraseña",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#495057",
            anchor="w"
        )
        pass_label.pack(pady=(0, 5), padx=40, fill="x")

        self.password_entry = ctk.CTkEntry(
            login_card,
            placeholder_text_color="#495057",
            show="●",
            width=320,
            height=40,
            corner_radius=8,
            border_color="#CED4DA",
            fg_color="white",
            text_color="#212529",
            border_width=2,
            font=ctk.CTkFont(size=13, weight="normal")
        )
        self.password_entry.pack(pady=(0, 25), padx=40)

        self.login_button = ctk.CTkButton(
            login_card,
            text="INGRESAR",
            command=self._handle_login,
            corner_radius=8,
            fg_color="#2B4B8C",
            hover_color="#1E3A6B",
            width=320,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold")
        )
        self.login_button.pack(pady=(0, 15), padx=40)

    def _handle_login(self):
        self.login_button.configure(state="disabled", text="INICIANDO SESIÓN...")
        threading.Thread(target=self._execute_login_request, daemon=True).start()

    def _execute_login_request(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        auth_str = base64.b64encode(f"{username}:{password}".encode()).decode()
        
        try:
            response = requests.post(
                f"{self.API_URL}/login", 
                headers={'Authorization': f'Basic {auth_str}'}
            )
            
            if response.status_code == 200:
                user_data = response.json()
                self.master.after(0, lambda: self.login_callback(user_data, auth_str))
            else:
                error_detail = response.json().get('detail', 'Credenciales incorrectas')
                self.master.after(0, lambda: self._stop_loading())
                self.master.after(0, lambda: messagebox.showerror("Error de Login", f"Fallo de autenticación: {error_detail}"))

        except requests.exceptions.ConnectionError:
            self.master.after(0, lambda: self._stop_loading())
            self.master.after(0, lambda: messagebox.showerror("Error de Conexión", "No se pudo conectar al servidor FastAPI."))
        except Exception as e:
            self.master.after(0, lambda: self._stop_loading())
            self.master.after(0, lambda: messagebox.showerror("Error", f"Ocurrió un error inesperado: {e}"))
    
    def _stop_loading(self):
        self.login_button.configure(state="normal", text="INGRESAR")