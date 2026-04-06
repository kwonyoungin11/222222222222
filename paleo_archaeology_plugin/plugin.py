from qgis.core import QgsApplication
from .provider import PaleoArchaeologyProvider


class PaleoArchaeologyPlugin:
    def __init__(self):
        self.provider = None

    def initProcessing(self):
        self.provider = PaleoArchaeologyProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):
        self.initProcessing()

    def unload(self):
        if self.provider:
            QgsApplication.processingRegistry().removeProvider(self.provider)
