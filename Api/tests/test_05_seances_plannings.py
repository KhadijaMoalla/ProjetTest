"""Niveau API — Séances et plannings (admin + coach).

Techniques boîte noire : partitions d'équivalence et valeurs limites sur la
capacité/durée (0 refusé, 1 accepté) et les horaires (heure_fin > heure_debut).
"""
import re
from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

import pytest

from tests.conftest import (
    creer_planning_admin, creer_seance_admin, id_coach_demo, trouver_id_pagine,
)
from utilities.webClient import analyser_alertes, suffixe

DATE_FUTURE = (date.today() + timedelta(days=7)).isoformat()


@pytest.mark.partitions
class TestSeancesAdmin:

    def test_liste_des_seances_accessible(self, admin):
        r = admin.get("/admin/sessions")
        assert r.status_code == 200
        assert "Liste des séances" in r.text

    def test_cycle_creation_modification_suppression_seance(self, admin):
        s = suffixe()
        titre = f"QA-Seance-{s}"
        coach_id = id_coach_demo(admin)
        admin.get("/admin/sessions/create")

        r = admin.post("/admin/sessions", {
            "coach_id": coach_id,
            "titre": titre,
            "type": "collectif",
            "description": "Séance QA",
            "capacite": 20,
            "duree_minutes": 45,
        })
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/sessions")
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Séance créée avec succès."
        assert titre in page.text

        identifiant = trouver_id_pagine(admin, "/admin/sessions", titre, "/admin/sessions", 3)
        assert identifiant

        nouveau_titre = f"QA-Seance-Mod-{s}"
        r = admin.put(f"/admin/sessions/{identifiant}", {
            "coach_id": coach_id,
            "titre": nouveau_titre,
            "type": "individuel",
            "description": "Séance QA modifiée",
            "capacite": 10,
            "duree_minutes": 30,
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Séance mise à jour."
        assert nouveau_titre in page.text

        r = admin.delete(f"/admin/sessions/{identifiant}")
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Séance supprimée."
        assert nouveau_titre not in page.text
        assert admin.get(f"/admin/sessions/{identifiant}/edit").status_code == 404

    def test_champs_obligatoires_a_la_creation(self, admin):
        admin.get("/admin/sessions/create")
        r = admin.post("/admin/sessions", {
            "coach_id": "", "titre": "", "type": "", "capacite": "", "duree_minutes": "",
        })
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/sessions/create")
        page = admin.suivre(r)
        erreurs = analyser_alertes(page.text)["erreurs"]
        texte = " ".join(erreurs).lower()
        assert len(erreurs) >= 5, f"5 champs obligatoires attendus : {erreurs}"
        for champ in ("coach", "titre", "type", "capacite", "duree"):
            assert champ in texte, f"Message attendu pour {champ} : {erreurs}"

    def test_coach_inexistant_refuse(self, admin):
        s = suffixe()
        admin.get("/admin/sessions/create")
        r = admin.post("/admin/sessions", {
            "coach_id": 999999,
            "titre": f"QA-CoachFantome-{s}",
            "type": "collectif",
            "capacite": 10,
            "duree_minutes": 30,
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["erreurs"]
        assert trouver_id_pagine(admin, "/admin/sessions", f"QA-CoachFantome-{s}",
                                 "/admin/sessions", 2) is None

    @pytest.mark.valeurs_limites
    def test_valeurs_limites_capacite_et_duree(self, admin):
        s = suffixe()
        coach_id = id_coach_demo(admin)

        # Valeur refusée : 0
        admin.get("/admin/sessions/create")
        r = admin.post("/admin/sessions", {
            "coach_id": coach_id,
            "titre": f"QA-Zero-{s}",
            "type": "collectif",
            "capacite": 0,
            "duree_minutes": 0,
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "capacite" in erreurs and "duree" in erreurs
        assert trouver_id_pagine(admin, "/admin/sessions", f"QA-Zero-{s}", "/admin/sessions", 2) is None

        # Valeur limite acceptée : 1
        titre = f"QA-Min-{s}"
        r = admin.post("/admin/sessions", {
            "coach_id": coach_id,
            "titre": titre,
            "type": "collectif",
            "capacite": 1,
            "duree_minutes": 1,
        })
        assert r.status_code == 302
        identifiant = trouver_id_pagine(admin, "/admin/sessions", titre, "/admin/sessions", 3)
        assert identifiant, "Capacité et durée à 1 doivent être acceptées"
        admin.delete(f"/admin/sessions/{identifiant}")


@pytest.mark.partitions
class TestPlanningsAdmin:

    def test_liste_des_plannings_accessible(self, admin):
        r = admin.get("/admin/plannings")
        assert r.status_code == 200
        assert "Liste des plannings" in r.text

    def test_cycle_creation_modification_suppression_planning(self, admin):
        s = suffixe()
        seance_id = creer_seance_admin(admin, f"QA-SeancePlan-{s}")
        try:
            salle = f"QA-Salle-{s}"
            admin.get("/admin/plannings/create")
            r = admin.post("/admin/plannings", {
                "session_id": seance_id,
                "date_seance": DATE_FUTURE,
                "heure_debut": "18:00",
                "heure_fin": "19:00",
                "salle": salle,
            })
            assert r.status_code == 302
            assert r.headers["Location"].endswith("/admin/plannings")
            page = admin.suivre(r)
            assert analyser_alertes(page.text)["succes"] == "Planning créé avec succès."
            assert salle in page.text

            identifiant = trouver_id_pagine(admin, "/admin/plannings", salle, "/admin/plannings")
            assert identifiant

            nouvelle_salle = f"QA-Salle-Mod-{s}"
            r = admin.put(f"/admin/plannings/{identifiant}", {
                "session_id": seance_id,
                "date_seance": DATE_FUTURE,
                "heure_debut": "18:30",
                "heure_fin": "19:30",
                "salle": nouvelle_salle,
            })
            assert r.status_code == 302
            page = admin.suivre(r)
            assert analyser_alertes(page.text)["succes"] == "Planning mis à jour."
            assert nouvelle_salle in page.text

            r = admin.delete(f"/admin/plannings/{identifiant}")
            assert r.status_code == 302
            page = admin.suivre(r)
            assert analyser_alertes(page.text)["succes"] == "Planning supprimé."
            assert nouvelle_salle not in page.text
            assert admin.get(f"/admin/plannings/{identifiant}/edit").status_code == 404
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    @pytest.mark.valeurs_limites
    def test_valeurs_limites_heure_de_fin(self, admin):
        s = suffixe()
        seance_id = creer_seance_admin(admin, f"QA-SeanceHeure-{s}")
        try:
            base = {
                "session_id": seance_id,
                "date_seance": DATE_FUTURE,
                "heure_debut": "18:00",
                "salle": f"QA-Horaire-{s}",
            }

            # heure_fin = heure_debut : refusée
            admin.get("/admin/plannings/create")
            r = admin.post("/admin/plannings", {**base, "heure_fin": "18:00"})
            assert r.status_code == 302
            assert r.headers["Location"].endswith("/admin/plannings/create")
            page = admin.suivre(r)
            err = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
            assert "heure" in err or "after" in err

            # heure_fin < heure_debut : refusée
            admin.get("/admin/plannings/create")
            r = admin.post("/admin/plannings", {**base, "heure_fin": "17:59"})
            assert r.status_code == 302
            page = admin.suivre(r)
            err = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
            assert "heure" in err or "after" in err

            assert trouver_id_pagine(admin, "/admin/plannings", base["salle"],
                                     "/admin/plannings") is None

            # heure_fin = heure_debut + 1 minute : acceptée
            r = admin.post("/admin/plannings", {**base, "heure_fin": "18:01"})
            assert r.status_code == 302
            assert r.headers["Location"].endswith("/admin/plannings")
            identifiant = trouver_id_pagine(admin, "/admin/plannings", base["salle"],
                                            "/admin/plannings")
            assert identifiant, "Un créneau d'une minute doit être accepté"
            admin.delete(f"/admin/plannings/{identifiant}")
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    def test_salle_et_format_horaire_invalides(self, admin):
        s = suffixe()
        seance_id = creer_seance_admin(admin, f"QA-SeanceFormat-{s}")
        try:
            admin.get("/admin/plannings/create")
            r = admin.post("/admin/plannings", {
                "session_id": seance_id,
                "date_seance": DATE_FUTURE,
                "heure_debut": "8h",
                "heure_fin": "9h",
                "salle": "",
            })
            assert r.status_code == 302
            page = admin.suivre(r)
            erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
            assert "salle" in erreurs
            assert "heure" in erreurs
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    def test_seance_inexistante_refusee(self, admin):
        admin.get("/admin/plannings/create")
        r = admin.post("/admin/plannings", {
            "session_id": 999999,
            "date_seance": DATE_FUTURE,
            "heure_debut": "10:00",
            "heure_fin": "11:00",
            "salle": f"QA-SansSeance-{suffixe()}",
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "session" in erreurs or "seance" in erreurs

    def test_supprimer_une_seance_supprime_ses_plannings(self, admin):
        s = suffixe()
        seance_id = creer_seance_admin(admin, f"QA-SeanceCascade-{s}")
        salle = f"QA-Cascade-{s}"
        planning_id = creer_planning_admin(admin, seance_id, salle)
        assert planning_id

        r = admin.delete(f"/admin/sessions/{seance_id}")
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Séance supprimée."
        assert trouver_id_pagine(admin, "/admin/plannings", salle, "/admin/plannings") is None


@pytest.mark.partitions
class TestCoachSeancesPlanning:

    def test_liste_des_seances_du_coach(self, coach):
        r = coach.get("/coach/seances")
        assert r.status_code == 200
        assert "Liste des séances" in r.text

    def test_cycle_seance_et_creneau_du_coach(self, coach):
        s = suffixe()
        titre = f"QA-CoachSeance-{s}"
        r = coach.post("/coach/seances", {
            "titre": titre,
            "type": "collectif",
            "description": "Séance du coach QA",
            "capacite": 12,
            "duree_minutes": 50,
        })
        assert r.status_code == 302
        location = r.headers["Location"]
        assert "/coach/planning/jour/" in location
        seance_id = int(parse_qs(urlparse(location).query)["session_id"][0])

        page = coach.get("/coach/seances")
        assert titre in page.text

        # Modification
        nouveau_titre = f"QA-CoachSeance-Mod-{s}"
        r = coach.put(f"/coach/seances/{seance_id}", {
            "titre": nouveau_titre,
            "type": "individuel",
            "description": "Modifiée",
            "capacite": 8,
            "duree_minutes": 40,
        })
        assert r.status_code == 302
        page = coach.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Séance mise à jour."
        assert nouveau_titre in page.text

        # Créneau de planning
        salle = f"QA-CoachSalle-{s}"
        date_creneau = (date.today() + timedelta(days=4)).isoformat()
        r = coach.post("/coach/planning", {
            "session_id": seance_id,
            "date_seance": date_creneau,
            "heure_debut": "10:00",
            "heure_fin": "11:00",
            "salle": salle,
        })
        assert r.status_code == 302
        assert "/coach/planning" in r.headers["Location"]
        page = coach.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Créneau ajouté au planning."
        m = re.search(r"/coach/planning/(\d+)/modifier", page.text)
        assert m, "Le créneau créé doit apparaître dans le planning du coach"
        planning_id = int(m.group(1))

        # Modification du créneau
        r = coach.put(f"/coach/planning/{planning_id}", {
            "session_id": seance_id,
            "date_seance": date_creneau,
            "heure_debut": "10:30",
            "heure_fin": "11:30",
            "salle": salle + "-B",
        })
        assert r.status_code == 302
        page = coach.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Créneau mis à jour."

        # Suppression du créneau puis de la séance
        r = coach.delete(f"/coach/planning/{planning_id}")
        assert r.status_code == 302
        page = coach.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Créneau supprimé du planning."

        r = coach.delete(f"/coach/seances/{seance_id}")
        assert r.status_code == 302
        page = coach.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Séance supprimée."
        assert nouveau_titre not in page.text

    def test_creneau_du_coach_heure_de_fin_invalide(self, coach):
        s = suffixe()
        r = coach.post("/coach/seances", {
            "titre": f"QA-CoachHeure-{s}",
            "type": "collectif",
            "capacite": 5,
            "duree_minutes": 30,
        })
        seance_id = int(parse_qs(urlparse(r.headers["Location"]).query)["session_id"][0])
        try:
            date_creneau = (date.today() + timedelta(days=4)).isoformat()
            coach.get(f"/coach/planning/jour/{date_creneau}?session_id={seance_id}")
            r = coach.post("/coach/planning", {
                "session_id": seance_id,
                "date_seance": date_creneau,
                "heure_debut": "12:00",
                "heure_fin": "11:00",
                "salle": f"QA-CoachInvalide-{s}",
            })
            assert r.status_code == 302
            page = coach.suivre(r)
            assert analyser_alertes(page.text)["erreurs"]
        finally:
            coach.delete(f"/coach/seances/{seance_id}")

    def test_coach_ne_peut_pas_gerer_la_seance_d_un_autre(self, admin, coach):
        tous = []
        for page_num in range(1, 9):
            html = admin.get("/admin/coaches", params={"page": page_num}).text
            ids = [int(x) for x in re.findall(r"/admin/coaches/(\d+)/edit", html)]
            tous.extend(i for i in ids if i not in tous)
        demo = id_coach_demo(admin)
        autres = [i for i in tous if i != demo]
        if not autres:
            pytest.skip("Aucun second coach disponible pour tester l'isolation")
        autre = autres[0]

        titre = f"QA-SeanceAutreCoach-{suffixe()}"
        seance_id = creer_seance_admin(admin, titre, coach_id=autre)
        try:
            r = coach.put(f"/coach/seances/{seance_id}", {
                "titre": "Piratage", "type": "collectif", "capacite": 5, "duree_minutes": 20,
            })
            assert r.status_code == 403
            assert coach.delete(f"/coach/seances/{seance_id}").status_code == 403
            assert titre in admin.get("/admin/sessions").text
        finally:
            # Suppression via la boucle paginée de l'admin
            identifiant = trouver_id_pagine(admin, "/admin/sessions", titre, "/admin/sessions", 3)
            if identifiant:
                admin.delete(f"/admin/sessions/{identifiant}")
