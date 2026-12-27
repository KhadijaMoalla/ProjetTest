from pages.BasePage import BasePage


class _ListeAdminPage(BasePage):
    """Page générique d'une liste d'administration (tableau Bootstrap + pagination Laravel)."""

    chemin = ""
    titre_attendu = ""

    def attendre_liste(self, timeout=None):
        delai = timeout or self.timeout
        self.attendre_url(self.chemin, delai)
        self.attendre_titre_page(self.titre_attendu, delai)
        self.attendre_visible("table.table", delai)
        return self

    def ouvrir(self):
        super().ouvrir(self.chemin)
        return self.attendre_liste()

    def nombre_lignes(self):
        return len(self.lignes_tableau())


class MembersPage(_ListeAdminPage):
    chemin = "/admin/members"
    titre_attendu = "Adhérents"


class SessionsPage(_ListeAdminPage):
    chemin = "/admin/sessions"
    titre_attendu = "Séances"


class PlanningsPage(_ListeAdminPage):
    chemin = "/admin/plannings"
    titre_attendu = "Planning"
