"""Niveau Interface — Déconnexion via la modale de confirmation (système, sécurité)."""
import pytest

from pages.DashboardPage import DashboardPage
from pages.LoginPage import LoginPage
from utilities.newCustomLogger import LogGen
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_003_Logout:

    def test_deconnexion_efface_la_session(self, setup, base_url, connexion):
        """TC-UI-03 : menu utilisateur -> modale -> « Déconnexion » -> accueil, session effacée."""
        scenario = Scenario(logger, "TC-UI-03 - déconnexion via la modale de confirmation")
        with scenario.etape("Se connecter avec le compte administrateur"):
            dash = connexion()
            assert dash.badge_espace() == "Espace administration"
        with scenario.etape("Ouvrir le menu utilisateur puis la modale de déconnexion"):
            menu = dash.ouvrir_menu_utilisateur()
            assert menu.text.strip() == "Déconnexion"
            menu.click()
            modale = dash.attendre_visible("#logoutModal")
            assert modale.is_displayed()
            assert "Prêt à partir ?" in modale.text
        with scenario.etape("Confirmer la déconnexion et attendre le retour sur l'accueil"):
            dash.confirmer_deconnexion()
            assert setup.current_url.rstrip("/") == base_url
            assert "Accueil" in setup.title
        with scenario.etape("Vérifier que la session est bien effacée (accès protégé renvoyé vers /login)"):
            setup.get(base_url + "/dashboard")
            assert setup.current_url.endswith("/login")
            LoginPage(setup, base_url).attendre_visible("input[name='email']")
        scenario.terminer("****** TEST PASSED : déconnexion et session effacée ******")
