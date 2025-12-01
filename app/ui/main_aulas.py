import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from datetime import datetime, time, timedelta
from PIL import Image
import requests
import json
import threading
from typing import Dict, Any, Optional

from app.ui.login import LoginFrame

class UCH_Aulario_Controller: 
    def __init__(self, master):
        self.master = master
        self.user_data = None
        self.auth_token = None
        self.API_URL = "http://localhost:8000"
        
        self.master.title("UCH Aulario - Sistema de Gestión de Aulas")
        self.master.geometry("480x600")
        self.master.grid_rowconfigure(0, weight=1)
        self.master.grid_columnconfigure(0, weight=1)
        
        self._show_login()

    def _show_login(self):
        self.master.update_idletasks()
        w = 480
        h = 600
        ws = self.master.winfo_screenwidth()
        hs = self.master.winfo_screenheight()
        x = (ws/2) - (w/2)
        y = (hs/2) - (h/2)
        self.master.geometry(f'{w}x{h}+{int(x)}+{int(y)}')
        self.master.resizable(False, False)

        self.login_frame = LoginFrame(self.master, self._successful_login_callback)
        self.login_frame.grid(row=0, column=0, sticky="nsew")

    def _successful_login_callback(self, user_data: dict, auth_token: str):
        self.user_data = user_data
        self.auth_token = auth_token
        self.login_frame.grid_forget()
        
        self.master.title(f"UCH Aulario - {user_data['username']} | {user_data['carrera']}")
        self.master.geometry("1200x800")
        
        self.master.update_idletasks()
        w = 1200
        h = 800
        ws = self.master.winfo_screenwidth()
        hs = self.master.winfo_screenheight()
        x = (ws/2) - (w/2)
        y = (hs/2) - (h/2)
        self.master.geometry(f'{w}x{h}+{int(x)}+{int(y)}')
        self.master.resizable(True, True)

        self.aulario_app = MainAularioView(self.master, user_data, auth_token, self._handle_logout)
        self.aulario_app.grid(row=0, column=0, sticky="nsew")
    
    def _handle_logout(self):
        if messagebox.askyesno("Cerrar Sesión", "¿Está seguro que desea cerrar sesión?"):
            self.aulario_app.grid_forget()
            self.user_data = None
            self.auth_token = None
            self._show_login()


