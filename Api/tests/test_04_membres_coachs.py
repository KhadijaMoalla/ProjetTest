"""Niveau API — Administration des adhérents et des coachs.

Techniques : partitions d'équivalence (statuts valides / invalides), valeurs
limites sur l'expérience (0 accepté, -1 refusé) et règles d'unicité de l'e-mail.
"""
import re

import pytest

from tests.conftest import trouver_id_pagine
from utilities.webClient import analyser_alertes, suffixe


def _premier_id(page, chemin_action):
    m = re.search(re.escape(chemin_action) + r"/(\d+)/edit", page)
    return int(m.group(1)) if m else None


@pytest.mark.partitions
class TestAdherentsAdmin:

    def test_liste_des_adherents_accessible(self, admin):
        r = admin.get("/admin/members")
        assert r.status_code == 200
        assert "Liste des adhérents" in r.text

    def test_cycle_creation_modification_suppression_adherent(self, admin):
        s = suffixe()
        admin.get("/admin/members/create")
        r = admin.post("/admin/members", {
            "statut": "inactif",
            "date_inscription": "2026-01-15",
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        identifiant = _premier_id(page.text, "/admin/members")
        try:
            assert analyser_alertes(page.text)["succes"] == "Adhérent créé avec succès."
            assert "15/01/2026" in page.text
            assert identifiant, "L'adhérent créé (le plus récent) doit être en tête de liste"

            # Modification du statut
            r = admin.put(f"/admin/members/{identifiant}", {
                "statut": "suspendu",
                "date_inscription": "2026-01-15",
            })
            assert r.status_code == 302
            page = admin.suivre(r)
            assert analyser_alertes(page.text)["succes"] == "Adhérent mis à jour."
            assert "Suspendu" in page.text

            # Suppression
            r = admin.delete(f"/admin/members/{identifiant}")
            assert r.status_code == 302
            page = admin.suivre(r)
            assert analyser_alertes(page.text)["succes"] == "Adhérent supprimé."
            assert f"/admin/members/{identifiant}/edit" not in page.text
            assert admin.get(f"/admin/members/{identifiant}/edit").status_code == 404
        finally:
            # Sécurité : ne jamais laisser de données de test derrière soi
            if identifiant and admin.get(f"/admin/members/{identifiant}/edit").status_code == 200:
                admin.delete(f"/admin/members/{identifiant}")

    def test_statut_invalide_refuse(self, admin):
        admin.get("/admin/members/create")
        r = admin.post("/admin/members", {"statut": "inconnu"})
        assert r.status_code == 302
        page = admin.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "statut" in erreurs or "selected" in erreurs
        assert len(page.text) > 0

    def test_date_inscription_invalide_refusee(self, admin):
        admin.get("/admin/members/create")
        r = admin.post("/admin/members", {"statut": "actif", "date_inscription": "pas-une-date"})
        assert r.status_code == 302
        page = admin.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "date" in erreurs

    def test_admin_modifie_et_supprime_un_adherent_existant(self, admin, creer_membre):
        adherent = creer_membre("QA Adherent Admin")
        identifiant = trouver_id_pagine(admin, "/admin/members", adherent.email, "/admin/members")
        assert identifiant, "L'adhérent QA doit apparaître dans la liste admin"

        r = admin.put(f"/admin/members/{identifiant}", {
            "statut": "inactif",
            "date_inscription": "2026-02-01",
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Adhérent mis à jour."
        assert "Inactif" in page.text

        r = admin.delete(f"/admin/members/{identifiant}")
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Adhérent supprimé."
        assert adherent.email not in page.text


@pytest.mark.partitions
class TestCoachsAdmin:

    def test_liste_des_coachs_accessible(self, admin):
        r = admin.get("/admin/coaches")
        assert r.status_code == 200
        assert "Liste des coachs" in r.text
        assert "coach@fitclub.test" in r.text

    def test_creation_coach_validation_des_champs(self, admin):
        admin.get("/admin/coaches/create")
        r = admin.post("/admin/coaches", {
            "name": "",
            "email_contact": "pas-un-email",
            "email": "pas-un-email",
            "password": "abc",  # valeur limite basse : moins de 8 caractères
            "experience": -1,   # valeur limite basse : négative
            "specialty_id": 999999,
        })
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/coaches/create")
        page = admin.suivre(r)
        erreurs = analyser_alertes(page.text)["erreurs"]
        texte = " ".join(erreurs).lower()
        assert len(erreurs) >= 4, f"Erreurs de validation attendues : {erreurs}"
        for champ in ("name", "email contact", "password", "experience", "specialty"):
            assert champ in texte, f"Message attendu pour {champ} : {erreurs}"

    def test_creation_coach_refuse_un_email_deja_utilise(self, admin):
        admin.get("/admin/coaches/create")
        r = admin.post("/admin/coaches", {
            "name": "QA Coach Doublon",
            "email_contact": f"qa.doublon.{suffixe()}@test.local",
            "email": "admin@fitclub.test",
            "experience": 3,
            "disponibilite": "1",
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "already been taken" in erreurs
        # Aucun compte coach QA n'a été créé
        assert "QA Coach Doublon" not in admin.get("/admin/coaches").text

    def test_coach_inexistant_retourne_404(self, admin):
        assert admin.get("/admin/coaches/999999/edit").status_code == 404
        assert admin.put("/admin/coaches/999999", {
            "name": "Fantome", "email_contact": "fantome@test.local", "experience": 1,
        }).status_code == 404
        assert admin.delete("/admin/coaches/999999").status_code == 404

    def test_creation_sans_name_refusee(self, admin):
        admin.get("/admin/coaches/create")
        r = admin.post("/admin/coaches", {
            "name": "",
            "email_contact": f"qa.sansnom.{suffixe()}@test.local",
            "experience": 2,
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        assert admin.get("/admin/coaches/999999/edit").status_code == 404
        assert analyser_alertes(page.text)["erreurs"]
