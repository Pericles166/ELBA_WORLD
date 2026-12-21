from .base import QueryService

SERVICE_ID = "timeline-causal-read-service"
OPERATIONS = ("QueryTimeline", "GetEvent", "GetProcess", "QueryCausalEdges", "TraceCause", "TraceEffect", "GetExecutionOrder")


class TimelineQueryService(QueryService):
    def __init__(self, providers=None): super().__init__(SERVICE_ID, providers)
