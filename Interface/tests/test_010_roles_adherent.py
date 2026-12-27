"""Niveau Interface — Contrôle d'accès de l'espace adhérent (sécurité applicative).

Un adhérent voit son propre menu (abonnement, réservation, planning, paiements)
et ne peut pas ouvrir les pages d'administration ou de coach (HTTP 403).
"""
import re

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from pages.BasePage import BasePage
from pages.ReservationsPage import ReservationsPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


def _texte_body(driver):
    return driver.find_element(By.TAG_NAME, "body").text


@pytest.mark.securite
class Test_010_RolesAdherent:

    def test_menu_et_pages_de_l_adherent(self, setup, base_url, connexion):
        """TC-UI-10 : l'adhérent ne voit que son espace et ses pages sont accessibles."""
        scenario = Scenario(logger, "TC-UI-10 - espace adhérent : menu et pages autorisées")
        with scenario.etape("Se connecter avec le compte adhérent de démonstration"):
            dash = connexion(ReadConfig.getMemberEmail(), ReadConfig.getMemberPassword())
            assert setup.title == "Tableau de bord — FitClub"
            assert dash.badge_espace() == "Espace adhérent"
            assert dash.role_utilisateur() == "member"

        with scenario.etape("Vérifier le menu latéral : liens adhérent présents, liens admin absents"):
            liens = dash.liens_sidebar()
            for attendu in ("Tableau de bord", "Mon abonnement", "Réserver une séance",
                            "Mon planning", "Mes paiements", "Mon profil"):
                assert attendu in liens, f"Lien adhérent manquant : {attendu} ({liens})"
            for interdit in ("Spécialités", "Coachs", "Adhérents", "Abonnements", "Souscriptions",
                             "Paiements", "Séances", "Planning", "Réservations", "E-mails envoyés",
                             "Mes séances"):
                assert interdit not in liens, f"Lien admin/coach visible par un adhérent : {interdit}"

        with scenario.etape("Ouvrir « Mon abonnement » : formules et bouton « Choisir » visibles"):
            dash.cliquer_sidebar("Mon abonnement")
            page = BasePage(setup, base_url)
            page.attendre_url("/mon-espace/abonnements")
            page.attendre_titre_page("Mes abonnements")
            page.attendre_visible("table.table")
            body = _texte_body(setup)
            assert "Choisir" in body, "Aucune formule avec bouton « Choisir »"
            assert "DT" in body

        with scenario.etape("Ouvrir « Mon planning » : calendrier et réservations personnelles"):
            dash.cliquer_sidebar("Mon planning")
            page.attendre_url("/mon-espace/planning")
            page.attendre_titre_page("Mon planning")
            assert "Mes séances réservées" in _texte_body(setup)

        with scenario.etape("Ouvrir « Réserver une séance » : tableau des créneaux à venir"):
            page = ReservationsPage(setup, base_url).ouvrir()
            entetes = page.entetes_tableau()
            for attendu in ("Séance", "Coach", "Date", "Horaire", "Salle", "Places", "Action"):
                assert attendu in entetes, f"Colonne manquante : {attendu} ({entetes})"

        scenario.terminer("****** TEST PASSED : espace adhérent conforme ******")

    @pytest.mark.parametrize("chemin", ["/admin/specialties", "/admin/members",
                                        "/admin/sessions", "/coach/planning",
                                        "/coach/seances"])
    def test_adultere_d_url_refuse_avec_403(self, setup, base_url, connexion, chemin):
        """TC-UI-10b : un adhérent qui saisit une URL admin/coach reçoit une page 403."""
        scenario = Scenario(logger, f"TC-UI-10b - adhérent sur {chemin} : accès refusé")
        with scenario.etape("Se connecter en tant qu'adhérent"):
            connexion(ReadConfig.getMemberEmail(), ReadConfig.getMemberPassword())
        with scenario.etape(f"Ouvrir directement {chemin}"):
            setup.get(base_url + chemin)
            WebDriverWait(setup, 10).until(
                lambda d: "Accès non autorisé" in _texte_body(d) or "Forbidden" in d.title)
            assert setup.title == "Forbidden", f"Titre 403 attendu, obtenu : {setup.title!r}"
            assert "Accès non autorisé." in _texte_body(setup)
            assert re.search(r"\b403\b", _texte_body(setup)), "Code HTTP 403 absent de la page"
            assert "/admin/" not in setup.title and "/coach/" not in setup.title
        scenario.terminer(f"****** TEST PASSED : 403 sur {chemin} pour un adhérent ******")
