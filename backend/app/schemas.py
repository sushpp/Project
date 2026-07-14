from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class InteractionTypeEnum(str, Enum):
    IN_PERSON = "in_person"
    VIRTUAL = "virtual"
    PHONE = "phone"
    EMAIL = "email"
    CONFERENCE = "conference"


class InteractionOutcomeEnum(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    FOLLOW_UP_REQUIRED = "follow_up_required"


class HCPBase(BaseModel):
    name: str
    specialty: str
    institution: str
    npi: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    territory: Optional[str] = None


class HCPCreate(HCPBase):
    pass


class HCPResponse(HCPBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class InteractionBase(BaseModel):
    hcp_id: int
    rep_name: str = "Field Rep"
    interaction_type: InteractionTypeEnum
    interaction_date: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    products_discussed: Optional[str] = None
    topics: Optional[str] = None
    notes: Optional[str] = None
    outcome: InteractionOutcomeEnum = InteractionOutcomeEnum.NEUTRAL


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    interaction_type: Optional[InteractionTypeEnum] = None
    interaction_date: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    products_discussed: Optional[str] = None
    topics: Optional[str] = None
    notes: Optional[str] = None
    outcome: Optional[InteractionOutcomeEnum] = None
    summary: Optional[str] = None


class InteractionResponse(InteractionBase):
    id: int
    summary: Optional[str] = None
    sentiment_score: Optional[str] = None
    extracted_entities: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    hcp: Optional[HCPResponse] = None

    class Config:
        from_attributes = True


class FollowUpCreate(BaseModel):
    hcp_id: int
    interaction_id: Optional[int] = None
    scheduled_date: datetime
    purpose: str


class FollowUpResponse(FollowUpCreate):
    id: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    rep_name: str = "Field Rep"


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    interaction: Optional[InteractionResponse] = None


class AgentToolResult(BaseModel):
    tool_name: str
    success: bool
    message: str
    data: Optional[dict[str, Any]] = None
