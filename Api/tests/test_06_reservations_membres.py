"""Niveau API — Réservation de séances par les adhérents.

Règles métier vérifiées : créneau futur uniquement, pas de doublon, capacité
respectée (valeur limite capacité = 1), annulation possible seulement de sa
propre réservation, une annulation libère la place.
"""
import re
from datetime import date, timedelta

import pytest

from tests.conftest import creer_planning_admin, creer_seance_admin
from utilities.webClient import analyser_alertes, suffixe


def preparer_creneau(admin, s, capacite=15, jours=5, heure="18:00", fin="19:00"):
    """Crée séance + créneau QA et retourne (seance_id, planning_id, titre, salle, date)."""
    titre = f"QA-Resa-{s}"
    salle = f"QA-ResaSalle-{s}"
    seance_id = creer_seance_admin(admin, titre, capacite=capacite, duree=60)
    jour = (date.today() + timedelta(days=jours)).isoformat()
    planning_id = creer_planning_admin(admin, seance_id, salle,
                                       date_seance=jour, debut=heure, fin=fin)
    return seance_id, planning_id, titre, salle, jour


@pytest.mark.partitions
class TestReservationsAdherent:

    def test_planning_membre_affiche_uniquement_les_creneaux_a_venir(self, admin, membre):
        s = suffixe()
        seance_id, _, titre, salle, _ = preparer_creneau(admin, s, jours=6)
        seance_passee = creer_seance_admin(admin, f"QA-ResaPassee-{s}")
        salle_passee = f"QA-SallePassee-{s}"
        try:
            creer_planning_admin(admin, seance_passee, salle_passee,
                                 date_seance=(date.today() - timedelta(days=2)).isoformat(),
                                 debut="08:00", fin="09:00")
            r = membre.get("/planning")
            assert r.status_code == 200
            assert "Planning des séances" in r.text
            assert titre in r.text
            assert salle in r.text
            assert salle_passee not in r.text
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")
            admin.delete(f"/admin/sessions/{seance_passee}")

    def test_reserver_puis_annuler_sa_reservation(self, admin, creer_membre):
        s = suffixe()
        adherent = creer_membre("QA Reservant")
        seance_id, planning_id, titre, _, jour = preparer_creneau(admin, s)
        try:
            assert titre in adherent.get("/planning").text
            r = adherent.post(f"/planning/{planning_id}/reserver")
            assert r.status_code == 302
            assert r.headers["Location"].endswith("/planning")
            page = adherent.suivre(r)
            alertes = analyser_alertes(page.text)
            assert alertes["succes"] and "Votre place est réservée" in alertes["succes"]
            assert titre in alertes["succes"]

            # La page planning affiche la réservation et le bouton d'annulation
            page = adherent.get("/planning")
            assert "Réservé" in page.text
            m = re.search(r"/mes-reservations/(\d+)", page.text)
            assert m, "La réservation doit apparaître dans « Mes réservations »"
            reservation_id = int(m.group(1))

            # Annulation
            r = adherent.delete(f"/mes-reservations/{reservation_id}")
            assert r.status_code == 302
            page = adherent.suivre(r)
            alertes = analyser_alertes(page.text)
            assert alertes["succes"] == "Réservation annulée."
            assert f"/mes-reservations/{reservation_id}" not in page.text
            # Le créneau est de nouveau réservable
            assert f"/planning/{planning_id}/reserver" in page.text
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    def test_double_reservation_refusee_sans_doublon(self, admin, creer_membre):
        s = suffixe()
        adherent = creer_membre("QA Doublon Resa")
        seance_id, planning_id, titre, _, _ = preparer_creneau(admin, s)
        try:
            assert adherent.post(f"/planning/{planning_id}/reserver").status_code == 302
            adherent.get("/planning")
            r = adherent.post(f"/planning/{planning_id}/reserver")
            assert r.status_code == 302
            page = adherent.suivre(r)
            alertes = analyser_alertes(page.text)
            assert alertes["succes"] == "Vous avez déjà réservé cette séance."

            ids = set(re.findall(r"/mes-reservations/(\d+)", page.text))
            assert len(ids) == 1, f"Une seule réservation attendue, trouvé : {ids}"
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    @pytest.mark.valeurs_limites
    def test_seance_complete_refuse_le_deuxieme_adherent(self, admin, creer_membre):
        s = suffixe()
        premier = creer_membre("QA Premier")
        second = creer_membre("QA Second")
        seance_id, planning_id, titre, _, _ = preparer_creneau(admin, s, capacite=1)
        try:
            assert premier.post(f"/planning/{planning_id}/reserver").status_code == 302

            second.get("/planning")
            r = second.post(f"/planning/{planning_id}/reserver")
            assert r.status_code == 302
            page = second.suivre(r)
            alertes = analyser_alertes(page.text)
            assert "Cette séance est complète." in alertes["erreurs"]
            # Le créneau est marqué complet pour le second adhérent
            assert "Complet" in page.text
            assert f"/planning/{planning_id}/reserver" not in page.text
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    def test_annulation_libere_la_place(self, admin, creer_membre):
        s = suffixe()
        premier = creer_membre("QA Libere Place")
        second = creer_membre("QA Suivant")
        seance_id, planning_id, titre, _, _ = preparer_creneau(admin, s, capacite=1)
        try:
            premier.post(f"/planning/{planning_id}/reserver")
            page = premier.get("/planning")
            m = re.search(r"/mes-reservations/(\d+)", page.text)
            assert m
            assert premier.delete(f"/mes-reservations/{m.group(1)}").status_code == 302

            second.get("/planning")
            r = second.post(f"/planning/{planning_id}/reserver")
            assert r.status_code == 302
            page = second.suivre(r)
            alertes = analyser_alertes(page.text)
            assert alertes["succes"] and "Votre place est réservée" in alertes["succes"]
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    def test_reservation_d_une_seance_passee_refusee(self, admin, creer_membre):
        s = suffixe()
        adherent = creer_membre("QA Passe")
        seance_id, planning_id, titre, _, _ = preparer_creneau(admin, s, jours=-1)
        try:
            adherent.get("/planning")
            r = adherent.post(f"/planning/{planning_id}/reserver")
            assert r.status_code == 302
            page = adherent.suivre(r)
            alertes = analyser_alertes(page.text)
            assert "Cette séance est déjà passée." in alertes["erreurs"]
            assert "/mes-reservations/" not in page.text
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")

    def test_membre_ne_peut_pas_annuler_la_reservation_d_un_autre(self, admin, creer_membre):
        s = suffixe()
        proprietaire = creer_membre("QA Proprietaire")
        intrus = creer_membre("QA Intrus")
        seance_id, planning_id, titre, _, _ = preparer_creneau(admin, s)
        try:
            assert proprietaire.post(f"/planning/{planning_id}/reserver").status_code == 302
            page = proprietaire.get("/planning")
            m = re.search(r"/mes-reservations/(\d+)", page.text)
            assert m
            reservation_id = m.group(1)

            r = intrus.delete(f"/mes-reservations/{reservation_id}")
            assert r.status_code == 403
            # La réservation du propriétaire est intacte
            assert f"/mes-reservations/{reservation_id}" in proprietaire.get("/planning").text
        finally:
            admin.delete(f"/admin/sessions/{seance_id}")
