from qgis.core import QgsProcessingProvider
from .algorithms.dem_preprocessing import DemPreprocessingAlgorithm
from .algorithms.external_data import ExternalDataAlgorithm
from .algorithms.terrain_analysis import TerrainAnalysisAlgorithm
from .algorithms.hydro_analysis import HydroAnalysisAlgorithm
from .algorithms.paleo_restoration import PaleoRestorationAlgorithm


class PaleoArchaeologyProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        self.addAlgorithm(DemPreprocessingAlgorithm())
        self.addAlgorithm(TerrainAnalysisAlgorithm())
        self.addAlgorithm(HydroAnalysisAlgorithm())
        self.addAlgorithm(PaleoRestorationAlgorithm())
        self.addAlgorithm(ExternalDataAlgorithm())

    def id(self):
        return 'paleoarchaeology'

    def name(self):
        return '고지형분석'

    def longName(self):
        return '고지형분석 (Paleo-Archaeology Analysis)'

    def icon(self):
        return QgsProcessingProvider.icon(self)
