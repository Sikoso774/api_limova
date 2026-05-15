"""Module en charge des communications avec l'API IA de Limova."""

import requests
import time
import keyring
from typing import Dict, Any
from config.logger import setup_logger

class LimovaClient:
    """Client API pour gérer les conversations et les messages avec Limova."""
    
    def __init__(self, use_test_key: bool = True):
        # On récupère le même logger que l'interface graphique !
        self.logger = setup_logger("LimovaClient")
        
        self.base_url = "https://api.new.limova.ai"
        service_name = "LimovaAPI_Test" if use_test_key else "LimovaAPI"
        
        self.api_key = keyring.get_password(service_name, "noxia_user")
        
        if not self.api_key:
            self.logger.warning(f"Aucune clé trouvée dans le coffre-fort pour {service_name}")
            
        self.headers = {
            "x-api-key": self.api_key or "",
            "Content-Type": "application/json"
        }
        self.logger.info(f"Client initialisé en mode {'TEST' if use_test_key else 'PROD'}")

    def get_conversations(self) -> Dict[str, Any]:
        url = f"{self.base_url}/conversation?page=1&limit=20"
        
        self.logger.info(f"-> GET {url}") # Log de la requête sortante
        
        try:
            response = requests.get(url, headers=self.headers)
            self.logger.info(f"<- Code HTTP {response.status_code}") # Log de la réponse
            
            if response.status_code == 402:
                self.logger.error("Erreur 402 interceptée : Crédits insuffisants.")
                return {
                    "error": True, 
                    "message": "Vos crédits Limova sont épuisés. Veuillez recharger votre compte."
                }
            
            response.raise_for_status() 
            self.logger.info("Succès de la récupération des données.")
            return response.json()
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Crash réseau : {str(e)}")
            return {"error": True, "message": f"Erreur de connexion : {str(e)}"}
    
    def mock_stream_response(self, user_message: str):
        """Simule un flux SSE (Server-Sent Events) de l'IA.
        
        Utilise 'yield' pour générer une réponse mot par mot, 
        comme le ferait l'API Limova avec stream=True.
        """
        self.logger.info("-> POST /message (Simulation Streaming activée)")
        
        # 1. On simule le temps de réflexion du serveur
        time.sleep(0.5) 
        self.logger.info("<- Code HTTP 200 (Début du flux SSE simulé)")
        
        # 2. La fausse réponse de l'IA
        fake_response = f"Bonjour ! J'ai bien reçu votre message : '{user_message}'. Je suis l'IA Noxia, et j'écris actuellement ce texte mot par mot pour impressionner le Directeur Technique. Mission accomplie ?"
        
        # 3. On découpe la phrase en mots et on les envoie un par un
        words = fake_response.split(" ")
        for word in words:
            time.sleep(0.1) # Délai de 100ms entre chaque mot
            yield word + " "