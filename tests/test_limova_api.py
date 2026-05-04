import unittest
import requests
import keyring
from unittest.mock import patch, Mock

class TestLimovaAPI(unittest.TestCase):
    
    def setUp(self):
        """Cette fonction s'exécute avant chaque test pour préparer le terrain."""
        self.base_url = "https://api.new.limova.ai"
        
        # On va chercher la clé API dans le coffre-fort Windows
        self.api_key = keyring.get_password("LimovaAPI", "noxia_user")
        
        self.headers = {
            "x-api-key": self.api_key
        }

    def test_01_api_key_is_secured(self):
        """Test n°1 : Vérifier que l'application arrive bien à lire le Keyring."""
        self.assertIsNotNone(self.api_key, "ERREUR : La clé API n'a pas été trouvée dans le Keyring Windows.")
        self.assertNotEqual(self.api_key, "", "ERREUR : La clé API trouvée est vide.")
        print("\n[OK] Clé API récupérée avec succès depuis le coffre-fort.")

    def test_02_get_conversations_expected_402(self):
        """Test n°2 : Vérifier que le serveur rejette bien l'accès par manque de crédits (Code 402)."""
        # On évite de faire la requête si on n'a pas de clé
        if not self.api_key:
            self.skipTest("Test ignoré car la clé API est absente.")

        url = f"{self.base_url}/conversation?page=1&limit=20"
        
        # On effectue la requête GET
        response = requests.get(url, headers=self.headers)
        data = response.json()
        
        # --- LES ASSERTIONS (LES VÉRIFICATIONS) ---
        
        # 1. On vérifie que le code HTTP est exactement 402
        self.assertEqual(response.status_code, 402, f"Le serveur a répondu avec le code {response.status_code} au lieu de 402.")
        
        # 2. On vérifie que le serveur a bien formaté sa réponse JSON d'erreur
        self.assertIn("error", data, "La clé 'error' est absente du JSON.")
        self.assertEqual(data["error"], "Payment Required", "Le message d'erreur n'est pas celui attendu.")
        
        print("\n[OK] Le serveur a correctement rejeté la requête pour solde insuffisant (Code 402).")
    
    # Le décorateur @patch dit à Python : "Détourne la fonction requests.get et remplace-la par mock_get"
    @patch('requests.get')
    def test_03_mock_conversation_200_ok(self, mock_get):
        """Test n°3 : Simuler une réponse 200 OK du serveur Limova (Mock)."""
        
        # --- 1. CONFIGURATION DU CASCADEUR ---
        # On crée une fausse réponse HTTP
        false_response = Mock()
        false_response.status_code = 200
        # On invente le JSON que Limova est censé nous renvoyer
        false_response.json.return_value = {
            "conversations": [
                {"id": "conv_999", "title": "Discussion Secrète Noxia", "status": "active"}
            ]
        }
        # On dit au cascadeur de donner cette fausse réponse quand on l'appelle
        mock_get.return_value = false_response

        # --- 2. EXÉCUTION DU CODE ---
        # On fait notre appel normal. Sans le savoir, Python parle à notre cascadeur !
        url = f"{self.base_url}/conversation?page=1&limit=20"
        response = requests.get(url, headers=self.headers)
        data = response.json()
        
        # --- 3. LES VÉRIFICATIONS (ASSERTIONS) ---
        self.assertEqual(response.status_code, 200, "Le cascadeur n'a pas renvoyé 200.")
        self.assertEqual(len(data["conversations"]), 1)
        self.assertEqual(data["conversations"][0]["title"], "Discussion Secrète Noxia")
        
        print("\n[OK] Le serveur simulé a répondu 200 OK avec nos fausses données !")

if __name__ == '__main__':
    # Le paramètre verbosity=2 permet d'avoir un log détaillé dans le terminal
    unittest.main(verbosity=2)