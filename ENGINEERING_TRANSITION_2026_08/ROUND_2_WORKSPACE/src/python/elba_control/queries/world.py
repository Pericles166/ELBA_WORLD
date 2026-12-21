from .base import QueryService

SERVICE_ID = "world-read-service"
OPERATIONS = ("GetWorld", "QueryRegions", "QueryCoverage", "GetResolutionHistory", "GetResidualBoundary")


class WorldQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
