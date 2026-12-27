"""Niveau API — Tests de performance (temps de réponse des pages FitClub).

Les seuils sont volontairement larges pour un environnement local (Laragon,
`php artisan serve` mono-processus) : ils détectent surtout les régressions
majeures (requêtes N+1 bloquantes, pages anormalement lentes).
"""
import statistics
import time

import pytest

from utilities.readProperties import ReadConfig
from utilities.webClient import WebClient

SEUIL_PAGE_MS = 2000
SEUIL_MOYEN_MS = 1500


def mesurer(client, chemin, params=None):
    debut = time.perf_counter()
    r = client.get(chemin, params=params or {})
    duree = (time.perf_counter() - debut) * 1000
    return r, duree


@pytest.mark.performance
class TestPerformance:

    def test_temps_de_reponse_page_de_connexion(self, base_url):
        client = WebClient(base_url)
        r, duree = mesurer(client, "/login")
        assert r.status_code == 200
        assert duree < SEUIL_PAGE_MS, f"/login trop lent : {duree:.0f} ms"

    @pytest.mark.parametrize("chemin", [
        "/admin/specialties",
        "/admin/members",
        "/admin/coaches",
        "/admin/sessions",
        "/admin/plannings",
        "/admin/reservations",
    ])
    def test_temps_de_reponse_listes_admin(self, admin, chemin):
        r, duree = mesurer(admin, chemin)
        assert r.status_code == 200
        assert duree < SEUIL_PAGE_MS, f"{chemin} trop lent : {duree:.0f} ms"

    def test_temps_de_reponse_tableau_de_bord_admin(self, admin):
        r, duree = mesurer(admin, "/dashboard")
        assert r.status_code == 200
        assert duree < SEUIL_PAGE_MS, f"/dashboard trop lent : {duree:.0f} ms"

    def test_temps_de_reponse_planning_adherent(self, membre):
        r, duree = mesurer(membre, "/planning")
        assert r.status_code == 200
        assert duree < SEUIL_PAGE_MS, f"/planning trop lent : {duree:.0f} ms"

    def test_temps_de_reponse_abonnements_adherent(self, membre):
        r, duree = mesurer(membre, "/mon-espace/abonnements")
        assert r.status_code == 200
        assert duree < SEUIL_PAGE_MS, f"/mon-espace/abonnements trop lent : {duree:.0f} ms"

    def test_stabilite_sur_requetes_repetees(self, base_url):
        client = WebClient(base_url)
        assert client.authentifier(ReadConfig.getAdminEmail(), ReadConfig.getAdminPassword()).status_code == 302
        durees = []
        for _ in range(5):
            r, duree = mesurer(client, "/dashboard")
            assert r.status_code == 200
            durees.append(duree)
        moyenne = statistics.mean(durees)
        assert moyenne < SEUIL_MOYEN_MS, f"Temps moyen trop élevé : {moyenne:.0f} ms ({durees})"
