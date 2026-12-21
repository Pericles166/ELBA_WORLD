from .base import QueryService

SERVICE_ID = "qualification-read-service"
OPERATIONS = ("QueryQualifications", "GetQualification", "GetProfile", "GetSubjectDrift")


class QualificationQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
