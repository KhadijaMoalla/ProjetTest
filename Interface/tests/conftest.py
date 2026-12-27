import glob
import os
import sys
import time
import urllib.request

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service as EdgeService

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pages.DashboardPage import DashboardPage  # noqa: E402
from pages.LoginPage import LoginPage  # noqa: E402
from utilities.newCustomLogger import LogGen  # noqa: E402
from utilities.preparation import AdminApi, nettoyer_donnees_qa  # noqa: E402
from utilities.readProperties import ReadConfig  # noqa: E402

ICI = os.path.dirname(os.path.abspath(__file__))
logger = LogGen.loggen()


def pytest_addoption(parser):
    parser.addoption("--browser", action="store", default=None,
                     help="chrome ou edge (défaut : valeur de config.ini)")
    parser.addoption("--headless", action="store_true", default=False,
                     help="exécution sans fenêtre")
    parser.addoption("--pause", action="store", type=float, default=0,
                     help="secondes d'attente à la fin de chaque cas de test")
    parser.addoption("--lent", action="store", type=float, default=0,
                     help="secondes d'attente avant chaque action Selenium")


# Commandes WebDriver ralenties par --lent (navigation, clic, saisie, effacement)
_COMMANDES_RALENTIES = {"get", "clickElement", "sendKeysToElement", "clearElement"}


def _ralentir(driver, secondes):
    execute_origine = driver.execute

    def execute_ralenti(commande, params=None):
        if commande in _COMMANDES_RALENTIES:
            time.sleep(secondes)
        return execute_origine(commande, params)

    driver.execute = execute_ralenti


def _edge_driver_en_cache():
    """msedgedriver déjà présent dans le cache de Selenium Manager (évite un téléchargement)."""
    modele = os.path.expanduser("~/.cache/selenium/msedgedriver/*/*/msedgedriver.exe")
    candidats = sorted(glob.glob(modele))
    return candidats[-1] if candidats else None


@pytest.fixture(scope="session", autouse=True)
def application_disponible():
    """Les tests sont ignorés (skipped) si FitClub ne répond pas ; nettoyage QA avant/après."""
    url = ReadConfig.getApplicationURL() + "/login"
    try:
        urllib.request.urlopen(url, timeout=5)
    except Exception as e:
        pytest.skip(f"Application FitClub injoignable ({url}) : {e}",
                    allow_module_level=False)
    nettoyer_donnees_qa()
    yield
    nettoyer_donnees_qa()


@pytest.fixture()
def setup(request):
    """Ouvre le navigateur (Edge ou Chrome), le ferme à la fin et capture un écran par test."""
    nom = (request.config.getoption("--browser") or ReadConfig.getBrowser()).lower()
    if nom == "edge":
        options = webdriver.EdgeOptions()
        if request.config.getoption("--headless"):
            options.add_argument("--headless=new")
        options.add_argument("--no-first-run")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-popup-blocking")
        chemin = _edge_driver_en_cache()
        driver = webdriver.Edge(service=EdgeService(executable_path=chemin) if chemin else None,
                                options=options)
    else:
        options = webdriver.ChromeOptions()
        if request.config.getoption("--headless"):
            options.add_argument("--headless=new")
        options.add_argument("--no-first-run")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-popup-blocking")
        driver = webdriver.Chrome(options=options)
    driver.set_window_size(1440, 900)
    driver.implicitly_wait(0)  # uniquement des attentes explicites
    if request.config.getoption("--lent") > 0:
        _ralentir(driver, request.config.getoption("--lent"))
    yield driver

    # Capture d'écran de chaque test (preuve pour le rapport d'exécution) : PASS ou FAIL
    rep = getattr(request.node, "rep_call", None)
    etat = "PASS" if rep is not None and rep.passed else "FAIL"
    dossier = os.path.join(ICI, "screenshots")
    os.makedirs(dossier, exist_ok=True)
    nom_fichier = request.node.name.replace("/", "_").replace("[", "_").replace("]", "")[:80]
    try:
        driver.save_screenshot(os.path.join(dossier, f"{nom_fichier}_{etat}.png"))
    except Exception:
        try:
            driver.switch_to.alert.accept()
            driver.save_screenshot(os.path.join(dossier, f"{nom_fichier}_{etat}.png"))
        except Exception:
            pass
    try:
        time.sleep(request.config.getoption("--pause"))
    finally:
        driver.quit()


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)


@pytest.fixture(scope="session")
def base_url():
    return ReadConfig.getApplicationURL()


@pytest.fixture()
def connexion(setup, base_url):
    """Retourne une fonction de connexion : remplit /login et attend le tableau de bord."""
    def _connecter(email=None, mot_de_passe=None):
        email = email or ReadConfig.getAdminEmail()
        mot_de_passe = mot_de_passe or ReadConfig.getAdminPassword()
        page = LoginPage(setup, base_url)
        page.ouvrir()
        page.se_connecter(email, mot_de_passe)
        logger.info("Connexion demandée pour %s", email)
        return DashboardPage(setup, base_url).attendre()

    return _connecter


@pytest.fixture(scope="session")
def admin_api(base_url, application_disponible):
    """Session HTTP admin (décor des tests UI : création de créneaux QA)."""
    return AdminApi(base_url).connecter_admin()


def capturer(driver, dossier, nom):
    """Capture manuelle utilisée par les scénarios longs (étapes intermédiaires)."""
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, nom if nom.endswith(".png") else nom + ".png")
    driver.save_screenshot(chemin)
    return chemin


def texte_page(driver):
    return driver.find_element(By.TAG_NAME, "body").text
