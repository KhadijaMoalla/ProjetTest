"""Niveau Interface — Contrôle d'accès : route protégée, redirection vers /login, retour après connexion."""
import pytest

from pages.LoginPage import LoginPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_007_Redirection:

    @pytest.mark.securite
    def test_redirection_vers_login_puis_retour_sur_la_route_demandee(self, setup, base_url):
        """TC-UI-07 : /admin/specialties sans session -> /login, puis retour après connexion admin."""
        scenario = Scenario(logger, "TC-UI-07 - route protégée, connexion, retour sur la page demandée")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Ouvrir /admin/specialties sans être connecté"):
            setup.get(base_url + "/admin/specialties")
        with scenario.etape("Attendre la redirection vers /login et le formulaire de connexion"):
            lp.attendre_url("/login")
            lp.attendre_visible("input[name='email']")
            assert setup.current_url.split("?")[0].endswith("/login")
        with scenario.etape("Saisir les identifiants administrateur et se connecter"):
            lp.saisir_email(ReadConfig.getAdminEmail())
            lp.saisir_mot_de_passe(ReadConfig.getAdminPassword())
            lp.cliquer_se_connecter()
        with scenario.etape("Vérifier le retour automatique sur /admin/specialties"):
            lp.attendre_url("/admin/specialties")
            lp.attendre_titre_page("Spécialités")
            assert setup.title == "Spécialités — FitClub"
            assert "Liste des spécialités" in setup.find_element("tag name", "body").text
        scenario.terminer("****** TEST PASSED : redirection puis retour sur la page demandée ******")
