"""Niveau Interface — Connexion valide d'un administrateur (partitions d'équivalence)."""
import pytest

from pages.DashboardPage import DashboardPage
from pages.LoginPage import LoginPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_002_Login:

    @pytest.mark.partitions
    def test_connexion_admin_vers_tableau_de_bord(self, setup, base_url):
        """TC-UI-02 : identifiants admin valides -> /dashboard, espace d'administration."""
        scenario = Scenario(logger, "TC-UI-02 - connexion valide de l'administrateur")
        lp = LoginPage(setup, base_url)
        with scenario.etape("Ouvrir /login et saisir les identifiants administrateur"):
            lp.ouvrir()
            lp.saisir_email(ReadConfig.getAdminEmail())
            lp.saisir_mot_de_passe(ReadConfig.getAdminPassword())
        with scenario.etape("Cliquer sur « Se connecter » et attendre le tableau de bord"):
            lp.cliquer_se_connecter()
            dash = DashboardPage(setup, base_url).attendre()
        with scenario.etape("Vérifier le titre, le message d'accueil et le badge de rôle"):
            assert setup.title == "Tableau de bord — FitClub"
            assert dash.flash_succes() == "Connexion réussie."
            assert dash.badge_espace() == "Espace administration"
            assert dash.role_utilisateur() == "admin"
            assert dash.nom_utilisateur() != ""
        with scenario.etape("Vérifier que le menu admin est visible et que les statistiques s'affichent"):
            liens = dash.liens_sidebar()
            for attendu in ("Tableau de bord", "Spécialités", "Coachs", "Adhérents",
                            "Abonnements", "Séances", "Planning", "Réservations"):
                assert attendu in liens, f"Lien admin manquant : {attendu} ({liens})"
            assert "Mon profil" in liens
            dash.attendre_texte("Dernières réservations")
            assert dash.contient_texte_tableau("Aucune réservation.") or len(dash.lignes_tableau()) >= 1
        scenario.terminer("****** TEST PASSED : connexion admin et tableau de bord ******")
