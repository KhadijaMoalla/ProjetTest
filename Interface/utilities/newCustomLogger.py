import logging
import os

_ICI = os.path.dirname(os.path.abspath(__file__))


class LogGen:
    @staticmethod
    def loggen():
        dossier = os.path.normpath(os.path.join(_ICI, "..", "Logs"))
        os.makedirs(dossier, exist_ok=True)
        logger = logging.getLogger("selenium_tests")
        # Garde contre l'ajout répété d'un FileHandler (sinon chaque ligne est dupliquée)
        if not logger.handlers:
            fh = logging.FileHandler(os.path.join(dossier, "automation.log"), encoding="utf-8")
            fh.setFormatter(logging.Formatter("%(asctime)s: %(levelname)s: %(message)s",
                                              datefmt="%m/%d/%Y %I:%M:%S %p"))
            logger.addHandler(fh)
            logger.setLevel(logging.INFO)
        return logger
