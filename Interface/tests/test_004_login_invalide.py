"""Niveau Interface — Connexion refusée : mauvais mot de passe et e-mail inconnu."""
import pytest

from pages.LoginPage import LoginPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_004_LoginInvalide:

    @pytest.mark.partitions
    def test_mauvais_mot_de_passe(self, setup, base_url):
        """TC-UI-04 : mot de passe incorrect -> message inline, on reste sur /login."""
        scenario = Scenario(logger, "TC-UI-04 - connexion refusée (mauvais mot de passe)")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Saisir un e-mail valide et un mot de passe incorrect, puis envoyer"):
            lp.ouvrir()
            lp.se_connecter(ReadConfig.getAdminEmail(), "MauvaisMotDePasse1*")
        with scenario.etape("Attendre le message d'erreur sous le champ e-mail"):
            lp.attendre_visible(".invalid-feedback")
            assert setup.current_url.endswith("/login")
        with scenario.etape("Vérifier le message et la conservation de l'e-mail saisi"):
            assert lp.message_erreur() == "Identifiants invalides."
            assert lp.valeur_email() == ReadConfig.getAdminEmail()
            assert "/dashboard" not in setup.current_url
        scenario.terminer("****** TEST PASSED : mauvais mot de passe refusé ******")

    @pytest.mark.partitions
    def test_email_inconnu(self, setup, base_url):
        """TC-UI-04b : e-mail inexistant -> même message générique (pas de fuite d'information)."""
        scenario = Scenario(logger, "TC-UI-04b - connexion refusée (e-mail inconnu)")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Saisir un e-mail inconnu et un mot de passe quelconque"):
            lp.ouvrir()
            lp.se_connecter("inconnu@fitclub.test", "UnMotDePasse1*")
        with scenario.etape("Vérifier le message générique et le maintien sur /login"):
            lp.attendre_visible(".invalid-feedback")
            assert lp.message_erreur() == "Identifiants invalides."
            assert setup.current_url.endswith("/login")
        scenario.terminer("****** TEST PASSED : e-mail inconnu refusé ******")
