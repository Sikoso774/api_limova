import unittest
import logging
import os
from logging.handlers import RotatingFileHandler
from services.limova_client import LimovaClient
from config.logger import LOG_DIR

# Logger dédié aux tests, écrit dans logs/test_limova_api.log
_test_logger = logging.getLogger("TestLimova")
if not _test_logger.handlers:
    _test_logger.setLevel(logging.DEBUG)
    _formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    _file_handler = RotatingFileHandler(
        os.path.join(LOG_DIR, "test_limova_api.log"),
        maxBytes=2 * 1024 * 1024, backupCount=3, encoding='utf-8'
    )
    _file_handler.setFormatter(_formatter)
    _test_logger.addHandler(_file_handler)
    _test_logger.propagate = False


class TestLimovaClient(unittest.TestCase):
    """Tests d'intégration réels contre l'API Limova."""

    agent_id = None  # Partagé entre les tests via setUpClass

    def setUp(self):
        self.client = LimovaClient(use_test_key=False)
        self.log = _test_logger
        self.log.info(f"--- Début : {self._testMethodName} ---")

    def test_01_api_key_loaded(self):
        """Vérifie que le client a bien chargé la clé API."""
        self.assertIsNotNone(self.client.api_key, "Clé API absente du Keyring.")
        self.assertNotEqual(self.client.api_key, "")
        self.log.info(f"Clé chargée : {self.client.api_key[:8]}...")
        print(f"\n[OK] Clé chargée : {self.client.api_key[:8]}...")

    def test_02_get_agents(self):
        """Récupère les agents disponibles et stocke le premier ID pour les tests suivants."""
        data = self.client.get_agents()
        self.log.info(f"get_agents → {data}")
        print(f"\n[RAW] get_agents → {data}")
        self.assertFalse(data.get("error"), f"Erreur API : {data.get('message')}")

        # Formats courants : liste directe ou {"data": [...]} ou {"agents": [...]}
        agents = data if isinstance(data, list) else data.get("data", data.get("agents", []))
        self.assertTrue(len(agents) > 0, f"Aucun agent trouvé dans : {data}")

        TestLimovaClient.agent_id = agents[0].get("id")
        self.assertIsNotNone(TestLimovaClient.agent_id, f"Clé 'id' absente du premier agent : {agents[0]}")
        self.log.info(f"Agent sélectionné : {TestLimovaClient.agent_id}")
        print(f"[OK] agent_id = {TestLimovaClient.agent_id}")

    def test_03_create_conversation(self):
        """Crée une vraie conversation avec l'agent récupéré."""
        if not self.agent_id:
            self.skipTest("agent_id non disponible (test_02 a échoué).")

        data = self.client.create_conversation(agent_id=self.agent_id)
        self.log.info(f"create_conversation → {data}")
        print(f"\n[RAW] create_conversation → {data}")
        self.assertFalse(data.get("error"), f"Erreur API : {data.get('message')}")
        print(f"[KEYS] {list(data.keys())}")

    def test_04_stream_message(self):
        """Crée une conversation puis envoie un message en streaming réel."""
        if not self.agent_id:
            self.skipTest("agent_id non disponible (test_02 a échoué).")

        conv = self.client.create_conversation(agent_id=self.agent_id)
        self.assertFalse(conv.get("error"), f"Création conversation échouée : {conv}")

        conv_id = conv.get("id") or conv.get("data", {}).get("id")
        self.assertIsNotNone(conv_id, f"ID introuvable dans : {conv}")
        self.log.info(f"Conversation créée : {conv_id}")
        print(f"\n[OK] Conversation créée : {conv_id}")

        chunks = []
        for chunk in self.client.stream_message(conv_id, "Bonjour, réponds en une phrase.", agent_id=self.agent_id):
            chunks.append(chunk)
            print(chunk, end="", flush=True)

        print()
        full_response = "".join(chunks)
        self.log.info(f"Réponse complète ({len(chunks)} chunks) : {full_response}")
        self.assertTrue(len(chunks) > 0, "Aucun chunk reçu du stream.")
        self.assertNotIn("[ERREUR]", full_response, f"Erreur dans le stream : {full_response}")
