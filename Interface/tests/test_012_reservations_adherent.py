"""Niveau Interface — Réservation puis annulation d'une séance par un adhérent.

Décor : un créneau QA (séance + planning daté dans le futur) est créé via la
session HTTP administrateur, puis l'adhérent le réserve et l'annule dans
l'interface Selenium. Le créneau est supprimé en fin de test.
"""
from datetime import date, timedelta
import uuid

import pytest
from selenium.webdriver.common.by import By

from pages.ReservationsPage import ReservationsPage
from utilities.newCustomLogger import LogGen
from utilities.readProperties import ReadConfig
from utilities.scenario import Scenario

logger = LogGen.loggen()


@pytest.mark.partitions
class Test_012_ReservationsAdherent:

    def test_reserver_puis_annuler_un_creneau(self, setup, base_url, connexion, admin_api):
        """TC-UI-12 : Réserver -> flash + badge Réservé + « Mes réservations », puis Annuler."""
        scenario = Scenario(logger, "TC-UI-12 - réserver puis annuler une séance")
        suffixe = uuid.uuid4().hex[:6]
        titre = f"QA-UI-Resa-{suffixe}"
        salle = f"QA-UI-Salle-{suffixe}"
        date_seance = (date.today() + timedelta(days=7)).isoformat()
        creneau = admin_api.creer_creneau_qa(titre, salle, date_seance, debut="18:00", fin="19:00")

        try:
            with scenario.etape("Se connecter en adhérent et ouvrir « Réserver une séance »"):
                connexion(ReadConfig.getMemberEmail(), ReadConfig.getMemberPassword())
                rp = ReservationsPage(setup, base_url).ouvrir()
                assert setup.title == "Réserver une séance — FitClub"
                assert rp.contient_texte_tableau(titre)

            with scenario.etape("Vérifier la ligne du créneau QA (salle, horaire, bouton Réserver)"):
                ligne = rp.ligne_creneau(titre).text
                assert salle in ligne
                assert "18:00 - 19:00" in ligne
                assert "Réserver" in ligne

            with scenario.etape("Cliquer sur « Réserver » et vérifier le message de confirmation"):
                flash = rp.reserver(titre)
                assert "Votre place est réservée" in flash, f"Flash inattendu : {flash!r}"
                assert titre in flash
                assert setup.current_url.endswith("/planning")

            with scenario.etape("Vérifier le badge « Réservé » et l'apparition dans « Mes réservations »"):
                statut = rp.statut_creneau(titre)
                assert "Réservé" in statut, f"Badge Réservé absent : {statut!r}"
                assert "Réserver" not in statut, f"Bouton Réserver encore présent : {statut!r}"
                assert rp.a_reservation(titre), "La réservation n'apparaît pas dans « Mes réservations »"
                assert rp.item_reservation(titre).text.strip() != ""

            with scenario.etape("Cliquer sur « Annuler » et accepter la confirmation JavaScript"):
                flash = rp.annuler(titre)
                assert flash == "Réservation annulée.", f"Flash inattendu : {flash!r}"

            with scenario.etape("Vérifier que la place est libérée (bouton Réserver de retour)"):
                assert not rp.a_reservation(titre), "La réservation annulée est toujours listée"
                statut = rp.statut_creneau(titre)
                assert "Réservé" not in statut, f"Badge Réservé encore présent : {statut!r}"
                bouton = rp.ligne_creneau(titre).find_element(
                    By.XPATH, ".//button[normalize-space()='Réserver']")
                assert bouton.is_displayed()

            scenario.terminer("****** TEST PASSED : réservation puis annulation ******")
        finally:
            admin_api.supprimer_seance(creneau["session_id"])
