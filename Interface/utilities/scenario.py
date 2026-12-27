import time
from contextlib import contextmanager


class Scenario:
    """Journalise chaque action d'un scénario UI avec son temps d'exécution."""

    def __init__(self, logger, nom):
        self.logger = logger
        self.nom = nom
        self.numero = 0
        self.actions = 0.0
        self.debut = time.perf_counter()
        self.logger.info(f"****** Scénario : {nom} ******")

    @contextmanager
    def etape(self, description):
        self.numero += 1
        numero = self.numero
        debut = time.perf_counter()
        try:
            yield
        finally:
            duree = time.perf_counter() - debut
            self.actions += duree
            self.logger.info(f"  étape {numero} : {description} - {duree:.3f} s")

    def terminer(self, message):
        total = time.perf_counter() - self.debut
        self.logger.info(
            f"  Durée des actions : {self.actions:.3f} s | durée totale du scénario : {total:.3f} s")
        self.logger.info(message)
