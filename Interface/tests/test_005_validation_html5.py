"""Niveau Interface — Validation HTML5 native du formulaire de connexion."""
import pytest

from pages.LoginPage import LoginPage
from utilities.newCustomLogger import LogGen
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_005_ValidationHtml5:

    @pytest.mark.partitions
    def test_champs_vides_bloques(self, setup, base_url):
        """TC-UI-05 : les attributs required bloquent l'envoi d'un formulaire vide."""
        scenario = Scenario(logger, "TC-UI-05 - champs vides bloqués par la validation HTML5")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Ouvrir /login et laisser les champs vides"):
            lp.ouvrir()
        with scenario.etape("Cliquer sur « Se connecter » sans remplir le formulaire"):
            lp.cliquer_se_connecter()
            assert lp.validation_email() != "", "Le champ e-mail vide doit être signalé"
            assert setup.current_url.endswith("/login")
        with scenario.etape("Vérifier qu'aucune requête serveur n'a affiché d'erreur"):
            assert not lp.alerte_presente()
            assert len(setup.find_elements("css selector", ".invalid-feedback")) == 0
        scenario.terminer("****** TEST PASSED : envoi vide bloqué par HTML5 ******")
