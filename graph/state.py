# python
from typing import TypedDict, Annotated, List, Optional
import operator


class IncidentState(TypedDict):
    incident_id: str
    logs: str
    metrics: Optional[str]
    alert_ids: Optional[List[str]]
    log_findings: Annotated[List[str], operator.add]
    metric_findings: Annotated[List[str], operator.add]
    probable_component: Optional[str]
    severity: Optional[str]
    root_cause: Optional[str]
    summary: Optional[str]
    recommended_actions: Optional[List[str]]
    graph_trace: Annotated[List[str], operator.add]
    human_approval_required: bool
    human_approved: Optional[bool]
    approval_token: Optional[str]
