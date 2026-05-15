"""Module principal de l'application Noxia Assistant (IA).

Cette version a été simplifiée pour se concentrer exclusivement sur 
l'interaction avec l'IA de Limova tout en gardant l'ADN visuel de Noxia.
"""

import os
import keyring
import customtkinter as ctk
from PIL import Image
from config.settings import COLORS, FONTS, ASSETS_DIR, LOGO_FILENAME, LOGO_WIDTH
from ui.setup_frame import SetupFrame
from ui.limova.chat_frame import ChatFrame # Notre nouveau composant

class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("NOXIA ASSISTANT")
        self.geometry("1100x700")
        self.configure(fg_color=COLORS["bg"])

        # --- NOUVELLE LOGIQUE DE VÉRIFICATION ---
        # On vérifie si la clé existe déjà dans le casier de test
        existing_key = keyring.get_password("LimovaAPI_Test", "noxia_user")

        if existing_key:
            # Si elle existe, on lance directement l'interface principale
            self._setup_main_ui()
        else:
            # Sinon, on affiche l'écran de configuration
            self.current_frame = SetupFrame(self, on_success=self._show_main_dashboard)
            self.current_frame.pack(fill="both", expand=True)

    def _show_main_dashboard(self, api_key: str) -> None:
        """Bascule de l'écran de setup vers l'Assistant IA."""
        self.current_frame.destroy()
        self._setup_main_ui()

    def _setup_main_ui(self) -> None:
        """Construit l'interface avec l'unique onglet de Chat."""
        # 1. Header avec Logo (On garde l'ADN Noxia)
        self.header = ctk.CTkFrame(self, fg_color=COLORS["card"], height=70, corner_radius=0)
        self.header.pack(fill="x", side="top")
        self._load_logo(self.header)

        # 2. Gestionnaire d'onglets (Même s'il n'y en a qu'un, on garde le style)
        self.tabview = ctk.CTkTabview(
            self,
            fg_color="transparent",
            segmented_button_fg_color=COLORS["card"],
            segmented_button_selected_color=COLORS["primary"],
            segmented_button_selected_hover_color=COLORS["primary_hover"],
            segmented_button_unselected_color=COLORS["card"],
            segmented_button_unselected_hover_color=COLORS["card_alt"],
            text_color=COLORS["text"]
        )
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)
        self.tabview._segmented_button.configure(font=FONTS["subtitle"])
        
        # 3. Ajout de l'onglet unique de Chat
        chat_tab = self.tabview.add("Assistant IA")
        
        # Injection du ChatFrame dans l'onglet
        self.chat_frame = ChatFrame(chat_tab)
        self.chat_frame.pack(fill="both", expand=True)

    def _load_logo(self, parent: ctk.CTkFrame) -> None:
        """Charge et affiche le logo Noxia (Réutilisation de ton code existant)."""
        try:
            path = os.path.join(ASSETS_DIR, LOGO_FILENAME)
            img = Image.open(path)
            logo = ctk.CTkImage(img, size=(LOGO_WIDTH, int(LOGO_WIDTH * (img.height/img.width))))
            ctk.CTkLabel(parent, image=logo, text="").pack(side="left", padx=20)
            
            # Titre à côté du logo
            ctk.CTkLabel(
                parent, 
                text="LIMOVA AI INTERFACE", 
                font=FONTS["title"], 
                text_color=COLORS["text"]
            ).pack(side="left")
        except Exception as e:
            print(f"Erreur chargement logo: {e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()