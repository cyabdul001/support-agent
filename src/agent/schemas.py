"""The strict form the brain must fill in. Anything that doesn't fit is rejected."""
from enum import Enum

from pydantic import BaseModel, Field

from agent.tickets import Category, ExpectedAction as Action


class Priority(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class TriageResult(BaseModel):
    category: Category
    priority: Priority
    action: Action                                   # auto_reply or escalate
    confidence: float = Field(ge=0.0, le=1.0)        # 0 = guessing, 1 = certain
    reply: str = Field(min_length=1, max_length=1200)  # draft to the customer
    reason: str = Field(min_length=1, max_length=300)  # why — for the human reviewer


class TriageOutcome(BaseModel):
    """What the code decided, after checking the brain's answer against the rules."""
    ticket_id: str
    result: TriageResult
    attempts: int                 # how many tries the brain needed (1 or 2)
    overridden_by: str | None = None  # which code rule changed the brain's decision
