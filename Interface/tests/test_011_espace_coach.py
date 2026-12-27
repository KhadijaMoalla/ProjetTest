"""Niveau Interface — Espace coach : menu, contrôle d'accès et gestion de ses séances."""
import uuid

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from pages.BasePage import BasePage
from pages.CoachSeancesPage import CoachSeancesPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


def _texte_body(driver):
    return driver.find_element(By.TAG_NAME, "body").text


@pytest.mark.securite
class Test_011_EspaceCoach:

    def test_menu_et_planning_du_coach(self, setup, base_url, connexion):
        """TC-UI-11 : le coach voit son espace, son planning, et n'a pas le menu admin."""
        scenario = Scenario(logger, "TC-UI-11 - espace coach : menu et planning")
        with scenario.etape("Se connecter avec le compte coach de démonstration"):
            dash = connexion(ReadConfig.getCoachEmail(), ReadConfig.getCoachPassword())
            assert dash.badge_espace() == "Espace coach"
            assert dash.role_utilisateur() == "coach"
            liens = dash.liens_sidebar()
            for attendu in ("Tableau de bord", "Mon planning", "Mes séances", "Mon profil"):
                assert attendu in liens, f"Lien coach manquant : {attendu} ({liens})"
            for interdit in ("Spécialités", "Adhérents", "Coachs", "Abonnements",
                             "Souscriptions", "Paiements", "Réservations", "E-mails envoyés"):
                assert interdit not in liens, f"Lien admin visible par un coach : {interdit}"

        with scenario.etape("Ouvrir « Mon planning » : calendrier et réservations du jour"):
            dash.cliquer_sidebar("Mon planning")
            page = BasePage(setup, base_url)
            page.attendre_url("/coach/planning")
            page.attendre_titre_page("Mon planning")
            assert setup.title == "Mon planning — FitClub"
            assert "Réservations du jour" in _texte_body(setup)

        with scenario.etape("Tenter d'ouvrir une page d'administration : accès refusé (403)"):
            setup.get(base_url + "/admin/members")
            WebDriverWait(setup, 10).until(lambda d: "Accès non autorisé" in _texte_body(d))
            assert setup.title == "Forbidden"
            assert "Accès non autorisé." in _texte_body(setup)

        scenario.terminer("****** TEST PASSED : espace coach conforme ******")

    def test_coach_cree_puis_supprime_une_seance(self, setup, base_url, connexion):
        """TC-UI-11b : un coach crée une séance QA et la supprime depuis « Mes séances »."""
        scenario = Scenario(logger, "TC-UI-11b - création et suppression d'une séance par le coach")
        titre = f"QA-UI-Seance-{uuid.uuid4().hex[:6]}"
        with scenario.etape("Se connecter en coach puis ouvrir « Mes séances »"):
            dash = connexion(ReadConfig.getCoachEmail(), ReadConfig.getCoachPassword())
            dash.cliquer_sidebar("Mes séances")
            seances = CoachSeancesPage(setup, base_url).attendre_liste()
            assert setup.title == "Mes séances — FitClub"
            entetes = seances.entetes_tableau()
            assert "Titre" in entetes and "Capacité" in entetes and "Actions" in entetes

        with scenario.etape(f"Créer la séance « {titre} » (capacité 8, durée 45 minutes)"):
            seances.cliquer_nouvelle()
            assert setup.title == "Nouvelle séance — FitClub"
            seances.remplir_formulaire(titre, "Collectif", "Séance créée par le test interface",
                                       capacite=8, duree=45)
            seances.soumettre()
            seances.attendre_url("/coach/planning/jour/")
            page = BasePage(setup, base_url)
            page.attendre_titre_page("Ajouter un créneau")
            assert page.flash_succes() == "Séance créée. Choisissez maintenant la date et l'heure du créneau."
            requete = setup.current_url
            assert "session_id=" in requete, f"Identifiant de séance absent de l'URL : {requete}"

        with scenario.etape("Revenir sur « Mes séances » et vérifier la présence de la séance"):
            seances.ouvrir()
            assert seances.contient_texte_tableau(titre)
            ligne = seances.ligne_contenant(titre).text
            assert "Collectif" in ligne
            assert "8" in ligne and "45" in ligne

        with scenario.etape("Supprimer la séance créée (confirmation JavaScript) et vérifier sa disparition"):
            assert seances.supprimer(titre) == "Séance supprimée."
            seances.attendre_absence_ligne(titre)
            assert titre not in seances.texte_tableau()

        scenario.terminer("****** TEST PASSED : séance créée puis supprimée par le coach ******")
