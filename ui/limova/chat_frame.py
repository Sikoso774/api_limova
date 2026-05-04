import customtkinter as ctk
from config.settings import COLORS, FONTS
from services.limova_client import LimovaClient

class ChatFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.client = LimovaClient(use_test_key=True)
        
        # 1. Zone d'affichage des messages (Scrollable)
        self.chat_display = ctk.CTkTextbox(
            self, 
            font=FONTS["body"], 
            fg_color=COLORS["card"],
            text_color=COLORS["text"],
            state="disabled", # On empêche l'édition directe
            border_color=COLORS["border"],
            border_width=1
        )
        self.chat_display.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        # 2. Barre de saisie (Conteneur bas)
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.pack(fill="x", padx=20, pady=(0, 20))

        self.message_entry = ctk.CTkEntry(
            self.input_frame,
            placeholder_text="Posez une question à l'IA Noxia...",
            font=FONTS["body"],
            fg_color=COLORS["card_alt"],
            border_color=COLORS["border"],
            height=40
        )
        self.message_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        # Envoyer avec la touche Entrée
        self.message_entry.bind("<Return>", lambda e: self.send_message())

        self.send_button = ctk.CTkButton(
            self.input_frame,
            text="Envoyer",
            font=FONTS["subtitle"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.send_message,
            width=100,
            height=40
        )
        self.send_button.pack(side="right")

    def append_message(self, sender: str, message: str):
        """Ajoute un message dans la zone de chat."""
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"\n{sender}: ", "bold")
        self.chat_display.insert("end", f"{message}\n")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end") # Scroll automatique vers le bas

    def send_message(self):
        user_text = self.message_entry.get()
        if not user_text:
            return
            
        # Afficher le message de l'utilisateur
        self.append_message("Vous", user_text)
        self.message_entry.delete(0, "end")
        
        # Simuler ou appeler l'IA (en gérant l'erreur 402)
        # Pour l'instant, on teste la récupération des conversations
        data = self.client.get_conversations()
        
        if data.get("error"):
            self.append_message("SYSTÈME", f"⚠️ {data['message']}")
        else:
            self.append_message("LIMOVA", "Connexion réussie ! (En attente de crédits pour discuter)")