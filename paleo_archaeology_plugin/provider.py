from qgis.core import QgsProcessingProvider
from .algorithms.dem_preprocessing import DemPreprocessingAlgorithm
from .algorithms.external_data import ExternalDataAlgorithm
from .algorithms.terrain_analysis import TerrainAnalysisAlgorithm
from .algorithms.hydro_analysis import HydroAnalysisAlgorithm
from .algorithms.mcda_scoring import McdaScoringAlgorithm
from .algorithms.paleo_restoration import PaleoRestorationAlgorithm
from .algorithms.citation_matcher import CitationMatcherAlgorithm
from .algorithms.trench_layout import TrenchLayoutAlgorithm
from .algorithms.report_generator import ReportGeneratorAlgorithm
from .algorithms.project_exporter import ProjectExporterAlgorithm
from .algorithms.batch_runner import BatchRunnerAlgorithm
from .algorithms.report_generator import ReportGeneratorAlgorithm


class PaleoArchaeologyProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        self.addAlgorithm(DemPreprocessingAlgorithm())
        self.addAlgorithm(TerrainAnalysisAlgorithm())
        self.addAlgorithm(HydroAnalysisAlgorithm())
        self.addAlgorithm(PaleoRestorationAlgorithm())
        self.addAlgorithm(ExternalDataAlgorithm())
        self.addAlgorithm(McdaScoringAlgorithm())
        self.addAlgorithm(CitationMatcherAlgorithm())
        self.addAlgorithm(TrenchLayoutAlgorithm())
        self.addAlgorithm(ReportGeneratorAlgorithm())
        self.addAlgorithm(ProjectExporterAlgorithm())
        self.addAlgorithm(BatchRunnerAlgorithm())
        self.addAlgorithm(ReportGeneratorAlgorithm())

    def id(self):
        return 'paleoarchaeology'

    def name(self):
        return '고지형분석'

    def longName(self):
        return '고지형분석 (Paleo-Archaeology Analysis)'

    def icon(self):
        return QgsProcessingProvider.icon(self)
