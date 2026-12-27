"""Niveau API — Authentification FitClub (routes web à session).

Techniques : partitions d'équivalence (compte valide / invalide / inconnu) et
valeurs limites sur la longueur du mot de passe (7 refusé, 8 accepté).
"""
import pytest

from utilities.readProperties import ReadConfig
from utilities.webClient import (
    WebClient, analyser_alertes, analyser_erreurs_inline, suffixe,
)


@pytest.mark.partitions
class TestAuthentification:

    def test_page_de_connexion_accessible(self, anonyme):
        r = anonyme.get("/login")
        assert r.status_code == 200
        assert "Connexion" in r.text
        assert 'name="email"' in r.text and 'name="password"' in r.text

    def test_page_d_inscription_accessible(self, anonyme):
        r = anonyme.get("/register")
        assert r.status_code == 200
        assert "Créer un compte adhérent" in r.text
        assert 'name="password_confirmation"' in r.text

    def test_inscription_valide_cree_un_adherent_et_connecte(self, base_url):
        client = WebClient(base_url)
        email = f"qa.api.{suffixe()}@fitclub.test"

        r = client.inscrire("QA Nouveau Membre", email, "Passe1234")
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/dashboard")

        page = client.get("/dashboard")
        assert page.status_code == 200
        assert "Espace adhérent" in page.text
        assert "QA Nouveau Membre" in page.text

        # Profil adhérent créé automatiquement (page abonnements accessible)
        assert client.get("/mon-espace/abonnements").status_code == 200

    def test_deconnexion_redirige_vers_l_accueil_et_invalide_la_session(self, base_url):
        client = WebClient(base_url)
        email = f"qa.api.{suffixe()}@fitclub.test"
        assert client.inscrire("QA Deconnexion", email, "Passe1234").status_code == 302

        r = client.deconnexion()
        assert r.status_code == 302
        assert r.headers["Location"].rstrip("/").endswith(":8000") or r.headers["Location"].endswith("/")

        accueil = client.suivre(r)
        assert accueil.status_code == 200
        assert "FitClub" in accueil.text

        # La session est bien terminée : le tableau de bord renvoie vers /login
        r2 = client.get("/dashboard")
        assert r2.status_code == 302
        assert r2.headers["Location"].endswith("/login")

    def test_connexion_admin_redirige_vers_l_espace_administration(self, base_url):
        client = WebClient(base_url)
        r = client.authentifier(ReadConfig.getAdminEmail(), ReadConfig.getAdminPassword())
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/dashboard")

        page = client.suivre(r)
        assert page.status_code == 200
        assert "Espace administration" in page.text
        alertes = analyser_alertes(page.text)
        assert alertes["succes"] == "Connexion réussie."

    def test_connexion_coach_redirige_vers_l_espace_coach(self, base_url):
        client = WebClient(base_url)
        r = client.authentifier(ReadConfig.getCoachEmail(), ReadConfig.getCoachPassword())
        assert r.status_code == 302
        page = client.suivre(r)
        assert page.status_code == 200
        assert "Espace coach" in page.text

    def test_connexion_membre_redirige_vers_l_espace_adherent(self, base_url):
        client = WebClient(base_url)
        r = client.authentifier(ReadConfig.getMemberEmail(), ReadConfig.getMemberPassword())
        assert r.status_code == 302
        page = client.suivre(r)
        assert page.status_code == 200
        assert "Espace adhérent" in page.text

    def test_connexion_mauvais_mot_de_passe_refusee(self, anonyme):
        r = anonyme.authentifier(ReadConfig.getAdminEmail(), "MauvaisMotDePasse1")
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/login")

        page = anonyme.suivre(r)
        erreurs = analyser_erreurs_inline(page.text)
        assert "Identifiants invalides." in erreurs
        # Toujours pas connecté
        assert anonyme.get("/dashboard").status_code == 302

    def test_connexion_email_inconnu_meme_message(self, anonyme):
        r = anonyme.authentifier("inconnu.qa@fitclub.test", "Admin12345*")
        assert r.status_code == 302
        page = anonyme.suivre(r)
        assert "Identifiants invalides." in analyser_erreurs_inline(page.text)
        assert anonyme.get("/dashboard").status_code == 302

    def test_connexion_email_invalide_refusee(self, anonyme):
        r = anonyme.authentifier("pas-un-email", "Admin12345*")
        assert r.status_code == 302
        page = anonyme.suivre(r)
        erreurs = analyser_erreurs_inline(page.text)
        assert erreurs, "Un message de validation doit être affiché pour un e-mail invalide"
        assert anonyme.get("/dashboard").status_code == 302

    def test_inscription_echoue_si_email_deja_utilise(self, anonyme):
        anonyme.get("/register")
        r = anonyme.inscrire("QA Doublon", ReadConfig.getAdminEmail(), "Passe1234")
        assert r.status_code == 302
        page = anonyme.suivre(r)
        erreurs = " ".join(analyser_erreurs_inline(page.text)).lower()
        assert "already been taken" in erreurs
        assert anonyme.get("/dashboard").status_code == 302

    def test_inscription_exige_les_champs_obligatoires(self, anonyme):
        anonyme.get("/register")
        r = anonyme.post("/register", {
            "name": "", "email": "", "password": "", "password_confirmation": "",
        })
        assert r.status_code == 302
        page = anonyme.suivre(r)
        erreurs = analyser_erreurs_inline(page.text)
        assert len(erreurs) >= 3, f"Erreurs attendues sur nom, e-mail et mot de passe : {erreurs}"

    def test_inscription_refuse_confirmation_differente(self, anonyme):
        anonyme.get("/register")
        email = f"qa.api.{suffixe()}@fitclub.test"
        r = anonyme.inscrire("QA Confirmation", email, "Passe1234", "Autre1234")
        assert r.status_code == 302
        page = anonyme.suivre(r)
        erreurs = " ".join(analyser_erreurs_inline(page.text)).lower()
        assert "confirmation" in erreurs
        assert anonyme.get("/dashboard").status_code == 302

    @pytest.mark.valeurs_limites
    def test_inscription_longueur_minimale_du_mot_de_passe(self, base_url):
        # Valeur limite basse refusée : 7 caractères
        court = WebClient(base_url)
        email_court = f"qa.api.{suffixe()}@fitclub.test"
        r = court.inscrire("QA Court", email_court, "Passe12")
        assert r.status_code == 302
        page = court.suivre(r)
        erreurs = " ".join(analyser_erreurs_inline(page.text)).lower()
        assert "password" in erreurs
        assert court.get("/dashboard").status_code == 302

        # Valeur limite acceptée : 8 caractères
        limite = WebClient(base_url)
        email_limite = f"qa.api.{suffixe()}@fitclub.test"
        r2 = limite.inscrire("QA Limite", email_limite, "Passe123")
        assert r2.status_code == 302
        assert r2.headers["Location"].endswith("/dashboard")
        assert limite.get("/dashboard").status_code == 200

    def test_invite_redirige_vers_login_sur_dashboard(self, anonyme):
        r = anonyme.get("/dashboard")
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/login")
