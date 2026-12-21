from .base import QueryService

SERVICE_ID = "entity-read-service"
OPERATIONS = ("QueryEntities", "GetEntity", "GetLifecycle", "GetLineage", "GetAgencyEpisodes", "GetPoliticalFacets", "GetRelationships")


class EntityQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
