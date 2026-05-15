import logging
import threading
import customtkinter as ctk
from config.settings import COLORS, FONTS
from config.logger import setup_logger
from services.limova_client import LimovaClient

class TerminalHandler(logging.Handler):
    """Redirige les flux de logs Python vers un widget CTkTextbox."""
    def __init__(self, textbox: ctk.CTkTextbox):
        super().__init__()
        self.textbox = textbox

    def emit(self, record: logging.LogRecord):
        # On formate le message avec l'heure et le niveau (INFO, ERROR...)
        msg = self.format(record)
        
        # .after(0, ...) permet de s'assurer que l'interface graphique
        # se met à jour en toute sécurité, même si le log vient d'un autre thread.
        def append():
            self.textbox.configure(state="normal")
            self.textbox.insert("end", msg + "\n")
            self.textbox.configure(state="disabled")
            self.textbox.see("end") # Force le défilement vers le bas
            
        self.textbox.after(0, append)


class ChatFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        
        # Initialisation du client Limova
        self.client = LimovaClient(use_test_key=False)
        self.conversation_id = None
        self.agent_id = None
        
        # 1. Zone d'affichage des messages
        self.chat_display = ctk.CTkTextbox(
            self, 
            font=FONTS["body"], 
            fg_color=COLORS["card"],
            text_color=COLORS["text"],
            state="disabled",
            border_color=COLORS["border"],
            border_width=1
        )
        self.chat_display.pack(fill="both", expand=True, padx=20, pady=(20, 10))

        # 2. Barre de saisie
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.pack(fill="x", padx=20, pady=(0, 10))

        self.message_entry = ctk.CTkEntry(
            self.input_frame,
            placeholder_text="Posez une question à l'IA Noxia...",
            font=FONTS["body"],
            fg_color=COLORS["card_alt"],
            border_color=COLORS["border"],
            height=40
        )
        self.message_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.message_entry.bind("<Return>", lambda e: self.send_message())

        self.send_button = ctk.CTkButton(
            self.input_frame,
            text="Envoyer",
            font=FONTS["subtitle"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            command=self.send_message,
            width=100,
            height=40,
            state="normal"
        )
        self.send_button.pack(side="right")

        # ==========================================
        # 3. NOUVEAU : LE MINI-TERMINAL DE REQUÊTES
        # ==========================================
        self.terminal_display = ctk.CTkTextbox(
            self,
            height=120,
            font=ctk.CTkFont(family="Consolas", size=12), # Police type machine
            fg_color="#000000", # Fond noir
            text_color="#00ff00", # Texte vert "Hacker"
            state="disabled",
            border_color="#333333",
            border_width=2
        )
        self.terminal_display.pack(fill="x", padx=20, pady=(0, 20))

        # Connexion au logger de l'application
        self.logger = setup_logger("LimovaClient")
        
        # On attache notre zone de texte au système de logs
        self.terminal_handler = TerminalHandler(self.terminal_display)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')
        self.terminal_handler.setFormatter(formatter)
        self.logger.addHandler(self.terminal_handler)

        self.logger.info("Terminal Noxia initialisé. En attente de requêtes...")

    def append_message(self, sender: str, message: str):
        """Ajoute un message dans la zone de chat."""
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"\n{sender}: ", "bold")
        self.chat_display.insert("end", f"{message}\n")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    # def send_message(self):
    #     user_text = self.message_entry.get()
    #     if not user_text:
    #         return
            
    #     self.append_message("Vous", user_text)
    #     self.message_entry.delete(0, "end")
        
    #     # Appel à l'API via notre client
    #     data = self.client.get_conversations()
        
    #     if data.get("error"):
    #         self.append_message("SYSTÈME", f"⚠️ {data['message']}")
    #     else:
    #         self.append_message("LIMOVA", "Connexion réussie !")
    
    def send_message(self):
        user_text = self.message_entry.get()
        if not user_text:
            return
            
        # 1. Afficher la question de l'utilisateur
        self.append_message("Vous", user_text)
        self.message_entry.delete(0, "end")
        
        # 2. Préparer l'affichage pour l'IA
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", "\nLIMOVA: ", "bold")
        self.chat_display.configure(state="disabled")
        
        # 3. Bloquer le bouton pendant la réponse
        self.send_button.configure(state="disabled")

        # 4. Lancer la récupération des mots dans un Thread séparé !
        threading.Thread(target=self._handle_stream, args=(user_text,), daemon=True).start()

    def _handle_stream(self, text: str):
        """Cette fonction tourne en arrière-plan sans bloquer l'UI."""
        try:
            # Récupérer l'agent si pas encore fait
            if not self.agent_id:
                agents_data = self.client.get_agents()
                if agents_data.get("error"):
                    self.after(0, self.append_message, "SYSTÈME", f"⚠️ {agents_data['message']}")
                    self.after(0, self._finish_stream)
                    return
                agents = agents_data if isinstance(agents_data, list) else agents_data.get("data", [])
                if agents:
                    self.agent_id = agents[0].get("id")

            # Créer la conversation si c'est la première fois
            if not self.conversation_id:
                data = self.client.create_conversation()
                if data.get("error"):
                    self.after(0, self.append_message, "SYSTÈME", f"⚠️ {data['message']}")
                    self.after(0, self._finish_stream)
                    return
                self.conversation_id = data.get("id") or data.get("data", {}).get("id")

            for chunk in self.client.stream_message(self.conversation_id, text, agent_id=self.agent_id):
                self.after(0, self._insert_word, chunk)

            self.after(0, self._finish_stream)

        except Exception as e:
            self.logger.error(f"Erreur de flux : {e}")

    def _insert_word(self, word: str):
        """Insère un seul mot dans la zone de texte (Exécuté par l'UI)."""
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", word)
        self.chat_display.see("end") # Scroll automatique fluide !
        self.chat_display.configure(state="disabled")
        
    def _finish_stream(self):
        """Clôture la ligne une fois que l'IA a fini de parler."""
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", "\n")
        self.chat_display.configure(state="disabled")
        self.send_button.configure(state="normal")
        self.logger.info("[Flux SSE terminé avec succès]")