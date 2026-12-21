from .base import QueryService

SERVICE_ID = "hws-read-service"
OPERATIONS = ("GetExecutionAdmission", "ListRunPackages", "ListRuns", "GetRun", "GetTranche", "GetCheckpointLineage")


class HwsQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
