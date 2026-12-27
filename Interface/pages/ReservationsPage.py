from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.BasePage import BasePage


class ReservationsPage(BasePage):
    """Espace adhérent : planning des séances à venir et réservations personnelles."""

    chemin = "/planning"
    xpath_items_reservations = (
        "//div[contains(@class,'card')]"
        "[.//h6[contains(normalize-space(),'Mes réservations')]]"
        "//li[contains(@class,'list-group-item')]"
    )

    def attendre(self, timeout=None):
        delai = timeout or self.timeout
        self.attendre_url(self.chemin, delai)
        self.attendre_titre_page("Réserver une séance", delai)
        self.attendre_visible("table.table", delai)
        return self

    def ouvrir(self):
        super().ouvrir(self.chemin)
        return self.attendre()

    def ligne_creneau(self, marqueur, timeout=None):
        return self.ligne_contenant(marqueur, timeout)

    def reserver(self, marqueur):
        ligne = self.ligne_creneau(marqueur)
        anciennes = self.capturer_alertes()
        ligne.find_element(
            By.XPATH, ".//button[normalize-space()='Réserver']").click()
        self.attendre_staleness(anciennes)
        return self.flash_succes()

    def annuler(self, marqueur, timeout=None):
        def _item(driver):
            for li in driver.find_elements(By.XPATH, self.xpath_items_reservations):
                if li.is_displayed() and marqueur in li.text:
                    return li
            return False

        item = WebDriverWait(self.driver, timeout or self.timeout).until(_item)
        bouton = item.find_element(By.XPATH, ".//button[normalize-space()='Annuler']")
        anciennes = self.capturer_alertes()
        try:
            bouton.click()
        except UnexpectedAlertPresentException:
            pass
        self.accepter_alerte()
        self.attendre_staleness(anciennes)
        return self.flash_succes()

    def item_reservation(self, marqueur, timeout=None):
        def _item(driver):
            for li in driver.find_elements(By.XPATH, self.xpath_items_reservations):
                if li.is_displayed() and marqueur in li.text:
                    return li
            return False

        return WebDriverWait(self.driver, timeout or self.timeout).until(_item)

    def a_reservation(self, marqueur):
        return any(marqueur in li.text for li in
                   self.driver.find_elements(By.XPATH, self.xpath_items_reservations)
                   if li.is_displayed())

    def statut_creneau(self, marqueur):
        return self.ligne_contenant(marqueur).text
