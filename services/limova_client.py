# limova_client.property

"""Module en charge des communications avec l'API IA de Limova."""

import requests
import keyring
from typing import Dict, Any

class LimovaClient:
    """Client API pour gérer les conversations et les messages avec Limova."""
    
    def __init__(self, use_test_key: bool = True):
        """Initialise le client avec la gestion dynamique des clés API.
        
        Args:
            use_test_key (bool): Si True, utilise la clé de test sans crédits. 
                                 Si False, utilise la clé de production.
        """
        self.base_url = "https://api.new.limova.ai"
        
        # Le super-pouvoir de Keyring : On choisit le bon "casier" selon le mode
        service_name = "LimovaAPI_Test" if use_test_key else "LimovaAPI"
        self.api_key = keyring.get_password(service_name, "noxia_user")
        
        if not self.api_key:
            print(f"⚠️ AVERTISSEMENT : Aucune clé trouvée dans le coffre-fort pour {service_name}")
            
        self.headers = {
            "x-api-key": self.api_key or "",
            "Content-Type": "application/json"
        }

    def get_conversations(self) -> Dict[str, Any]:
        """Récupère l'historique des conversations.
        
        Returns:
            Dict[str, Any]: Les données JSON de l'API, ou un dictionnaire d'erreur standardisé.
        """
        url = f"{self.base_url}/conversation?page=1&limit=20"
        
        try:
            response = requests.get(url, headers=self.headers)
            
            # On intercepte notre fameux code 402 en douceur pour l'UI
            if response.status_code == 402:
                return {
                    "error": True, 
                    "message": "Vos crédits Limova sont épuisés. Veuillez recharger votre compte."
                }
            
            # Pour les autres erreurs (401, 500...), on lève une exception
            response.raise_for_status() 
            
            # Si c'est un 200 OK, on renvoie les vraies données
            return response.json()
            
        except requests.exceptions.RequestException as e:
            # On attrape les crashs réseaux (pas de Wi-Fi, etc.)
            return {"error": True, "message": f"Erreur de connexion : {str(e)}"}