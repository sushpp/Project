from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.agent.tools import TOOL_REGISTRY, tool_log_interaction
from app.database import HCP, Interaction, get_db
from app.schemas import (
    AgentToolResult,
    ChatRequest,
    ChatResponse,
    HCPCreate,
    HCPResponse,
    InteractionCreate,
    InteractionResponse,
    InteractionUpdate,
)

router = APIRouter(prefix="/api", tags=["interactions"])


@router.get("/hcps", response_model=list[HCPResponse])
def list_hcps(db: Session = Depends(get_db)):
    return db.query(HCP).order_by(HCP.name).all()


@router.post("/hcps", response_model=HCPResponse)
def create_hcp(payload: HCPCreate, db: Session = Depends(get_db)):
    hcp = HCP(**payload.model_dump())
    db.add(hcp)
    db.commit()
    db.refresh(hcp)
    return hcp


@router.get("/hcps/{hcp_id}", response_model=HCPResponse)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp


@router.get("/interactions", response_model=list[InteractionResponse])
def list_interactions(hcp_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(Interaction).options(joinedload(Interaction.hcp))
    if hcp_id:
        q = q.filter(Interaction.hcp_id == hcp_id)
    return q.order_by(Interaction.interaction_date.desc()).all()


@router.get("/interactions/{interaction_id}", response_model=InteractionResponse)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    interaction = (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == interaction_id)
        .first()
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.post("/interactions", response_model=InteractionResponse)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    result = tool_log_interaction(db, {
        **payload.model_dump(),
        "interaction_date": (payload.interaction_date or datetime.utcnow()).isoformat(),
    })
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    interaction = (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == result["data"]["id"])
        .first()
    )
    return interaction


@router.put("/interactions/{interaction_id}", response_model=InteractionResponse)
def update_interaction(
    interaction_id: int,
    payload: InteractionUpdate,
    db: Session = Depends(get_db),
):
    result = TOOL_REGISTRY["edit_interaction"](db, {
        "interaction_id": interaction_id,
        **payload.model_dump(exclude_none=True),
        "reprocess_with_llm": bool(payload.notes),
    })
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    interaction = (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == interaction_id)
        .first()
    )
    return interaction


@router.post("/chat", response_model=ChatResponse)
def chat_with_agent(payload: ChatRequest, db: Session = Depends(get_db)):
    from app.agent.graph import agent_instance
    import uuid

    session_id = payload.session_id or str(uuid.uuid4())
    result = agent_instance.chat(db, payload.message, session_id, payload.rep_name)
    return ChatResponse(**result)


@router.post("/tools/{tool_name}", response_model=AgentToolResult)
def invoke_tool(tool_name: str, payload: dict, db: Session = Depends(get_db)):
    if tool_name not in TOOL_REGISTRY:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_name}' not found")
    result = TOOL_REGISTRY[tool_name](db, payload)
    return AgentToolResult(
        tool_name=tool_name,
        success=result["success"],
        message=result["message"],
        data=result.get("data"),
    )
