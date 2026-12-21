from .base import QueryService

SERVICE_ID = "proposal-query-service"
OPERATIONS = ("QueryProposals", "GetProposal", "GetProposalHistory")


class ProposalQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
