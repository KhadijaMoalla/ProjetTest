import configparser
import os

_ICI = os.path.dirname(os.path.abspath(__file__))
config = configparser.RawConfigParser()
config.read(os.path.join(_ICI, "..", "Configurations", "config.ini"), encoding="utf-8")


class ReadConfig:
    """Lecture de Configurations/config.ini (chemins absolus : fonctionne depuis n'importe quel dossier)."""

    @staticmethod
    def getApplicationURL():
        return config.get("common info", "baseURL").rstrip("/")

    @staticmethod
    def getAdminEmail():
        return config.get("common info", "adminEmail")

    @staticmethod
    def getAdminPassword():
        return config.get("common info", "adminPassword")

    @staticmethod
    def getCoachEmail():
        return config.get("common info", "coachEmail")

    @staticmethod
    def getCoachPassword():
        return config.get("common info", "coachPassword")

    @staticmethod
    def getMemberEmail():
        return config.get("common info", "memberEmail")

    @staticmethod
    def getMemberPassword():
        return config.get("common info", "memberPassword")

    @staticmethod
    def getBrowser():
        return config.get("common info", "browser", fallback="edge")

    @staticmethod
    def getAttente():
        return config.getfloat("common info", "attente", fallback=0)

    @staticmethod
    def getPhpPath():
        return config.get("common info", "phpPath")

    @staticmethod
    def getDbHost():
        return config.get("common info", "dbHost")

    @staticmethod
    def getDbName():
        return config.get("common info", "dbName")

    @staticmethod
    def getDbUser():
        return config.get("common info", "dbUser")

    @staticmethod
    def getDbPassword():
        return config.get("common info", "dbPassword", fallback="")
