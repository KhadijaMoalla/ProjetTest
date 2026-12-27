from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.webdriver.common.by import By

from pages.BasePage import BasePage


class CoachSeancesPage(BasePage):
    """Espace coach : liste « Mes séances », création et suppression d'une séance."""

    chemin = "/coach/seances"

    def attendre_liste(self, timeout=None):
        delai = timeout or self.timeout
        self.attendre_url(self.chemin, delai)
        self.attendre_titre_page("Mes séances", delai)
        self.attendre_visible("table.table", delai)
        return self

    def ouvrir(self):
        super().ouvrir(self.chemin)
        return self.attendre_liste()

    def cliquer_nouvelle(self):
        self.attendre_cliquable(
            By.XPATH,
            "//a[contains(@href,'/coach/seances/create') and contains(normalize-space(),'Nouvelle')]"
        ).click()
        self.attendre_url("/coach/seances/create")
        self.attendre_visible("#titre")

    def remplir_formulaire(self, titre, type_seance="Collectif", description=None,
                           capacite=8, duree=45):
        for selecteur, valeur in (("#titre", titre), ("#type", type_seance),
                                  ("#description", description or ""),
                                  ("#capacite", str(capacite)), ("#duree_minutes", str(duree))):
            champ = self.attendre_visible(selecteur)
            champ.clear()
            if valeur:
                champ.send_keys(valeur)

    def soumettre(self):
        self.driver.find_element(
            By.XPATH, "//form//button[@type='submit' and normalize-space()='Enregistrer']").click()

    def supprimer(self, marqueur):
        ligne = self.ligne_contenant(marqueur)
        bouton = ligne.find_element(By.CSS_SELECTOR, "button[title='Supprimer']")
        anciennes = self.capturer_alertes()
        try:
            bouton.click()
        except UnexpectedAlertPresentException:
            pass
        self.accepter_alerte()
        self.attendre_staleness(anciennes)
        self.attendre_liste()
        return self.flash_succes()
