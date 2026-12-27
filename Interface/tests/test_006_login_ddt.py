"""Niveau Interface — Connexion pilotée par les données (TestData/LoginData.xlsx).

Technique : données pilotées (DDT) + partitions d'équivalence. Chaque ligne du
classeur décrit un couple e-mail / mot de passe, le profil attendu et le
résultat attendu. Le test écrit « Pass » ou « Fail » dans la colonne « resultat ».
"""
import os

import pytest
from selenium.webdriver.support.ui import WebDriverWait

from pages.DashboardPage import DashboardPage
from pages.LoginPage import LoginPage
from utilities import XLUtils
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()
FICHIER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "..", "TestData", "LoginData.xlsx"))
FEUILLE = "login"

# profil attendu (badge du tableau de bord) -> rôle affiché dans la barre supérieure
ROLES = {
    "Espace administration": "admin",
    "Espace coach": "coach",
    "Espace adhérent": "member",
}


class Test_006_LoginDDT:

    @pytest.mark.ddt
    @pytest.mark.partitions
    def test_connexion_pilotee_par_excel(self, setup, base_url):
        """TC-UI-06 : toutes les lignes de LoginData.xlsx donnent le résultat attendu."""
        scenario = Scenario(logger, "TC-UI-06 - connexion pilotée par LoginData.xlsx")
        lignes = XLUtils.getRowCount(FICHIER, FEUILLE)
        assert lignes >= 2, "Le classeur LoginData.xlsx doit contenir des lignes de données"
        statuts = []

        for r in range(2, lignes + 1):
            email = XLUtils.readData(FICHIER, FEUILLE, r, 1) or ""
            mot_de_passe = XLUtils.readData(FICHIER, FEUILLE, r, 2) or ""
            profil_attendu = XLUtils.readData(FICHIER, FEUILLE, r, 3) or ""
            resultat_attendu = (XLUtils.readData(FICHIER, FEUILLE, r, 4) or "").strip().lower()

            lp = LoginPage(setup, base_url)
            with scenario.etape(f"Ligne {r} : ouvrir une session vierge puis /login"):
                setup.delete_all_cookies()
                lp.ouvrir()
            with scenario.etape(f"Ligne {r} : saisir « {email} » et envoyer le formulaire"):
                lp.se_connecter(email, mot_de_passe)

            connecte = False
            try:
                WebDriverWait(setup, 5).until(lambda d: "/dashboard" in d.current_url)
                connecte = True
            except Exception:
                connecte = False

            if resultat_attendu == "succes":
                with scenario.etape(f"Ligne {r} : vérifier l'accès au profil « {profil_attendu} »"):
                    ok = connecte
                    if ok:
                        dash = DashboardPage(setup, base_url)
                        badge = dash.badge_espace()
                        role = dash.role_utilisateur()
                        ok = (badge == profil_attendu and role == ROLES.get(profil_attendu)
                              and setup.title == "Tableau de bord — FitClub")
                        if not ok:
                            logger.info("    ligne %s : badge=%r role=%r titre=%r",
                                        r, badge, role, setup.title)
            else:
                with scenario.etape(f"Ligne {r} : vérifier le refus et le message d'erreur inline"):
                    ok = not connecte
                    if ok:
                        try:
                            lp.attendre_visible(".invalid-feedback", timeout=5)
                            ok = "/login" in setup.current_url
                        except Exception:
                            ok = False
                    # L'e-mail saisi est conservé dans le champ (old input)
                    if ok:
                        ok = lp.valeur_email() == email

            statut = "Pass" if ok else "Fail"
            XLUtils.writeData(FICHIER, FEUILLE, r, 5, statut)
            logger.info("    ligne %s : %s / attendu %s -> connecté=%s => %s",
                        r, email, resultat_attendu, connecte, statut)
            statuts.append(statut)

        with scenario.etape("Vérifier que chaque ligne Excel est marquée « Pass »"):
            assert "Fail" not in statuts, f"Lignes en échec dans LoginData.xlsx : {statuts}"
        scenario.terminer("****** TEST PASSED : DDT connexion (toutes les lignes) ******")
