import logging
import re
import threading
import customtkinter as ctk
from config.settings import COLORS, FONTS
from config.logger import setup_logger
from services.limova_client import LimovaClient

_INLINE_RE = re.compile(r'\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`', re.DOTALL)


class TerminalHandler(logging.Handler):
    """Redirige les flux de logs Python vers un widget CTkTextbox."""
    def __init__(self, textbox: ctk.CTkTextbox):
        super().__init__()
        self.textbox = textbox

    def emit(self, record: logging.LogRecord):
        msg = self.format(record)
        def append():
            self.textbox.configure(state="normal")
            self.textbox.insert("end", msg + "\n")
            self.textbox.configure(state="disabled")
            self.textbox.see("end")
        self.textbox.after(0, append)


class ChatFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])

        self.client = LimovaClient(use_test_key=False)
        self.conversation_id = None
        self.agent_id = None

        # 0. Barre de titre + actions
        self.title_bar = ctk.CTkFrame(self, fg_color=COLORS["card"], corner_radius=8)
        self.title_bar.pack(fill="x", padx=20, pady=(20, 0))

        self.title_label = ctk.CTkLabel(
            self.title_bar,
            text="Nouvelle conversation",
            font=FONTS["subtitle"],
            text_color=COLORS["text_sub"],
            anchor="w"
        )
        self.title_label.pack(side="left", padx=14, pady=8, fill="x", expand=True)

        self.delete_button = ctk.CTkButton(
            self.title_bar,
            text="Supprimer",
            font=FONTS["small"],
            fg_color=COLORS["error"],
            hover_color="#b71c1c",
            width=90,
            height=30,
            state="disabled",
            command=self._delete_conversation
        )
        self.delete_button.pack(side="right", padx=(4, 14), pady=8)

        self.new_conv_button = ctk.CTkButton(
            self.title_bar,
            text="+ Nouvelle",
            font=FONTS["small"],
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            width=90,
            height=30,
            command=self._new_conversation
        )
        self.new_conv_button.pack(side="right", padx=4, pady=8)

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
        )
        self.send_button.pack(side="right")

        # 3. Mini-terminal de logs
        self.terminal_display = ctk.CTkTextbox(
            self,
            height=120,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color="#000000",
            text_color="#00ff00",
            state="disabled",
            border_color="#333333",
            border_width=2
        )
        self.terminal_display.pack(fill="x", padx=20, pady=(0, 20))

        self.logger = setup_logger("LimovaClient")
        self.terminal_handler = TerminalHandler(self.terminal_display)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')
        self.terminal_handler.setFormatter(formatter)
        self.logger.addHandler(self.terminal_handler)

        self._configure_md_tags()
        self.logger.info("Terminal Noxia initialisé. En attente de requêtes...")

    def _configure_md_tags(self):
        t = self.chat_display._textbox
        family = "Montserrat"
        sz = 12
        t.tag_configure("bold",        font=(family, sz, "bold"))
        t.tag_configure("italic",      font=(family, sz, "italic"))
        t.tag_configure("bold_italic", font=(family, sz, "bold italic"))
        t.tag_configure("h1",          font=(family, sz + 8, "bold"), spacing1=10, spacing3=5)
        t.tag_configure("h2",          font=(family, sz + 5, "bold"), spacing1=8,  spacing3=4)
        t.tag_configure("h3",          font=(family, sz + 2, "bold"), spacing1=6,  spacing3=3)
        t.tag_configure("bullet",      lmargin1=20, lmargin2=30)
        t.tag_configure("code_inline", font=("Consolas", sz - 1), background="#0a1628", foreground="#a8d8ea")
        t.tag_configure("hr",          foreground=COLORS["border"])
        t.tag_configure("typing",      foreground=COLORS["text_sub"])

    # ------------------------------------------------------------------
    # Affichage
    # ------------------------------------------------------------------

    def append_message(self, sender: str, message: str):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", f"\n{sender}: ", "bold")
        self.chat_display.insert("end", f"{message}\n")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def _render_ai_response(self, text: str):
        t = self.chat_display._textbox
        t.configure(state="normal")
        # Supprime le placeholder "···"
        ranges = t.tag_ranges("typing")
        if ranges:
            t.delete(ranges[0], ranges[1])
        # Rendu Markdown ligne par ligne
        lines = text.split('\n')
        for i, line in enumerate(lines):
            self._insert_md_line(line)
            if i < len(lines) - 1:
                t.insert("end", "\n")
        t.configure(state="disabled")
        t.see("end")

    def _insert_md_line(self, line: str):
        t = self.chat_display._textbox
        stripped = line.strip()

        if re.match(r'^-{3,}$', stripped):
            t.insert("end", "─" * 55, ("hr",))
            return

        if line.startswith('### '):
            self._insert_inline(line[4:], "h3")
        elif line.startswith('## '):
            self._insert_inline(line[3:], "h2")
        elif line.startswith('# '):
            self._insert_inline(line[2:], "h1")
        elif re.match(r'^[-*]\s', line):
            self._insert_inline("• " + line[2:], "bullet")
        else:
            self._insert_inline(line, None)

    def _insert_inline(self, text: str, base_tag):
        t = self.chat_display._textbox
        pos = 0
        base = (base_tag,) if base_tag else ()
        for m in _INLINE_RE.finditer(text):
            if m.start() > pos:
                t.insert("end", text[pos:m.start()], base)
            g1, g2, g3, g4 = m.group(1), m.group(2), m.group(3), m.group(4)
            if g1:
                t.insert("end", g1, ("bold_italic",) + base)
            elif g2:
                t.insert("end", g2, ("bold",) + base)
            elif g3:
                t.insert("end", g3, ("italic",) + base)
            elif g4:
                t.insert("end", g4, ("code_inline",))
            pos = m.end()
        if pos < len(text):
            t.insert("end", text[pos:], base)

    # ------------------------------------------------------------------
    # Gestion des conversations
    # ------------------------------------------------------------------

    def _update_title_label(self, title: str):
        self.title_label.configure(text=title, text_color=COLORS["text"])

    def _new_conversation(self):
        """Réinitialise l'interface pour une nouvelle conversation."""
        self.conversation_id = None
        self.title_label.configure(text="Nouvelle conversation", text_color=COLORS["text_sub"])
        self.delete_button.configure(state="disabled")
        self.chat_display.configure(state="normal")
        self.chat_display.delete("1.0", "end")
        self.chat_display.configure(state="disabled")
        self.logger.info("Nouvelle conversation initialisée.")

    def _delete_conversation(self):
        """Supprime la conversation courante sur Limova puis réinitialise l'UI."""
        if not self.conversation_id:
            return
        conv_id = self.conversation_id
        self.delete_button.configure(state="disabled")
        self.new_conv_button.configure(state="disabled")

        def _do_delete():
            result = self.client.delete_conversation(conv_id)
            if result.get("error"):
                self.after(0, self.append_message, "SYSTÈME", f"⚠️ Suppression échouée : {result['message']}")
                self.after(0, self.delete_button.configure, {"state": "normal"})
            else:
                self.after(0, self._new_conversation)
            self.after(0, self.new_conv_button.configure, {"state": "normal"})

        threading.Thread(target=_do_delete, daemon=True).start()

    # ------------------------------------------------------------------
    # Envoi & streaming
    # ------------------------------------------------------------------

    def send_message(self):
        user_text = self.message_entry.get().strip()
        if not user_text:
            return

        self.append_message("Vous", user_text)
        self.message_entry.delete(0, "end")

        # Label "LIMOVA: " + placeholder de frappe
        t = self.chat_display._textbox
        self.chat_display.configure(state="normal")
        t.insert("end", "\nLIMOVA: ", ("bold",))
        t.insert("end", "···", ("typing",))
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

        self.send_button.configure(state="disabled")
        threading.Thread(target=self._handle_stream, args=(user_text,), daemon=True).start()

    def _handle_stream(self, text: str):
        try:
            if not self.agent_id:
                agents_data = self.client.get_agents()
                if agents_data.get("error"):
                    self.after(0, self._render_ai_response, f"⚠️ {agents_data['message']}")
                    self.after(0, self._finish_stream)
                    return
                agents = agents_data if isinstance(agents_data, list) else agents_data.get("data", [])
                if agents:
                    self.agent_id = agents[0].get("id")

            if not self.conversation_id:
                data = self.client.create_conversation()
                if data.get("error"):
                    self.after(0, self._render_ai_response, f"⚠️ {data['message']}")
                    self.after(0, self._finish_stream)
                    return
                self.conversation_id = data.get("id") or data.get("data", {}).get("id")

            # Active "Supprimer" dès que la conversation existe
            self.after(0, self.delete_button.configure, {"state": "normal"})

            response_parts = []
            for chunk in self.client.stream_message(
                self.conversation_id, text,
                agent_id=self.agent_id,
                on_title=lambda t: self.after(0, self._update_title_label, t)
            ):
                response_parts.append(chunk)

            self.after(0, self._render_ai_response, "".join(response_parts))
            self.after(0, self._finish_stream)

        except Exception as e:
            self.logger.error(f"Erreur de flux : {e}")
            self.after(0, self._render_ai_response, f"⚠️ Erreur de connexion : {e}")
            self.after(0, self._finish_stream)

    def _finish_stream(self):
        self.chat_display.configure(state="normal")
        self.chat_display.insert("end", "\n")
        self.chat_display.configure(state="disabled")
        self.send_button.configure(state="normal")
        self.logger.info("[Flux SSE terminé avec succès]")
