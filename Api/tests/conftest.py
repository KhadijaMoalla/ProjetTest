import os
import re
import subprocess
import sys
import time
from datetime import date, timedelta

import pytest
import requests

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utilities.customLogger import LogGen  # noqa: E402
from utilities.readProperties import ReadConfig  # noqa: E402
from utilities.webClient import WebClient, suffixe, trouver_id  # noqa: E402

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, ".."))
logger = LogGen.loggen(os.path.join(RACINE, "Logs", "api_tests.log"))


def pytest_addoption(parser):
    parser.addoption("--pause", action="store", type=float, default=0,
                     help="secondes d'attente à la fin de chaque cas de test")


def pytest_configure(config):
    config.addinivalue_line("markers", "securite: tests de securite applicative")
    config.addinivalue_line("markers", "performance: tests de performance")
    config.addinivalue_line("markers", "valeurs_limites: analyse des valeurs limites")
    config.addinivalue_line("markers", "partitions: partitions d'equivalence")


def _nettoyer():
    script = os.path.join(RACINE, "utilities", "cleanup.php")
    resultat = subprocess.run(
        [ReadConfig.getPhpPath(), script, ReadConfig.getDbHost(), ReadConfig.getDbName(),
         ReadConfig.getDbUser(), ReadConfig.getDbPassword()],
        capture_output=True, text=True, timeout=60)
    if resultat.returncode != 0:
        logger.warning("Nettoyage QA en echec : %s", resultat.stderr.strip())
    else:
        logger.info("Nettoyage QA : %s", resultat.stdout.strip())


@pytest.fixture(autouse=True)
def pause_apres_test(request):
    yield
    time.sleep(request.config.getoption("--pause"))


@pytest.fixture(scope="session", autouse=True)
def environnement():
    """Vérifie que FitClub répond et nettoie les résidus QA avant/après la campagne."""
    url = ReadConfig.getApplicationURL()
    try:
        r = requests.get(url + "/login", timeout=5)
    except requests.RequestException:
        pytest.skip("Application FitClub non joignable sur " + url
                    + " : démarrer MySQL puis `php artisan serve` dans C:/laragon/www/fitclub")
    if r.status_code >= 500:
        pytest.skip(f"FitClub joignable mais erreur {r.status_code} (base MySQL arrêtée ?)")

    _nettoyer()
    yield
    _nettoyer()


@pytest.fixture(scope="session")
def base_url():
    return ReadConfig.getApplicationURL()


@pytest.fixture()
def anonyme(base_url):
    return WebClient(base_url, logger=logger)


def _connecter(base_url, email, mot_de_passe):
    client = WebClient(base_url, logger=logger)
    r = client.authentifier(email, mot_de_passe)
    assert r.status_code == 302, f"Connexion impossible pour {email} : {r.status_code}"
    assert r.headers.get("Location", "").endswith("/dashboard"), \
        f"Redirection inattendue après connexion : {r.headers.get('Location')}"
    return client


@pytest.fixture(scope="session")
def admin(base_url):
    return _connecter(base_url, ReadConfig.getAdminEmail(), ReadConfig.getAdminPassword())


@pytest.fixture(scope="session")
def coach(base_url):
    return _connecter(base_url, ReadConfig.getCoachEmail(), ReadConfig.getCoachPassword())


@pytest.fixture(scope="session")
def membre(base_url):
    return _connecter(base_url, ReadConfig.getMemberEmail(), ReadConfig.getMemberPassword())


@pytest.fixture()
def creer_membre(base_url):
    """Fabrique un adhérent QA (compte + profil) et retourne un client connecté.

    Les comptes sont créés avec le préfixe `qa.` et supprimés par cleanup.php.
    """
    def _creer(nom="QA Adherent"):
        s = suffixe()
        email = f"qa.api.{s}@fitclub.test"
        client = WebClient(base_url, logger=logger)
        r = client.inscrire(nom, email, "Passe1234")
        assert r.status_code == 302 and r.headers.get("Location", "").endswith("/dashboard"), \
            f"Inscription QA impossible : {r.status_code} {r.headers.get('Location')}"
        client.email = email
        client.suffixe = s
        return client

    return _creer


def trouver_id_pagine(client, chemin, marqueur, chemin_action, max_pages=8):
    """Parcourt les pages d'une liste admin pour retrouver la ligne `marqueur`."""
    for page in range(1, max_pages + 1):
        html = client.get(chemin, params={"page": page}).text
        identifiant = trouver_id(html, marqueur, chemin_action)
        if identifiant is not None:
            return identifiant
    return None


def id_coach_demo(admin):
    """Identifiant du coach de démonstration (coach@fitclub.test) via l'admin."""
    identifiant = trouver_id_pagine(admin, "/admin/coaches", "coach@fitclub.test",
                                    "/admin/coaches")
    assert identifiant, "Coach de démonstration introuvable"
    return identifiant


def creer_seance_admin(admin, titre, coach_id=None, capacite=15, duree=60):
    """Crée une séance QA via l'admin et retourne son id."""
    r = admin.post("/admin/sessions", {
        "coach_id": coach_id if coach_id is not None else id_coach_demo(admin),
        "titre": titre,
        "type": "collectif",
        "description": "Séance de test QA",
        "capacite": capacite,
        "duree_minutes": duree,
    })
    assert r.status_code == 302, f"Création séance QA impossible : {r.status_code}"
    identifiant = trouver_id_pagine(admin, "/admin/sessions", titre, "/admin/sessions", max_pages=3)
    assert identifiant, f"Séance {titre} introuvable dans la liste admin"
    return identifiant


def creer_planning_admin(admin, session_id, salle, date_seance=None, debut="18:00", fin="19:00"):
    """Crée un créneau QA via l'admin et retourne son id."""
    if date_seance is None:
        date_seance = (date.today() + timedelta(days=5)).isoformat()
    r = admin.post("/admin/plannings", {
        "session_id": session_id,
        "date_seance": date_seance,
        "heure_debut": debut,
        "heure_fin": fin,
        "salle": salle,
    })
    assert r.status_code == 302, f"Création planning QA impossible : {r.status_code}"
    identifiant = trouver_id_pagine(admin, "/admin/plannings", salle, "/admin/plannings")
    assert identifiant, f"Planning {salle} introuvable dans la liste admin"
    return identifiant
