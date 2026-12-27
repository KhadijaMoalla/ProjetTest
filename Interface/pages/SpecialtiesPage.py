
from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.webdriver.common.by import By

from pages.BasePage import BasePage


class SpecialtiesPage(BasePage):
    """Gestion admin des spécialités (liste, création, modification, suppression)."""

    chemin = "/admin/specialties"

    def attendre_liste(self, timeout=None):
        delai = timeout or self.timeout
        self.attendre_url(self.chemin, delai)
        self.attendre_titre_page("Spécialités", delai)
        self.attendre_visible("table.table", delai)
        return self

    def ouvrir(self):
        super().ouvrir(self.chemin)
        return self.attendre_liste()

    def cliquer_nouvelle(self):
        self.attendre_cliquable(
            By.XPATH,
            "//a[contains(@href,'/admin/specialties/create') "
            "and contains(normalize-space(),'Nouvelle')]"
        ).click()

        self.attendre_url("/admin/specialties/create")
        self.attendre_visible("#nom")

    def remplir_formulaire(self, nom, description=None):
        champ_nom = self.attendre_visible("#nom")
        champ_nom.clear()

        if nom:
            champ_nom.send_keys(str(nom))

        champ_description = self.attendre_visible("#description")
        champ_description.clear()

        if description is not None:
            champ_description.send_keys(str(description))

    def soumettre(self):
        bouton = self.attendre_cliquable(
            By.XPATH,
            "//form//button[@type='submit' "
            "and normalize-space()='Enregistrer']"
        )
        bouton.click()

    def creer(self, nom, description=None):
        self.cliquer_nouvelle()
        self.remplir_formulaire(nom, description)

        anciennes = self.capturer_alertes()
        self.soumettre()

        self.attendre_staleness(anciennes)
        self.attendre_liste()

        return self.flash_succes()

    def modifier(self, marqueur, nouveau_nom, nouvelle_description=None):
        ligne = self.ligne_contenant(marqueur)

        ligne.find_element(
            By.CSS_SELECTOR,
            "a[title='Modifier']"
        ).click()

        self.attendre_url("/edit")
        self.attendre_visible("#nom")

        self.remplir_formulaire(
            nouveau_nom,
            nouvelle_description
        )

        anciennes = self.capturer_alertes()
        self.soumettre()

        self.attendre_staleness(anciennes)
        self.attendre_liste()

        return self.flash_succes()

    def supprimer(self, marqueur):
        locator = (
            By.XPATH,
            f"//table//tr[.//*[contains(normalize-space(), '{marqueur}')]]"
            "//button[@title='Supprimer']"
        )

        # Rechercher le bouton à nouveau pour éviter un élément obsolète.
        bouton = self.attendre_cliquable(*locator)
        anciennes = self.capturer_alertes()

        try:
            bouton.click()
        except UnexpectedAlertPresentException:
            pass

        self.accepter_alerte()
        self.attendre_staleness(anciennes)
        self.attendre_liste()

        return self.flash_succes()

    def ouvrir_formulaire_creation(self):
        self.ouvrir()
        self.cliquer_nouvelle()

    def message_erreur_inline(self, timeout=None):
        return self._nettoyer(
            self.attendre_visible(".invalid-feedback", timeout).text
        )
