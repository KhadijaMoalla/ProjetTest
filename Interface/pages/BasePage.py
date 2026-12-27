import re

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class BasePage:
    """Briques communes à toutes les vues FitClub (Bootstrap / SB Admin 2, rendu Blade)."""

    def __init__(self, driver, base_url):
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.timeout = 15

    # ------------------------------------------------------------- navigation
    def ouvrir(self, chemin):
        self.driver.get(self.base_url + "/" + chemin.lstrip("/"))

    def attendre_url(self, fragment, timeout=None):
        WebDriverWait(self.driver, timeout or self.timeout).until(EC.url_contains(fragment))

    def url_actuelle(self):
        return self.driver.current_url

    def titre_onglet(self):
        return self.driver.title

    def attendre_visible(self, css, timeout=None):
        return WebDriverWait(self.driver, timeout or self.timeout).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, css)))

    def attendre_cliquable(self, by, valeur, timeout=None):
        return WebDriverWait(self.driver, timeout or self.timeout).until(
            EC.element_to_be_clickable((by, valeur)))

    def attendre_titre_page(self, texte, timeout=None):
        titre = self.attendre_visible("h1.h3", timeout)
        WebDriverWait(self.driver, timeout or self.timeout).until(
            lambda d: texte in titre.text)
        return titre.text.strip()

    def attendre_texte(self, texte, timeout=None):
        WebDriverWait(self.driver, timeout or self.timeout).until(
            lambda d: texte in d.find_element(By.TAG_NAME, "body").text)

    # ------------------------------------------------------------- messages
    @staticmethod
    def _nettoyer(texte):
        texte = re.sub(r"\s+", " ", texte or "").strip()
        # Le bouton de fermeture Bootstrap affiche « × » en fin d'alerte
        return texte.rstrip("×").strip()

    def flash_succes(self, timeout=None):
        element = self.attendre_visible(".alert-success", timeout)
        return self._nettoyer(element.text)

    def flash_erreur(self, timeout=None):
        element = self.attendre_visible(".alert-danger", timeout)
        return self._nettoyer(element.text)

    def erreurs_validation(self):
        """Liste des messages de l'alerte de validation serveur."""
        return [self._nettoyer(e.text) for e in
                self.driver.find_elements(By.CSS_SELECTOR, ".alert-danger li")
                if e.is_displayed()]

    def erreurs_inline(self):
        """Messages affichés sous les champs (.invalid-feedback)."""
        return [self._nettoyer(e.text) for e in
                self.driver.find_elements(By.CSS_SELECTOR, ".invalid-feedback")
                if e.is_displayed()]

    def a_erreur_inline(self):
        return len(self.erreurs_inline()) > 0

    def alerte_presente(self):
        return any(e.is_displayed() for e in
                   self.driver.find_elements(By.CSS_SELECTOR, ".alert-success, .alert-danger"))

    def capturer_alertes(self):
        """Références des alertes actuellement affichées (avant une action qui recharge la page)."""
        return self.driver.find_elements(
            By.CSS_SELECTOR, ".alert-success, .alert-danger, .alert-info")

    def attendre_staleness(self, elements, timeout=None):
        """Après un envoi de formulaire, attend que l'ancienne page soit remplacée."""
        if elements:
            WebDriverWait(self.driver, timeout or self.timeout).until(EC.staleness_of(elements[0]))

    # ------------------------------------------------------------- sidebar
    def liens_sidebar(self):
        liens = self.driver.find_elements(By.CSS_SELECTOR, "#accordionSidebar a.nav-link")
        return [self._nettoyer(l.text) for l in liens if l.is_displayed()]

    def cliquer_sidebar(self, libelle):
        xpath = ("//ul[@id='accordionSidebar']//a[.//span[normalize-space()="
                 f"'{libelle}']]")
        self.attendre_cliquable(By.XPATH, xpath).click()

    # ------------------------------------------------------------- tableaux
    def entetes_tableau(self):
        return [self._nettoyer(th.text) for th in
                self.driver.find_elements(By.CSS_SELECTOR, "table.table thead th")
                if th.is_displayed()]

    def lignes_tableau(self):
        return [r for r in self.driver.find_elements(By.CSS_SELECTOR, "table.table tbody tr")
                if r.is_displayed()]

    def texte_tableau(self):
        return "\n".join(r.text for r in self.lignes_tableau())

    def ligne_contenant(self, texte, timeout=None):
        def _trouver(driver):
            for ligne in driver.find_elements(By.CSS_SELECTOR, "table.table tbody tr"):
                if ligne.is_displayed() and texte in ligne.text:
                    return ligne
            return False

        return WebDriverWait(self.driver, timeout or self.timeout).until(_trouver)

    def attendre_absence_ligne(self, texte, timeout=None):
        WebDriverWait(self.driver, timeout or self.timeout).until(
            lambda d: all(texte not in r.text for r in
                          d.find_elements(By.CSS_SELECTOR, "table.table tbody tr")
                          if r.is_displayed()))

    def contient_texte_tableau(self, texte, timeout=None):
        try:
            self.ligne_contenant(texte, timeout)
            return True
        except TimeoutException:
            return False

    # ------------------------------------------------------------- dialogues
    def accepter_alerte(self, timeout=5):
        """Accepte le `confirm()` JavaScript d'un formulaire (suppression)."""
        try:
            alerte = WebDriverWait(self.driver, timeout).until(EC.alert_is_present())
            alerte.accept()
            return True
        except TimeoutException:
            return False
