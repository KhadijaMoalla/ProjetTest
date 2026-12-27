"""Niveau API — Gestion des spécialités par l'administrateur (CRUD + validation).

Techniques boîte noire : partitions d'équivalence (champs valides / invalides) et
valeurs limites sur la longueur du nom (1 et 255 acceptés, 256 refusé).
"""
import pytest

from utilities.webClient import WebClient, analyser_alertes, suffixe
from tests.conftest import trouver_id_pagine

AFFICHER = "Spécialité"


def _id_specialite(admin, marqueur):
    return trouver_id_pagine(admin, "/admin/specialties", marqueur, "/admin/specialties", max_pages=3)


@pytest.mark.partitions
class TestSpecialites:

    def test_cycle_complet_creation_modification_suppression(self, admin):
        s = suffixe()
        nom = f"QA-Spec-{s}"
        description = f"Description QA {s}"
        admin.get("/admin/specialties/create")

        # Création
        r = admin.post("/admin/specialties", {"nom": nom, "description": description})
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/specialties")
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Spécialité créée avec succès."
        assert nom in page.text and description in page.text

        identifiant = _id_specialite(admin, description)
        assert identifiant, "La spécialité créée doit apparaître dans la liste"

        # Modification
        nouveau_nom = f"QA-Spec-Mod-{s}"
        nouvelle_description = f"Description QA modifiée {s}"
        r = admin.put(f"/admin/specialties/{identifiant}", {
            "nom": nouveau_nom, "description": nouvelle_description,
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Spécialité mise à jour."
        assert nouveau_nom in page.text
        assert nom not in page.text

        # Suppression
        r = admin.delete(f"/admin/specialties/{identifiant}")
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Spécialité supprimée."
        assert nouveau_nom not in page.text
        assert admin.get(f"/admin/specialties/{identifiant}/edit").status_code == 404

    def test_nom_obligatoire_a_la_creation(self, admin):
        s = suffixe()
        admin.get("/admin/specialties/create")
        r = admin.post("/admin/specialties", {"nom": "", "description": f"QA-VIDE-{s}"})
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/specialties/create")
        page = admin.suivre(r)
        alertes = analyser_alertes(page.text)
        assert alertes["erreurs"], "Un message de validation doit être affiché"
        assert "required" in " ".join(alertes["erreurs"]).lower()
        # Aucune spécialité portant cette description n'a été créée
        assert _id_specialite(admin, f"QA-VIDE-{s}") is None

    def test_nom_compose_uniquement_d_espaces_refuse(self, admin):
        s = suffixe()
        admin.get("/admin/specialties/create")
        r = admin.post("/admin/specialties", {"nom": "     ", "description": f"QA-ESPACE-{s}"})
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["erreurs"]
        assert _id_specialite(admin, f"QA-ESPACE-{s}") is None

    @pytest.mark.valeurs_limites
    def test_valeurs_limites_longueur_du_nom(self, admin):
        s = suffixe()

        # Limite basse : 1 caractère accepté
        r = admin.post("/admin/specialties", {"nom": "é", "description": f"QA-LIM1-{s}"})
        assert r.status_code == 302
        id_court = _id_specialite(admin, f"QA-LIM1-{s}")
        assert id_court, "Un nom d'un caractère doit être accepté"

        # Limite haute acceptée : 255 caractères
        nom255 = ("QA" + s + "-" + "a" * 255)[:255]
        r = admin.post("/admin/specialties", {"nom": nom255, "description": f"QA-LIM255-{s}"})
        assert r.status_code == 302
        id_255 = _id_specialite(admin, f"QA-LIM255-{s}")
        assert id_255, "Un nom de 255 caractères doit être accepté"
        assert nom255 in admin.get("/admin/specialties").text

        # Limite haute refusée : 256 caractères
        nom256 = "b" * 256
        admin.get("/admin/specialties/create")
        r = admin.post("/admin/specialties", {"nom": nom256, "description": f"QA-LIM256-{s}"})
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["erreurs"]
        assert _id_specialite(admin, f"QA-LIM256-{s}") is None

        # Nettoyage
        admin.delete(f"/admin/specialties/{id_court}")
        admin.delete(f"/admin/specialties/{id_255}")

    def test_description_optionnelle(self, admin):
        s = suffixe()
        nom = f"QA-SansDesc-{s}"
        r = admin.post("/admin/specialties", {"nom": nom})
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Spécialité créée avec succès."
        assert nom in page.text
        identifiant = _id_specialite(admin, nom)
        assert identifiant
        admin.delete(f"/admin/specialties/{identifiant}")

    def test_modification_exige_toujours_un_nom(self, admin):
        s = suffixe()
        description = f"QA-MAJ-{s}"
        admin.post("/admin/specialties", {"nom": f"QA-Avant-{s}", "description": description})
        identifiant = _id_specialite(admin, description)
        assert identifiant

        admin.get(f"/admin/specialties/{identifiant}/edit")
        r = admin.put(f"/admin/specialties/{identifiant}", {"nom": "", "description": description})
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["erreurs"]
        # Le nom initial est conservé
        assert f"QA-Avant-{s}" in admin.get("/admin/specialties").text
        admin.delete(f"/admin/specialties/{identifiant}")

    def test_ressource_inexistante_retourne_404(self, admin):
        assert admin.get("/admin/specialties/999999/edit").status_code == 404
        assert admin.put("/admin/specialties/999999", {"nom": "Fantome"}).status_code == 404
        assert admin.delete("/admin/specialties/999999").status_code == 404
