import json
from datetime import datetime
from typing import Any, Optional

from langchain_groq import ChatGroq
from sqlalchemy.orm import Session

from app.config import settings
from app.database import FollowUp, HCP, Interaction, InteractionOutcome, InteractionType
from app.schemas import InteractionCreate, InteractionUpdate


def get_llm(use_context_model: bool = False) -> ChatGroq:
    model = settings.groq_context_model if use_context_model else settings.groq_model
    return ChatGroq(
        groq_api_key=settings.groq_api_key,
        model_name=model,
        temperature=0.2,
    )


def _serialize_interaction(interaction: Interaction) -> dict[str, Any]:
    return {
        "id": interaction.id,
        "hcp_id": interaction.hcp_id,
        "hcp_name": interaction.hcp.name if interaction.hcp else None,
        "rep_name": interaction.rep_name,
        "interaction_type": interaction.interaction_type.value,
        "interaction_date": interaction.interaction_date.isoformat(),
        "duration_minutes": interaction.duration_minutes,
        "products_discussed": interaction.products_discussed,
        "topics": interaction.topics,
        "notes": interaction.notes,
        "summary": interaction.summary,
        "outcome": interaction.outcome.value,
        "sentiment_score": interaction.sentiment_score,
        "extracted_entities": interaction.extracted_entities,
    }


def _llm_enrich_interaction(notes: str, products: str, topics: str) -> dict[str, str]:
    """Use Groq LLM for summarization, entity extraction, and sentiment."""
    if not settings.groq_api_key:
        return {
            "summary": notes[:200] if notes else "",
            "extracted_entities": json.dumps({"products": products, "topics": topics}),
            "sentiment_score": "neutral",
        }

    llm = get_llm(use_context_model=True)
    prompt = f"""Analyze this HCP field interaction for a life sciences CRM.

Notes: {notes or 'N/A'}
Products Discussed: {products or 'N/A'}
Topics: {topics or 'N/A'}

Return ONLY valid JSON with keys:
- summary: 2-3 sentence professional summary
- extracted_entities: object with keys products (list), topics (list), concerns (list), action_items (list)
- sentiment_score: one of positive, neutral, negative, follow_up_required

JSON:"""

    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        parsed = json.loads(content)
        return {
            "summary": parsed.get("summary", ""),
            "extracted_entities": json.dumps(parsed.get("extracted_entities", {})),
            "sentiment_score": parsed.get("sentiment_score", "neutral"),
        }
    except Exception:
        return {
            "summary": notes[:200] if notes else "",
            "extracted_entities": json.dumps({"products": products, "topics": topics}),
            "sentiment_score": "neutral",
        }


# ── Tool 1: Log Interaction ──────────────────────────────────────────────────

