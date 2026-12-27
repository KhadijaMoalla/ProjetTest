import logging
import os


class LogGen:
    @staticmethod
    def loggen(chemin=None):
        if chemin is None:
            chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Logs", "api_tests.log")
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        logger = logging.getLogger("api_tests")
        if not logger.handlers:
            handler = logging.FileHandler(chemin, encoding="utf-8")
            handler.setFormatter(logging.Formatter(
                "%(asctime)s: %(levelname)s: %(message)s", datefmt="%m/%d/%Y %I:%M:%S %p"))
            logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        return logger