class MainAularioView(ctk.CTkFrame): 
    def __init__(self, master, user_data: Dict[str, Any], auth_token: str, logout_callback):
        super().__init__(master, fg_color="#F8F9FA")
        
        self.master = master 
        self.user_data = user_data
        self.auth_token = auth_token
        self.logout_callback = logout_callback
        self.API_URL = "http://localhost:8000"
        
        self.COLOR_LIBRE = "#28A745"
        self.COLOR_OCUPADA = "#DC3545"
        self.COLOR_PRIMARY = "#2B4B8C"
        self.COLOR_SECONDARY = "#6C757D"
        self.COLOR_BACKGROUND = "#F8F9FA"
        self.COLOR_CARD = "#FFFFFF"
        
        self.FONT_TITLE = ctk.CTkFont(size=18, weight="bold")
        self.FONT_SUBTITLE = ctk.CTkFont(size=14, weight="bold")
        self.FONT_DEFAULT = ctk.CTkFont(size=12)
        self.FONT_SMALL = ctk.CTkFont(size=10)

        self.aulas_info = {}
        
        self.dias = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes']
        self.horas_base = [f"{h:02d}:00" for h in range(15, 23)]

        now = datetime.now()
        current_day_str = self.dias[now.weekday()] if now.weekday() < 5 else 'Lunes'
        self.current_dia = ctk.StringVar(value=current_day_str) 
        
        self.current_hora_inicio_str = ctk.StringVar(value="15:00")
        self.current_hora_fin_str = ctk.StringVar(value="16:00")
        
        self.loading_curtain = None
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        self._create_widgets()
        self.after(100, self.update_plano_visual)
        self.update_state_periodically()
        
    def update_plano_visual(self, event=None):
        self._set_loading_filters(True)
        threading.Thread(target=self._fetch_and_update_visual, daemon=True).start()
        
    def _create_widgets(self):
        header_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=self.COLOR_PRIMARY, height=120)
        header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        header_frame.grid_propagate(False)
        header_frame.columnconfigure(0, weight=1)

        top_row = ctk.CTkFrame(header_frame, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        top_row.columnconfigure(1, weight=1)

        logo_title_frame = ctk.CTkFrame(top_row, fg_color="transparent")
        logo_title_frame.grid(row=0, column=0, sticky="w")

        try:
            logo_image = ctk.CTkImage(
                light_image=Image.open("app/assets/logo_uch.png"),
                dark_image=Image.open("app/assets/logo_uch.png"),
                size=(40, 40)
            )
            logo_label = ctk.CTkLabel(logo_title_frame, image=logo_image, text="")
            logo_label.pack(side="left", padx=(0, 10))
        except:
            ctk.CTkLabel(
                logo_title_frame,
                text="🎓 UCH",
                font=ctk.CTkFont(size=24, weight="bold"),
                text_color="white"
            ).pack(side="left", padx=(0, 10))

        title_stack = ctk.CTkFrame(logo_title_frame, fg_color="transparent")
        title_stack.pack(side="left")

        ctk.CTkLabel(
            title_stack,
            text="UCH Aulario",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="white",
            anchor="w"
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_stack,
            text="Gestión de Aulas en Tiempo Real",
            font=ctk.CTkFont(size=10),
            text_color="#B8C5D9",
            anchor="w"
        ).pack(anchor="w")

        user_container = ctk.CTkFrame(top_row, fg_color="transparent")
        user_container.grid(row=0, column=1, sticky="e")
        
        user_badge = ctk.CTkFrame(user_container, fg_color="#1E3A6B", corner_radius=8)
        user_badge.pack(side="left", padx=(0, 10))

        ctk.CTkLabel(
            user_badge,
            text=f"{self.user_data['username']}",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white"
        ).pack(side="left", padx=(12, 5), pady=8)

        ctk.CTkLabel(
            user_badge,
            text=f"| {self.user_data['carrera']}",
            font=ctk.CTkFont(size=10),
            text_color="#B8C5D9"
        ).pack(side="left", padx=(5, 12), pady=8)
        
        ctk.CTkButton(
            user_container,
            text="Salir",
            command=self.logout_callback,
            width=80,
            height=32,
            corner_radius=6,
            fg_color="#DC3545",
            hover_color="#C82333",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(side="left")

        filters_card = ctk.CTkFrame(header_frame, fg_color="#1E3A6B", corner_radius=10)
        filters_card.grid(row=1, column=0, sticky="ew", padx=20, pady=(5, 15))
        
        filters_content = ctk.CTkFrame(filters_card, fg_color="transparent")
        filters_content.pack(fill="x", padx=15, pady=12)
        filters_content.columnconfigure((0, 1, 2, 3, 4), weight=0)
        filters_content.columnconfigure(5, weight=1)

        ctk.CTkLabel(
            filters_content,
            text="Día:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white"
        ).grid(row=0, column=0, padx=(0, 8), sticky="w")

        self.dia_menu = ctk.CTkOptionMenu(
            filters_content,
            variable=self.current_dia,
            values=self.dias,
            command=self.update_plano_visual,
            width=120,
            height=32,
            corner_radius=6,
            fg_color="white",
            button_color=self.COLOR_PRIMARY,
            button_hover_color="#1E3A6B",
            text_color="#1E3A6B",
            font=ctk.CTkFont(size=11, weight="bold")
        )
        self.dia_menu.grid(row=0, column=1, padx=(0, 20), sticky="w")

        ctk.CTkLabel(
            filters_content,
            text="Desde:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white"
        ).grid(row=0, column=2, padx=(0, 8), sticky="w") 

        self.hora_inicio_menu = ctk.CTkOptionMenu(
            filters_content,
            variable=self.current_hora_inicio_str,
            values=self.horas_base,
            command=self._update_end_time,
            width=90,
            height=32,
            corner_radius=6,
            fg_color="white",
            button_color=self.COLOR_PRIMARY,
            button_hover_color="#1E3A6B",
            text_color="#1E3A6B",
            font=ctk.CTkFont(size=11)
        )
        self.hora_inicio_menu.grid(row=0, column=3, padx=(0, 15), sticky="w")

        ctk.CTkLabel(
            filters_content,
            text="Hasta:",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="white"
        ).grid(row=0, column=4, padx=(0, 8), sticky="w")

        self.hora_fin_menu = ctk.CTkOptionMenu(
            filters_content,
            variable=self.current_hora_fin_str,
            values=self.horas_base[2:],
            command=self.update_plano_visual,
            width=90,
            height=32,
            corner_radius=6,
            fg_color="white",
            button_color=self.COLOR_PRIMARY,
            button_hover_color="#1E3A6B",
            text_color="#1E3A6B",
            font=ctk.CTkFont(size=11)
        )
        self.hora_fin_menu.grid(row=0, column=5, padx=(0, 15), sticky="w") 

        self.update_button = ctk.CTkButton(
            filters_content, 
            text="Actualizar", 
            command=self.update_plano_visual, 
            width=110, 
            height=32, 
            corner_radius=6, 
            fg_color="#28A745", 
            hover_color="#218838", 
            font=ctk.CTkFont(size=11, weight="bold")
            ) 
        self.update_button.grid(row=0, column=6, padx=(10, 0), sticky="e")

        self.canvas_container = ctk.CTkFrame(self, corner_radius=12, fg_color=self.COLOR_CARD, border_width=1, border_color="#DEE2E6")
        self.canvas_container.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        self.canvas_container.grid_rowconfigure(1, weight=1)
        self.canvas_container.grid_columnconfigure(0, weight=1)

        canvas_header = ctk.CTkFrame(self.canvas_container, fg_color="transparent", height=50)  
        canvas_header.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 0))
        canvas_header.grid_columnconfigure(0, weight=1)

        legend_frame = ctk.CTkFrame(canvas_header, fg_color="transparent")
        legend_frame.pack(side="right")

        libre_legend = ctk.CTkFrame(legend_frame, fg_color="transparent")
        libre_legend.pack(side="left", padx=10)
        
        ctk.CTkLabel(
            libre_legend,
            text="●",
            font=ctk.CTkFont(size=20),
            text_color=self.COLOR_LIBRE
        ).pack(side="left")
        
        ctk.CTkLabel(
            libre_legend,
            text="Disponible",
            font=self.FONT_SMALL,
            text_color=self.COLOR_SECONDARY
        ).pack(side="left", padx=(3, 0))

        ocupada_legend = ctk.CTkFrame(legend_frame, fg_color="transparent")
        ocupada_legend.pack(side="left", padx=10)
        
        ctk.CTkLabel(
            ocupada_legend,
            text="●",
            font=ctk.CTkFont(size=20),
            text_color=self.COLOR_OCUPADA
        ).pack(side="left")
        
        ctk.CTkLabel(
            ocupada_legend,
            text="Ocupada",
            font=self.FONT_SMALL,
            text_color=self.COLOR_SECONDARY
        ).pack(side="left", padx=(3, 0))

        self.canvas = tk.Canvas(
            self.canvas_container,
            bg='#FAFBFC',
            borderwidth=0,
            relief="flat",
            highlightthickness=0
        )
        
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=20, pady=(10, 20))
        
        self._draw_aulas_layout()

    def _update_end_time(self, selected_time: str):
        try:
            start_index = self.horas_base.index(selected_time)
            end_options = self.horas_base[start_index + 1:] 
            
            if not end_options:
                end_options = [f"{int(selected_time[:2]) + 1}:00"] 

            self.hora_fin_menu.configure(values=end_options)
            
            if self.current_hora_fin_str.get() not in end_options:
                self.current_hora_fin_str.set(end_options[0])

        except ValueError:
            pass 

    def _draw_aulas_layout(self):
        aulas_list = [f"A{i}" for i in range(1, 11)]
        row1 = aulas_list[:5]
        row2 = aulas_list[5:]
        
        w, h = 110, 90
        pad_x, pad_y = 35, 25
        pasillo_width = 180
        start_x, start_y = 60, 80
        
        PASILLO_COLOR = "#E9ECEF"
        PASILLO_BORDER = "#CED4DA"
        
        total_width = 5 * w + 4 * pad_x
        pasillo_y1 = start_y + h + pad_y 
        pasillo_y2 = pasillo_y1 + pasillo_width 
        
        self.canvas.create_rectangle(
            start_x - pad_x/2, pasillo_y1, 
            start_x + total_width + pad_x/2, pasillo_y2, 
            fill=PASILLO_COLOR,
            outline=PASILLO_BORDER,
            width=2
        )
        
        center_y = pasillo_y1 + pasillo_width/2
        for i in range(0, int(total_width), 40):
            self.canvas.create_line(
                start_x + i, center_y,
                start_x + i + 20, center_y,
                fill="#ADB5BD",
                width=2,
                dash=(5, 5)
            )

        self.canvas.create_text(
            start_x + total_width/2, pasillo_y1 + 30,
            text="PASILLO PRINCIPAL",
            font=('Segoe UI', 12, 'bold'),
            fill="#6C757D"
        )

        entrance_x = start_x - pad_x/2 - 50
        entrance_y = pasillo_y1 + pasillo_width/2
        
        self.canvas.create_text(
            entrance_x - 25, entrance_y,
            text="ENTRADA",
            font=('Segoe UI', 9, 'bold'),
            fill="#28A745",
            angle=90
        )

        area_comun_x1 = start_x + total_width + pad_x * 1.5
        area_comun_y1 = start_y - 20
        area_comun_x2 = area_comun_x1 + 80
        area_comun_y2 = pasillo_y2 + 20

        for i, nombre in enumerate(row1):
            x1 = start_x + i * (w + pad_x)
            y1 = start_y
            x2 = x1 + w
            y2 = y1 + h
            self._create_aula_block(nombre, x1, y1, x2, y2, w, h, is_top_row=True)

        start_y_row2 = pasillo_y2 + pad_y
        for i, nombre in enumerate(row2):
            x1 = start_x + i * (w + pad_x)
            y1 = start_y_row2
            x2 = x1 + w
            y2 = y1 + h
            self._create_aula_block(nombre, x1, y1, x2, y2, w, h, is_top_row=False)

    def _create_aula_block(self, nombre, x1, y1, x2, y2, w, h, is_top_row):
        aula_id = int(nombre[1:])
        
        shadow_offset = 3
        self.canvas.create_rectangle(
            x1 + shadow_offset, y1 + shadow_offset,
            x2 + shadow_offset, y2 + shadow_offset,
            fill="#DEE2E6",
            outline="",
            tags=f"{nombre}_shadow"
        )
        
        rect = self.canvas.create_rectangle(
            x1, y1, x2, y2,
            fill=self.COLOR_LIBRE,
            outline=self.COLOR_PRIMARY,
            width=3,
            tags=nombre
        )
        
        self.canvas.create_text(
            x1 + w/2, y1 + h/2 - 5,
            text=nombre,
            font=('Segoe UI', 22, 'bold'),
            fill='white',
            tags=nombre
        )
        
        status_text = self.canvas.create_text(
            x1 + w/2, y1 + h/2 + 20,
            text="DISPONIBLE",
            font=('Segoe UI', 8, 'bold'),
            fill='white',
            tags=f"{nombre}_status"
        )
        
        if is_top_row:
            door_y = y2 - 3
            door_h = 8
        else:
            door_y = y1 - 5
            door_h = 8
            
        self.canvas.create_rectangle(
            x1 + w/2 - 15, door_y,
            x1 + w/2 + 15, door_y + door_h,
            fill="#343A40",
            outline="",
            tags=nombre
        )
        
        self.aulas_info[nombre] = {
            'id': aula_id,
            'rect_id': rect,
            'status_text_id': status_text,
            'estado_db': None
        }
        
        self.canvas.tag_bind(nombre, '<Button-1>', 
                            lambda event, aid=aula_id, anom=nombre: self._show_reservation_modal(event, aid, anom))
        
        self.canvas.tag_bind(nombre, '<Enter>', 
                            lambda event, r=rect: self.canvas.itemconfig(r, width=5))
        self.canvas.tag_bind(nombre, '<Leave>', 
                            lambda event, r=rect: self.canvas.itemconfig(r, width=3))

    def _show_reservation_modal(self, event, aula_id: int, aula_nombre: str):
        estado_actual = next((info['estado_db'] for info in self.aulas_info.values() if info['id'] == aula_id), None)
        
        if not estado_actual:
            messagebox.showwarning("Error", "No se encontró el estado de esta aula. Intente actualizar.")
            return

        modal = ctk.CTkToplevel(self.master)
        modal.title(f"Gestión de Aula {aula_nombre}")
        modal.geometry("500x700")
        modal.configure(fg_color=self.COLOR_BACKGROUND)

        modal.update_idletasks()
        w = 500
        h = 700 if estado_actual['estado'] == 'Libre' else 600
        ws = modal.winfo_screenwidth()
        hs = modal.winfo_screenheight()
        x = (ws/2) - (w/2)
        y = (hs/2) - (h/2)
        modal.geometry(f'{w}x{h}+{int(x)}+{int(y)}')
        
        modal.transient(self.master) 
        modal.grab_set()

        header = ctk.CTkFrame(modal, fg_color=self.COLOR_PRIMARY, corner_radius=0, height=80)
        header.pack(fill="x", padx=0, pady=0)
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text=f"Aula {aula_nombre}",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="white"
        ).pack(pady=(15, 2))

        ctk.CTkLabel(
            header,
            text=f"{self.current_dia.get()}",
            font=ctk.CTkFont(size=11),
            text_color="#B8C5D9"
        ).pack(pady=(0, 15))

        status_card = ctk.CTkFrame(modal, fg_color=self.COLOR_CARD, corner_radius=12)
        status_card.pack(fill="x", padx=20, pady=20)

        estado_texto = estado_actual['estado']
        estado_color = self.COLOR_OCUPADA if estado_texto == 'Ocupada' else self.COLOR_LIBRE
        estado_icon = "✓" if estado_texto == 'Libre' else "✕"

        status_frame = ctk.CTkFrame(status_card, fg_color=estado_color, corner_radius=8)
        status_frame.pack(fill="x", padx=15, pady=15)

        ctk.CTkLabel(
            status_frame,
            text=f"{estado_icon} {estado_texto.upper()}",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="white"
        ).pack(pady=12)

        if estado_actual['estado'] == 'Ocupada':
            info_frame = ctk.CTkFrame(status_card, fg_color="#F8F9FA", corner_radius=8)
            info_frame.pack(fill="x", padx=15, pady=(0, 15))

            reserva_inicio = datetime.fromisoformat(estado_actual['reserva_inicio']).strftime('%H:%M')
            reserva_fin = datetime.fromisoformat(estado_actual['reserva_fin']).strftime('%H:%M')

            info_items = [
                ("Horario:", f"Desde: {reserva_inicio},  Hasta: {reserva_fin}"),
                ("Carrera:", estado_actual['carrera_asignada']),
                ("Materia:", estado_actual['materia_asignada'])
            ]

            for label, value in info_items:
                row = ctk.CTkFrame(info_frame, fg_color="transparent")
                row.pack(fill="x", padx=15, pady=8)

                ctk.CTkLabel(row, text=label, font=ctk.CTkFont(size=11, weight="bold"), text_color=self.COLOR_SECONDARY, anchor="w", width=100).pack(side="left")
                ctk.CTkLabel(row, text=value, font=ctk.CTkFont(size=11), text_color="#212529", anchor="w").pack(side="left", padx=(10, 0))

            dt_start_to_delete = estado_actual['reserva_inicio']
            
            liberar_button = ctk.CTkButton(
                modal,
                text="LIBERAR AULA",
                fg_color=self.COLOR_OCUPADA,
                hover_color="#C82333",
                corner_radius=8,
                height=45,
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda: self._handle_liberation(modal, aula_id, dt_start_to_delete, liberar_button)
            )
            liberar_button.pack(pady=(10, 20), padx=20, fill="x")
            return

        form_card = ctk.CTkFrame(modal, fg_color=self.COLOR_CARD, corner_radius=12)
        form_card.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        ctk.CTkLabel(
            form_card,
            text="Reservar Aula",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.COLOR_PRIMARY
        ).pack(pady=(20, 15), padx=20, anchor="w")

        fields_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        fields_frame.pack(fill="both", expand=True, padx=20)

        time_row = ctk.CTkFrame(fields_frame, fg_color="transparent")
        time_row.pack(fill="x", pady=(0, 15))
        
        self.modal_start_var = ctk.StringVar(value=self.current_hora_inicio_str.get())
        try:
             idx = self.horas_base.index(self.modal_start_var.get())
             default_end = self.horas_base[idx+1] if idx+1 < len(self.horas_base) else self.horas_base[-1]
        except:
             default_end = self.horas_base[-1]
        self.modal_end_var = ctk.StringVar(value=default_end)

        start_frame = ctk.CTkFrame(time_row, fg_color="transparent")
        start_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkLabel(start_frame, text="Desde:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#495057", anchor="w").pack(fill="x", pady=(0, 5))
        
        self.modal_start_menu = ctk.CTkOptionMenu(
            start_frame,
            variable=self.modal_start_var,
            values=self.horas_base[:-1], 
            command=self._update_modal_end_time, 
            fg_color="white",
            button_color=self.COLOR_PRIMARY,
            button_hover_color="#1E3A6B",
            text_color=self.COLOR_PRIMARY,
            font=ctk.CTkFont(size=12)
        )
        self.modal_start_menu.pack(fill="x")

        end_frame = ctk.CTkFrame(time_row, fg_color="transparent")
        end_frame.pack(side="left", fill="x", expand=True, padx=(10, 0))
        
        ctk.CTkLabel(end_frame, text="Hasta:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#495057", anchor="w").pack(fill="x", pady=(0, 5))
        
        self.modal_end_menu = ctk.CTkOptionMenu(
            end_frame,
            variable=self.modal_end_var,
            values=self.horas_base[1:],
            fg_color="white",
            button_color=self.COLOR_PRIMARY,
            button_hover_color="#1E3A6B",
            text_color=self.COLOR_PRIMARY,
            font=ctk.CTkFont(size=12)
        )
        self.modal_end_menu.pack(fill="x")
        
        self._update_modal_end_time(self.modal_start_var.get())

        ctk.CTkLabel(fields_frame, text="Materia", font=ctk.CTkFont(size=12, weight="bold"), text_color="#495057", anchor="w").pack(fill="x", pady=(0, 5))
        materia_entry = ctk.CTkEntry(fields_frame, placeholder_text="Ej: Matemáticas Aplicadas", height=40, corner_radius=8, border_color="#CED4DA", border_width=2, fg_color="white", text_color="#212529")
        materia_entry.pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(fields_frame, text="Profesor", font=ctk.CTkFont(size=12, weight="bold"), text_color="#495057", anchor="w").pack(fill="x", pady=(0, 5))
        docente_entry = ctk.CTkEntry(fields_frame, placeholder_text="Ej: Dr. Juan Pérez", height=40, corner_radius=8, border_color="#CED4DA", border_width=2, fg_color="white", text_color="#212529")
        docente_entry.pack(fill="x", pady=(0, 10))

        reserva_button = ctk.CTkButton(
            form_card,
            text="✓ RESERVAR AULA",
            fg_color=self.COLOR_LIBRE,
            hover_color="#218838",
            corner_radius=8,
            height=45,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._handle_reservation(modal, aula_id, materia_entry.get(), docente_entry.get(), reserva_button)
        )
        reserva_button.pack(pady=(15, 20), padx=20, fill="x")
        
    def _update_modal_end_time(self, selected_start_time: str):
        try:
            start_index = self.horas_base.index(selected_start_time)
            end_options = self.horas_base[start_index + 1:] 
            
            if not end_options:
                h = int(selected_start_time[:2])
                end_options = [f"{h + 1:02d}:00"] 

            self.modal_end_menu.configure(values=end_options)
            
            current_end = self.modal_end_var.get()
            if current_end not in end_options:
                self.modal_end_var.set(end_options[0])

        except ValueError:
            pass

    def _calculate_target_datetime(self, target_time: str) -> datetime:
        target_day_str = self.current_dia.get()
        target_day_index = self.dias.index(target_day_str)
        
        now = datetime.now()
        current_day_index = now.weekday()
        days_ahead = target_day_index - current_day_index
        
        if days_ahead < 0: 
            days_ahead += 7
            
        target_date = now + timedelta(days=days_ahead)
        h, m = map(int, target_time.split(':'))
        
        return target_date.replace(hour=h, minute=m, second=0, microsecond=0)

    def _calculate_current_filter_datetime(self) -> datetime:
        return self._calculate_target_datetime(self.current_hora_inicio_str.get())

    def _handle_liberation(self, modal, aula_id: int, dt_start_to_delete: str, button: ctk.CTkButton):
        dt_start_obj = datetime.fromisoformat(dt_start_to_delete)
        
        if not messagebox.askyesno("Confirmar Liberación", f"¿Seguro que desea liberar Aula {aula_id} desde {dt_start_obj.strftime('%H:%M')} hasta {dt_start_obj.strftime('%H:%M')}?"):
            return
        
        button.configure(state="disabled", text="LIBERANDO...") 
        
        threading.Thread(target=self._execute_liberation, args=(modal, aula_id, dt_start_to_delete, button), daemon=True).start()

    def _execute_liberation(self, modal, aula_id: int, dt_start_to_delete: str, button: ctk.CTkButton):      
        try:
            response = requests.delete(
                f"{self.API_URL}/aulas/liberar/{aula_id}?h_start={dt_start_to_delete}",
                headers={'Authorization': f'Basic {self.auth_token}'}
            )
            
            if response.status_code == 200:
                self.master.after(0, lambda: [
                    messagebox.showinfo("Éxito", response.json().get('message', 'Liberación exitosa.')),
                    modal.destroy(),
                    self.update_plano_visual() 
                ])
            else:
                self.master.after(0, lambda: button.configure(state="normal", text="LIBERAR AULA"))
        except Exception as e:
            self.master.after(0, lambda: button.configure(state="normal", text="LIBERAR AULA"))
        finally:
            pass

    def _handle_reservation(self, modal, aula_id: int, materia: str, docente: str, button: ctk.CTkButton): # ⚠️ Aceptar 'button'
        if not materia:
            messagebox.showwarning("Advertencia", "Debe ingresar el nombre de la materia.")
            return

        button.configure(state="disabled", text="RESERVANDO...") 
        
        threading.Thread(target=self._execute_reservation, args=(modal, aula_id, materia, docente, button), daemon=True).start()

    def _execute_reservation(self, modal, aula_id: int, materia: str, docente: str, button: ctk.CTkButton):
        start_str = self.modal_start_var.get()
        end_str = self.modal_end_var.get()
        
        dt_start = self._calculate_target_datetime(start_str)
        dt_end = self._calculate_target_datetime(end_str)
        
        if dt_end <= dt_start:
             self.master.after(0, lambda: messagebox.showerror("Error", "La hora de fin debe ser posterior a la de inicio."))
             self.master.after(0, lambda: button.configure(state="normal", text="✓ RESERVAR AULA"))
             return

        payload = {
            "aula_id": aula_id,
            "hora_inicio_reserva": dt_start.isoformat(),
            "hora_fin_reserva": dt_end.isoformat(),
            "materia": materia,
            "docente": docente
        }
        
        try:
            response = requests.post(
                f"{self.API_URL}/aulas/asignar",
                headers={'Authorization': f'Basic {self.auth_token}'},
                json=payload
            )
            
            if response.status_code == 200:
                self.master.after(0, lambda: [
                    messagebox.showinfo("Reserva Aula", f"Reserva confirmada de {start_str} a {end_str}."),
                    modal.destroy(),
                    self.update_plano_visual()
                ])
            elif response.status_code == 409:
                self.master.after(0, lambda: [
                    messagebox.showerror("Conflicto", "¡El aula fue reservada por otro administrador en ese horario!"),
                    modal.destroy(),
                    self.update_plano_visual()
                ])
            else:
                error_detail = response.json().get('detail', 'Error desconocido')
                self.master.after(0, lambda: messagebox.showerror("Error", f"Fallo: {error_detail}"))
                self.master.after(0, lambda: button.configure(state="normal", text="✓ RESERVAR AULA"))
        except Exception as e:
            self.master.after(0, lambda: messagebox.showerror("Error de Conexión", f"Error: {e}"))
            self.master.after(0, lambda: button.configure(state="normal", text="✓ RESERVAR AULA"))
        finally:
            pass
        
    def _fetch_and_update_visual(self):
        dia = self.current_dia.get()
        hora_inicio = self.current_hora_inicio_str.get()
        hora_fin = self.current_hora_fin_str.get()
        
        try:
            params = {
                'dia': dia, 
                'h_start': hora_inicio + ":00", 
                'h_end': hora_fin + ":00"
            }
            
            response = requests.get(
                f"{self.API_URL}/aulas/estado",
                headers={'Authorization': f'Basic {self.auth_token}'},
                params=params,
                timeout=5
            )
            
            if response.status_code == 200:
                estado_general = response.json()
                self.master.after(0, lambda: self._apply_visual_update(estado_general))
            else:
                print(f"Error API: {response.status_code}")

        except Exception as e:
            print(f"Error de conexión: {e}")
        
        finally:
            self.master.after(0, lambda: self._set_loading_filters(False))
            
    def _apply_visual_update(self, estado_general):
        for aula_nombre, info in self.aulas_info.items():
            estado_encontrado = next((item for item in estado_general if item['aula_nombre'] == aula_nombre), None)
            
            if estado_encontrado:
                info['estado_db'] = estado_encontrado
                estado_valor = estado_encontrado.get('estado', 'Libre')
                is_ocupada = estado_valor == 'Ocupada'
                
                new_color = self.COLOR_OCUPADA if is_ocupada else self.COLOR_LIBRE
                status_text = "OCUPADA" if is_ocupada else "DISPONIBLE"
                
                self.canvas.itemconfig(info['rect_id'], fill=new_color)
                self.canvas.itemconfig(info['status_text_id'], text=status_text)

    def update_state_periodically(self):
        threading.Thread(target=self._silent_background_sync, daemon=True).start()
        self.master.after(10000, self.update_state_periodically)
    
    def _silent_background_sync(self):
        dia = self.current_dia.get()
        hora_inicio = self.current_hora_inicio_str.get()
        hora_fin = self.current_hora_fin_str.get()
        
        try:
            params = {
                'dia': dia, 
                'h_start': hora_inicio + ":00", 
                'h_end': hora_fin + ":00"
            }
            
            response = requests.get(
                f"{self.API_URL}/aulas/estado",
                headers={'Authorization': f'Basic {self.auth_token}'},
                params=params,
                timeout=3
            )
            
            if response.status_code == 200:
                estado_general = response.json()
                self.master.after(0, lambda: self._apply_visual_update(estado_general))

        except:
            pass
        
    def _set_loading_filters(self, is_loading: bool):
        state = "disabled" if is_loading else "normal"
        color = "#6C757D" if is_loading else "#28A745"
        text = "Cargando..." if is_loading else "Actualizar"
        
        self.dia_menu.configure(state=state)
        self.hora_inicio_menu.configure(state=state)
        self.hora_fin_menu.configure(state=state)
        self.update_button.configure(state=state, text=text, fg_color=color)

        if is_loading:
            if self.loading_curtain is None:
                self.loading_curtain = ctk.CTkToplevel(self)
                self.loading_curtain.overrideredirect(True)
                self.loading_curtain.attributes("-alpha", 0.40) 
                self.loading_curtain.configure(fg_color="black")
                
                x = self.canvas_container.winfo_rootx()
                y = self.canvas_container.winfo_rooty()
                w = self.canvas_container.winfo_width()
                h = self.canvas_container.winfo_height()
                
                self.loading_curtain.geometry(f"{w}x{h}+{x}+{y}")
                self.loading_curtain.lift()
        else:
            if self.loading_curtain:
                self.loading_curtain.destroy()
                self.loading_curtain = None