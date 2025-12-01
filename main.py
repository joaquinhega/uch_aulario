import customtkinter as ctk
from app.ui.main_aulas import UCH_Aulario_Controller

if __name__ == "__main__":
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    
    root = ctk.CTk()
    root.title("UCH Aulario")
    
    UCH_Aulario_Controller(root)
    
    root.mainloop()