def tool_log_interaction(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """
    Captures HCP interaction data. Uses LLM for summarization, entity extraction,
    and sentiment analysis from free-text notes.
    """
    hcp_id = payload.get("hcp_id")
    if not hcp_id:
        hcp_name = payload.get("hcp_name", "")
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return {"success": False, "message": f"HCP '{hcp_name}' not found. Use search_hcp first."}
        hcp_id = hcp.id

    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        return {"success": False, "message": f"HCP with id {hcp_id} not found."}

    notes = payload.get("notes", "")
    products = payload.get("products_discussed", "")
    topics = payload.get("topics", "")

    enrichment = _llm_enrich_interaction(notes, products, topics)

    outcome_map = {
        "positive": InteractionOutcome.POSITIVE,
        "neutral": InteractionOutcome.NEUTRAL,
        "negative": InteractionOutcome.NEGATIVE,
        "follow_up_required": InteractionOutcome.FOLLOW_UP_REQUIRED,
    }
    outcome = outcome_map.get(
        enrichment["sentiment_score"],
        InteractionOutcome(payload.get("outcome", "neutral")),
    )

    interaction_type_str = payload.get("interaction_type", "in_person")
    try:
        interaction_type = InteractionType(interaction_type_str)
    except ValueError:
        interaction_type = InteractionType.IN_PERSON

    interaction = Interaction(
        hcp_id=hcp_id,
        rep_name=payload.get("rep_name", "Field Rep"),
        interaction_type=interaction_type,
        interaction_date=datetime.fromisoformat(payload["interaction_date"])
        if payload.get("interaction_date")
        else datetime.utcnow(),
        duration_minutes=payload.get("duration_minutes"),
        products_discussed=products,
        topics=topics,
        notes=notes,
        summary=enrichment["summary"],
        outcome=outcome,
        sentiment_score=enrichment["sentiment_score"],
        extracted_entities=enrichment["extracted_entities"],
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return {
        "success": True,
        "message": f"Interaction logged successfully for Dr. {hcp.name}.",
        "data": _serialize_interaction(interaction),
    }


# ── Tool 2: Edit Interaction ─────────────────────────────────────────────────

def tool_edit_interaction(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Allows modification of previously logged interaction data."""
    interaction_id = payload.get("interaction_id")
    if not interaction_id:
        return {"success": False, "message": "interaction_id is required."}

    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        return {"success": False, "message": f"Interaction {interaction_id} not found."}

    update_fields = [
        "interaction_type", "duration_minutes", "products_discussed",
        "topics", "notes", "outcome", "summary",
    ]
    for field in update_fields:
        if field in payload and payload[field] is not None:
            if field == "interaction_type":
                setattr(interaction, field, InteractionType(payload[field]))
            elif field == "outcome":
                setattr(interaction, field, InteractionOutcome(payload[field]))
            else:
                setattr(interaction, field, payload[field])

    if payload.get("interaction_date"):
        interaction.interaction_date = datetime.fromisoformat(payload["interaction_date"])

    if payload.get("reprocess_with_llm") and interaction.notes:
        enrichment = _llm_enrich_interaction(
            interaction.notes,
            interaction.products_discussed or "",
            interaction.topics or "",
        )
        interaction.summary = enrichment["summary"]
        interaction.extracted_entities = enrichment["extracted_entities"]
        interaction.sentiment_score = enrichment["sentiment_score"]

    interaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(interaction)

    return {
        "success": True,
        "message": f"Interaction {interaction_id} updated successfully.",
        "data": _serialize_interaction(interaction),
    }


# ── Tool 3: Search HCP ───────────────────────────────────────────────────────

def tool_search_hcp(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Search healthcare professionals by name, specialty, institution, or territory."""
    query = payload.get("query", "")
    specialty = payload.get("specialty")
    territory = payload.get("territory")

    q = db.query(HCP)
    if query:
        q = q.filter(
            (HCP.name.ilike(f"%{query}%"))
            | (HCP.institution.ilike(f"%{query}%"))
            | (HCP.npi.ilike(f"%{query}%"))
        )
    if specialty:
        q = q.filter(HCP.specialty.ilike(f"%{specialty}%"))
    if territory:
        q = q.filter(HCP.territory.ilike(f"%{territory}%"))

    results = q.limit(10).all()
    return {
        "success": True,
        "message": f"Found {len(results)} HCP(s).",
        "data": {
            "hcps": [
                {
                    "id": h.id,
                    "name": h.name,
                    "specialty": h.specialty,
                    "institution": h.institution,
                    "territory": h.territory,
                    "npi": h.npi,
                }
                for h in results
            ]
        },
    }


# ── Tool 4: Get Interaction History ─────────────────────────────────────────

def tool_get_interaction_history(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Retrieve past interactions for an HCP to inform field rep strategy."""
    hcp_id = payload.get("hcp_id")
    hcp_name = payload.get("hcp_name")
    limit = payload.get("limit", 10)

    if not hcp_id and hcp_name:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if hcp:
            hcp_id = hcp.id

    if not hcp_id:
        return {"success": False, "message": "Provide hcp_id or hcp_name."}

    interactions = (
        db.query(Interaction)
        .filter(Interaction.hcp_id == hcp_id)
        .order_by(Interaction.interaction_date.desc())
        .limit(limit)
        .all()
    )

    return {
        "success": True,
        "message": f"Retrieved {len(interactions)} interaction(s).",
        "data": {
            "interactions": [_serialize_interaction(i) for i in interactions]
        },
    }


# ── Tool 5: Schedule Follow-Up ───────────────────────────────────────────────

def tool_schedule_follow_up(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Schedule a follow-up visit or call with an HCP."""
    hcp_id = payload.get("hcp_id")
    if not hcp_id:
        hcp_name = payload.get("hcp_name", "")
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            return {"success": False, "message": f"HCP '{hcp_name}' not found."}
        hcp_id = hcp.id

    scheduled_date = payload.get("scheduled_date")
    if not scheduled_date:
        return {"success": False, "message": "scheduled_date is required (ISO format)."}

    purpose = payload.get("purpose", "Follow-up visit")
    follow_up = FollowUp(
        hcp_id=hcp_id,
        interaction_id=payload.get("interaction_id"),
        scheduled_date=datetime.fromisoformat(scheduled_date),
        purpose=purpose,
        status="pending",
    )
    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)

    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    return {
        "success": True,
        "message": f"Follow-up scheduled for Dr. {hcp.name} on {scheduled_date}.",
        "data": {
            "follow_up_id": follow_up.id,
            "hcp_id": hcp_id,
            "scheduled_date": follow_up.scheduled_date.isoformat(),
            "purpose": purpose,
            "status": follow_up.status,
        },
    }


# ── Tool 6: Suggest Next Best Action ─────────────────────────────────────────

def tool_suggest_next_action(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    """AI-powered recommendation for next sales action based on HCP history."""
    hcp_id = payload.get("hcp_id")
    if not hcp_id:
        return {"success": False, "message": "hcp_id is required."}

    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        return {"success": False, "message": f"HCP {hcp_id} not found."}

    interactions = (
        db.query(Interaction)
        .filter(Interaction.hcp_id == hcp_id)
        .order_by(Interaction.interaction_date.desc())
        .limit(5)
        .all()
    )

    history_text = "\n".join(
        f"- {i.interaction_date.date()}: {i.summary or i.notes or 'No notes'} "
        f"(Outcome: {i.outcome.value})"
        for i in interactions
    ) or "No prior interactions."

    if not settings.groq_api_key:
        return {
            "success": True,
            "message": "Suggestion generated (offline mode).",
            "data": {
                "recommendation": "Schedule an in-person visit to discuss recent clinical data.",
                "priority": "medium",
            },
        }

    llm = get_llm(use_context_model=True)
    prompt = f"""You are a life sciences sales strategist. Based on this HCP profile and interaction history,
recommend the single best next action for the field representative.

HCP: Dr. {hcp.name}, {hcp.specialty} at {hcp.institution}
Territory: {hcp.territory or 'Unknown'}

Recent Interactions:
{history_text}

Return ONLY valid JSON with keys: recommendation (string), priority (high/medium/low), rationale (string)
JSON:"""

    try:
        response = llm.invoke(prompt)
        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        parsed = json.loads(content)
        return {
            "success": True,
            "message": "Next best action suggested.",
            "data": parsed,
        }
    except Exception as e:
        return {
            "success": True,
            "message": "Suggestion generated with fallback.",
            "data": {
                "recommendation": "Review recent interaction notes and schedule follow-up.",
                "priority": "medium",
                "rationale": str(e),
            },
        }


TOOL_REGISTRY = {
    "log_interaction": tool_log_interaction,
    "edit_interaction": tool_edit_interaction,
    "search_hcp": tool_search_hcp,
    "get_interaction_history": tool_get_interaction_history,
    "schedule_follow_up": tool_schedule_follow_up,
    "suggest_next_action": tool_suggest_next_action,
}
