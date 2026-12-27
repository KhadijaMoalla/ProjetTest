from urllib.parse import urlparse

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.BasePage import BasePage


class DashboardPage(BasePage):
    """Tableau de bord connecté (hero selon le rôle + topbar + modal de déconnexion)."""

    def attendre(self, timeout=None):
        delai = timeout or self.timeout
        self.attendre_url("/dashboard", delai)
        self.attendre_visible("h1.h3", delai)
        self.attendre_visible(".fc-hero-badge", delai)
        return self

    def badge_espace(self):
        # textContent conserve la casse du template (le CSS .fc-hero-badge est en majuscules)
        element = self.attendre_visible(".fc-hero-badge")
        return self._nettoyer(
            self.driver.execute_script("return arguments[0].textContent;", element))

    def nom_utilisateur(self):
        element = self.attendre_visible("#userDropdown .text-gray-600")
        return self.driver.execute_script(
            "return arguments[0].childNodes[0].textContent.trim();", element)

    def role_utilisateur(self):
        return self._nettoyer(self.attendre_visible("#userDropdown .badge").text).lower()

    def texte_topbar(self):
        return self._nettoyer(self.attendre_visible("#userDropdown").text)

    def ouvrir_menu_utilisateur(self):
        self.attendre_cliquable(By.ID, "userDropdown").click()
        return self.attendre_visible('a.dropdown-item[data-target="#logoutModal"]')

    def confirmer_deconnexion(self, timeout=None):
        delai = timeout or self.timeout
        bouton = WebDriverWait(self.driver, delai).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#logoutModal button[type='submit']")))
        bouton.click()
        WebDriverWait(self.driver, delai).until(
            lambda d: urlparse(d.current_url).path in ("", "/"))
        return self

    def se_deconnecter(self, timeout=None):
        self.ouvrir_menu_utilisateur().click()
        return self.confirmer_deconnexion(timeout)
