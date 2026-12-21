from .base import QueryService

SERVICE_ID = "ehs-query-service"
OPERATIONS = (
    "QueryCharters", "QueryQuestions", "QueryActivityPlans", "QuerySources", "QueryAccessEvents",
    "QueryObservations", "QueryEvidenceItems", "QueryCitations", "QueryHypotheses", "QueryClaims",
    "QueryClaimEvidenceLinks", "QueryExplanations", "QueryCounterfactualComparisons", "QueryAgentRuns",
    "QueryReviewSubmissions", "QueryIndependenceAssessments", "QueryReviewAssignments", "QueryReviewReports",
    "QueryAdjudications", "QuerySyntheses", "QueryRevisions", "QueryProducts", "QueryRevisionImpacts",
    "QueryHarmRepresentations",
)


class EhsQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
