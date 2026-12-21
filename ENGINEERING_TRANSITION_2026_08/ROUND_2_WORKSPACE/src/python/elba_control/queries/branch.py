from .base import QueryService

SERVICE_ID = "branch-read-service"
OPERATIONS = ("ListBranches", "GetBranch", "CompareBranches", "GetUncertainty")


class BranchQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
