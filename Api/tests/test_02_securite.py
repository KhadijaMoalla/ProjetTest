"""Niveau API — Sécurité applicative FitClub.

Contrôle d'accès par rôle (middleware `auth` + `role`), protection CSRF (419),
redirections des invités, échappement XSS des données saisies.
"""
import pytest

from utilities.webClient import WebClient, suffixe

ROUTES_ADMIN = [
    "/admin/specialties",
    "/admin/subscriptions",
    "/admin/coaches",
    "/admin/members",
    "/admin/member-subscriptions",
    "/admin/payments",
    "/admin/sessions",
    "/admin/plannings",
    "/admin/reservations",
    "/admin/emails",
]

ROUTES_COACH = ["/coach/seances", "/coach/planning"]

ROUTES_MEMBER = [
    "/mon-espace/abonnements",
    "/mon-espace/planning",
    "/mon-espace/paiements",
    "/mon-espace/paiements/nouveau",
]

ROUTES_PROTEGEES = ["/dashboard", "/profil"] + ROUTES_ADMIN + ROUTES_COACH + ROUTES_MEMBER + ["/planning"]


@pytest.mark.securite
class TestSecurite:

    @pytest.mark.parametrize("uri", ROUTES_PROTEGEES)
    def test_invite_redirige_vers_login(self, anonyme, uri):
        r = anonyme.get(uri)
        assert r.status_code == 302, f"{uri} devrait rediriger un invité"
        assert r.headers["Location"].endswith("/login")

    def test_post_sans_jeton_csrf_refuse_419(self, anonyme):
        anonyme.get("/login")
        r = anonyme.post("/login", {
            "email": "admin@fitclub.test", "password": "Admin12345*",
        }, token=False)
        assert r.status_code == 419

    def test_creation_admin_sans_jeton_csrf_refusee_et_sans_effet(self, admin):
        nom = f"QA-CSRF-{suffixe()}"
        r = admin.post("/admin/specialties", {"nom": nom, "description": "Sans jeton"}, token=False)
        assert r.status_code == 419
        assert nom not in admin.get("/admin/specialties").text

    @pytest.mark.parametrize("uri", ROUTES_ADMIN)
    def test_membre_interdit_sur_admin(self, membre, uri):
        r = membre.get(uri)
        assert r.status_code == 403
        assert "Accès non autorisé." in r.text

    @pytest.mark.parametrize("uri", ROUTES_ADMIN)
    def test_coach_interdit_sur_admin(self, coach, uri):
        r = coach.get(uri)
        assert r.status_code == 403
        assert "Accès non autorisé." in r.text

    @pytest.mark.parametrize("uri", ROUTES_COACH)
    def test_membre_interdit_sur_espace_coach(self, membre, uri):
        assert membre.get(uri).status_code == 403

    @pytest.mark.parametrize("uri", ROUTES_MEMBER + ["/planning"])
    def test_coach_interdit_sur_espace_membre(self, coach, uri):
        assert coach.get(uri).status_code == 403

    def test_admin_interdit_sur_espaces_coach_et_membre(self, admin):
        assert admin.get("/coach/seances").status_code == 403
        assert admin.get("/coach/planning").status_code == 403
        assert admin.get("/planning").status_code == 403
        assert admin.get("/mon-espace/abonnements").status_code == 403

    def test_admin_autorise_sur_toutes_les_pages_admin(self, admin):
        for uri in ROUTES_ADMIN:
            assert admin.get(uri).status_code == 200, f"Admin devrait accéder à {uri}"

    def test_coach_autorise_sur_son_espace(self, coach):
        assert coach.get("/coach/seances").status_code == 200
        assert coach.get("/coach/planning").status_code == 200

    def test_membre_autorise_sur_son_espace(self, membre):
        for uri in ROUTES_MEMBER + ["/planning", "/profil"]:
            assert membre.get(uri).status_code == 200, f"Membre devrait accéder à {uri}"
        assert membre.get("/coach/seances").status_code == 403
        assert membre.get("/admin/specialties").status_code == 403

    def test_deconnexion_sans_etre_connecte_redirige_vers_login(self, anonyme):
        r = anonyme.post("/logout")
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/login")

    def test_nom_avec_balise_script_echappe_dans_le_tableau_de_bord(self, base_url):
        client = WebClient(base_url)
        email = f"qa.api.{suffixe()}@fitclub.test"
        charge = "<script>alert('xss')</script>"
        r = client.inscrire(charge, email, "Passe1234")
        assert r.status_code == 302

        page = client.get("/dashboard")
        assert page.status_code == 200
        assert "<script>alert('xss')</script>" not in page.text
        assert "&lt;script&gt;" in page.text
