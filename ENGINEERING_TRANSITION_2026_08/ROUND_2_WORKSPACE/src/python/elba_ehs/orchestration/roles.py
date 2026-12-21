from enum import Enum
from types import MappingProxyType
from typing import Mapping

from .activity_plan import ActivityType


class AgentRole(str, Enum):
    RESEARCHER = "RESEARCHER"
    SOURCE_ANALYST = "SOURCE_ANALYST"
    CAUSAL_ANALYST = "CAUSAL_ANALYST"
    COUNTERFACTUAL_ANALYST = "COUNTERFACTUAL_ANALYST"
    RED_TEAM_REVIEWER = "RED_TEAM_REVIEWER"
    SYNTHESIZER = "SYNTHESIZER"
    WRITER = "WRITER"
    EDITOR = "EDITOR"


# The eight roles approved by the Round-1 WP14 blueprint are deliberately
# non-interchangeable.  This matrix constrains orchestration responsibility;
# capability snapshots remain an additional, independent authorization gate.
ROLE_ACTIVITY_PERMISSIONS: Mapping[AgentRole, frozenset[ActivityType]] = MappingProxyType(
    {
        AgentRole.RESEARCHER: frozenset(
            {ActivityType.SEARCH, ActivityType.QUESTION, ActivityType.CLAIM}
        ),
        AgentRole.SOURCE_ANALYST: frozenset(
            {ActivityType.INGEST, ActivityType.EXTRACT, ActivityType.SEARCH}
        ),
        AgentRole.CAUSAL_ANALYST: frozenset(
            {ActivityType.CLAIM, ActivityType.EXPLAIN}
        ),
        AgentRole.COUNTERFACTUAL_ANALYST: frozenset({ActivityType.COMPARE}),
        AgentRole.RED_TEAM_REVIEWER: frozenset({ActivityType.REVIEW}),
        AgentRole.SYNTHESIZER: frozenset({ActivityType.SYNTHESIZE}),
        AgentRole.WRITER: frozenset({ActivityType.WRITE}),
        AgentRole.EDITOR: frozenset({ActivityType.EDIT}),
    }
)
