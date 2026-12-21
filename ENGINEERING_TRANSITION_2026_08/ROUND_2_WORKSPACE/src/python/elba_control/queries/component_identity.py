from .base import QueryService

SERVICE_ID = "component-identity-service"
OPERATIONS = ("ListComponents", "GetComponent", "VerifyRuntimeIdentity", "GetProtocolCompatibility")


class ComponentIdentityQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
