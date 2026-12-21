from .base import QueryService

SERVICE_ID = "project-status-aggregator"
OPERATIONS = ("GetSnapshot", "RefreshSnapshot", "GetLaneEvidence")


class ProjectStatusQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
