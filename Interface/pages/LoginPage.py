from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from pages.BasePage import BasePage


class LoginPage(BasePage):
    """Page Object de la vue /login (layout invité)."""

    email_css = "input[name='email']"
    password_css = "input[name='password']"
    submit_css = "form.user button[type='submit']"
    feedback_css = ".invalid-feedback"

    def ouvrir(self):
        super().ouvrir("/login")
        self.attendre_visible(self.email_css)
        WebDriverWait(self.driver, self.timeout).until(
            lambda d: "Connexion" in d.find_element(By.CSS_SELECTOR, "h1.h4").text)

    def titre_onglet(self):
        return self.driver.title

    def titre_entete(self):
        return self._nettoyer(self.attendre_visible("h1.h4").text)

    def cliquer_inscription(self):
        self.attendre_cliquable(
            By.XPATH, "//a[contains(normalize-space(),\"Créer un compte\")]"
        ).click()
        self.attendre_url("/register")
        self.attendre_visible("input[name='name']")

    def titre_inscription(self):
        return self._nettoyer(self.attendre_visible("h1.h4").text)

    def saisir_email(self, email):
        champ = self.attendre_visible(self.email_css)
        champ.clear()
        champ.send_keys(email or "")

    def saisir_mot_de_passe(self, mot_de_passe):
        champ = self.driver.find_element(By.CSS_SELECTOR, self.password_css)
        champ.clear()
        champ.send_keys(mot_de_passe or "")

    def cliquer_se_connecter(self):
        self.driver.find_element(By.CSS_SELECTOR, self.submit_css).click()

    def se_connecter(self, email, mot_de_passe):
        self.saisir_email(email)
        self.saisir_mot_de_passe(mot_de_passe)
        self.cliquer_se_connecter()

    def message_erreur(self, timeout=8):
        return self._nettoyer(self.attendre_visible(self.feedback_css, timeout).text)

    def champ_est_requis(self, css):
        return self.driver.find_element(By.CSS_SELECTOR, css).get_attribute("required") is not None

    def validation_email(self):
        """Message de validation HTML5 natif du champ e-mail (vide si valide)."""
        return self.driver.find_element(By.CSS_SELECTOR, self.email_css).get_attribute("validationMessage")

    def valeur_email(self):
        return self.driver.find_element(By.CSS_SELECTOR, self.email_css).get_attribute("value")

    def a_lien_inscription(self):
        return any("Créer un compte" in a.text or "inscrire" in a.text
                   for a in self.driver.find_elements(By.TAG_NAME, "a"))
