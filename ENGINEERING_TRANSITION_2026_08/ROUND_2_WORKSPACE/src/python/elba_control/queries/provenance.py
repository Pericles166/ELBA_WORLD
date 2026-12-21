from .base import QueryService

SERVICE_ID = "provenance-graph-service"
OPERATIONS = ("GetArtifact", "ResolveRef", "GetForwardGraph", "GetReverseGraph", "TraceSourceToProduct", "GetGraphExportPayload", "VerifyArtifact", "VerifyDependencyClosure", "VerifyCanonBinding")


class ProvenanceQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
