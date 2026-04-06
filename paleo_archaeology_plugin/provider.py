from qgis.core import QgsProcessingProvider
from .algorithms.dem_preprocessing import DemPreprocessingAlgorithm
from .algorithms.hydro_analysis import HydroAnalysisAlgorithm


class PaleoArchaeologyProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        self.addAlgorithm(DemPreprocessingAlgorithm())
        self.addAlgorithm(HydroAnalysisAlgorithm())

    def id(self):
        return 'paleoarchaeology'

    def name(self):
        return '고지형분석'

    def longName(self):
        return '고지형분석 (Paleo-Archaeology Analysis)'

    def icon(self):
        return QgsProcessingProvider.icon(self)
