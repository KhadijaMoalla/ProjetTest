"""Niveau Interface — Valeurs limites sur la création d'une spécialité.

- nom composé uniquement d'espaces : refusé (champ vide après nettoyage serveur) ;
- nom de 256 caractères : refusé (limite maximale 255) ;
- nom de 255 caractères : accepté (valeur limite haute).
"""
import pytest

from pages.SpecialtiesPage import SpecialtiesPage
from utilities.newCustomLogger import LogGen
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_009_SpecialitesLimites:

    @pytest.mark.valeurs_limites
    def test_limites_de_longueur_du_nom_de_specialite(self, setup, base_url, connexion):
        """TC-UI-09 : espaces, 256 caractères refusés ; 255 caractères acceptés."""
        scenario = Scenario(logger, "TC-UI-09 - valeurs limites du nom de spécialité")
        with scenario.etape("Se connecter en administrateur et ouvrir le formulaire de création"):
            connexion()
            sp = SpecialtiesPage(setup, base_url)
            sp.ouvrir_formulaire_creation()
            assert setup.title == "Nouvelle spécialité — FitClub"

        with scenario.etape("Soumettre un nom fait uniquement d'espaces : erreur serveur attendue"):
            sp.remplir_formulaire("   ", "Test valeurs limites")
            anciennes = sp.capturer_alertes()
            sp.soumettre()
            sp.attendre_staleness(anciennes)
            message = sp.flash_erreur().lower()
            assert "nom" in message, f"Erreur attendue sur le champ nom : {message!r}"
            assert setup.current_url.endswith("/admin/specialties/create")

        with scenario.etape("Soumettre un nom de 256 caractères : erreur de longueur maximale"):
            sp.attendre_visible("#nom")
            sp.remplir_formulaire("y" * 256, "Test valeurs limites")
            anciennes = sp.capturer_alertes()
            sp.soumettre()
            sp.attendre_staleness(anciennes)
            message = sp.flash_erreur().lower()
            assert "255" in message or "nom" in message, f"Erreur attendue : {message!r}"
            assert setup.current_url.endswith("/admin/specialties/create")

        nom_limite = "QA-UI-Lim-" + "x" * 245  # 10 + 245 = 255 caractères
        assert len(nom_limite) == 255
        with scenario.etape("Soumettre un nom de 255 caractères : création acceptée (limite haute)"):
            sp.attendre_visible("#nom")
            sp.remplir_formulaire(nom_limite, "Test valeur limite 255")
            anciennes = sp.capturer_alertes()
            sp.soumettre()
            sp.attendre_staleness(anciennes)
            sp.attendre_liste()
            assert sp.flash_succes() == "Spécialité créée avec succès."
            assert sp.contient_texte_tableau(nom_limite)

        with scenario.etape("Nettoyer : supprimer la spécialité créée à la limite"):
            assert sp.supprimer(nom_limite) == "Spécialité supprimée."
            sp.attendre_absence_ligne(nom_limite)

        scenario.terminer("****** TEST PASSED : valeurs limites 0 / 255 / 256 caractères ******")
