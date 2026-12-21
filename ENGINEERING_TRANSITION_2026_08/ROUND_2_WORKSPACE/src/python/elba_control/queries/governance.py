from .base import QueryService

SERVICE_ID = "governance-read-service"
OPERATIONS = ("QueryAuthorities", "GetCapabilityDecision", "QueryAssignments", "QueryDecisionLineage", "GetUnassignedDocket")


class GovernanceQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
