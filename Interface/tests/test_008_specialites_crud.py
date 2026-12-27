"""Niveau Interface — CRUD des spécialités côté administration (partitions d'équivalence)."""
import uuid

import pytest

from pages.SpecialtiesPage import SpecialtiesPage
from utilities.newCustomLogger import LogGen
from utilities.scenario import Scenario

logger = LogGen.loggen()


class Test_008_SpecialitesCRUD:

    @pytest.mark.partitions
    def test_cycle_creation_modification_suppression_specialite(self, setup, base_url, connexion):
        """TC-UI-08 : créer, modifier puis supprimer une spécialité depuis l'interface admin."""
        scenario = Scenario(logger, "TC-UI-08 - CRUD d'une spécialité via l'interface")
        suffixe = uuid.uuid4().hex[:6]
        nom = f"QA-UI-Spec-{suffixe}"
        nom_modifie = f"QA-UI-Spec-Mod-{suffixe}"

        with scenario.etape("Se connecter en administrateur puis ouvrir « Spécialités » depuis le menu"):
            dash = connexion()
            dash.cliquer_sidebar("Spécialités")
            sp = SpecialtiesPage(setup, base_url).attendre_liste()
            assert setup.title == "Spécialités — FitClub"
            assert "Nom" in sp.entetes_tableau()
            assert "Description" in sp.entetes_tableau()
            assert "Actions" in sp.entetes_tableau()

        with scenario.etape(f"Créer la spécialité « {nom} » et vérifier le flash et la ligne"):
            assert sp.creer(nom, "Spécialité créée par le test interface") == "Spécialité créée avec succès."
            assert setup.current_url.endswith("/admin/specialties")
            assert sp.contient_texte_tableau(nom)
            assert "Spécialité créée par le test interface" in sp.texte_tableau()

        with scenario.etape(f"Modifier la spécialité en « {nom_modifie} » et vérifier la mise à jour"):
            assert sp.modifier(nom, nom_modifie, "Description modifiée") == "Spécialité mise à jour."
            assert sp.contient_texte_tableau(nom_modifie)
            assert "Description modifiée" in sp.texte_tableau()
            assert nom not in sp.texte_tableau()

        with scenario.etape("Supprimer la spécialité (confirmation JavaScript) et vérifier sa disparition"):
            assert sp.supprimer(nom_modifie) == "Spécialité supprimée."
            sp.attendre_absence_ligne(nom_modifie)
            assert nom_modifie not in sp.texte_tableau()

        scenario.terminer("****** TEST PASSED : CRUD spécialité via l'interface ******")
