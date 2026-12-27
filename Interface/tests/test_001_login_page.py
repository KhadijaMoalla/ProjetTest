"""Niveau Interface — Page de connexion (champs, validation HTML5, lien d'inscription)."""
from pages.LoginPage import LoginPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_001_LoginPage:
    """TC-UI-01 : contrôles statiques de la page /login (système, boîte noire)."""

    def test_elements_de_la_page_de_connexion(self, setup, base_url):
        scenario = Scenario(logger, "TC-UI-01 - éléments de la page de connexion")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Ouvrir /login et vérifier le titre"):
            lp.ouvrir()
            assert setup.title == "Connexion — FitClub"
            assert lp.titre_entete() == "Connexion"
        with scenario.etape("Vérifier la présence des champs e-mail, mot de passe et du bouton"):
            assert lp.attendre_visible("input[name='email']").is_displayed()
            assert lp.attendre_visible("input[name='password']").is_displayed()
            assert lp.attendre_visible("button[type='submit']").text.strip() == "Se connecter"
        with scenario.etape("Vérifier que les champs sont obligatoires (attribut required)"):
            assert lp.champ_est_requis("input[name='email']")
            assert lp.champ_est_requis("input[name='password']")
        with scenario.etape("Vérifier la présence du lien vers l'inscription"):
            assert lp.a_lien_inscription()
        scenario.terminer("****** TEST PASSED : page de connexion conforme ******")

    def test_lien_inscription_ouvre_le_formulaire_adherent(self, setup, base_url):
        scenario = Scenario(logger, "TC-UI-01b - le lien d'inscription ouvre /register")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Ouvrir /login puis cliquer sur « Créer un compte adhérent »"):
            lp.ouvrir()
            lp.cliquer_inscription()
        with scenario.etape("Vérifier la page d'inscription et ses champs"):
            assert "/register" in setup.current_url
            assert lp.titre_inscription() == "Créer un compte adhérent"
            for selecteur in ("input[name='name']", "input[name='email']",
                              "input[name='password']", "input[name='password_confirmation']"):
                assert lp.attendre_visible(selecteur).is_displayed()
            assert lp.champ_est_requis("input[name='name']")
            assert lp.champ_est_requis("input[name='email']")
        scenario.terminer("****** TEST PASSED : formulaire d'inscription affiché ******")

    def test_email_invalide_bloque_par_html5(self, setup, base_url):
        scenario = Scenario(logger, "TC-UI-01c - e-mail mal formé bloqué par HTML5")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Ouvrir /login et saisir un e-mail sans arobase"):
            lp.ouvrir()
            lp.saisir_email("adresse-invalide")
            lp.saisir_mot_de_passe("UnMotDePasse1*")
        with scenario.etape("Cliquer sur « Se connecter » : le navigateur doit bloquer l'envoi"):
            lp.cliquer_se_connecter()
            assert lp.validation_email() != "", "Le champ e-mail devrait être signalé invalide"
            assert setup.current_url.endswith("/login")
            assert not lp.alerte_presente()
        scenario.terminer("****** TEST PASSED : validation HTML5 de l'e-mail ******")
