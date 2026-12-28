import operator
from typing import Annotated, TypedDict


class InvestigationState(TypedDict):
    question: str
    findings: Annotated[list[dict], operator.add]
    follow_up_agent: str
    follow_up_question: str	
    follow_up_count: int
    conclusion: str