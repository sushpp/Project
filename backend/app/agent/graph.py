import json
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from sqlalchemy.orm import Session

from app.agent.tools import TOOL_REGISTRY, get_llm
from app.config import settings


SYSTEM_PROMPT = """You are an AI assistant for field representatives in a life sciences CRM.
You help log and manage interactions with Healthcare Professionals (HCPs).

Available tools:
- log_interaction: Log a new HCP interaction (uses AI for summarization & entity extraction)
- edit_interaction: Modify an existing logged interaction
- search_hcp: Find HCPs by name, specialty, institution, or territory
- get_interaction_history: Retrieve past interactions for an HCP
- schedule_follow_up: Schedule a follow-up visit or call
- suggest_next_action: Get AI recommendation for next sales action

When logging interactions from conversational input:
1. Extract HCP name, interaction type, date, duration, products, topics, and notes
2. Use search_hcp if you need to find the HCP ID
3. Call log_interaction with structured data

Be concise, professional, and confirm actions taken."""


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    tool_results: list[dict[str, Any]]
    last_interaction: dict[str, Any] | None


def _make_langchain_tools(db: Session, rep_name: str):
    @tool
    def log_interaction(
        hcp_id: int | None = None,
        hcp_name: str = "",
        interaction_type: str = "in_person",
        interaction_date: str = "",
        duration_minutes: int | None = None,
        products_discussed: str = "",
        topics: str = "",
        notes: str = "",
        outcome: str = "neutral",
    ) -> str:
        """Log a new HCP interaction. Captures data and uses LLM for summarization and entity extraction."""
        result = TOOL_REGISTRY["log_interaction"](db, {
            "hcp_id": hcp_id,
            "hcp_name": hcp_name,
            "interaction_type": interaction_type,
            "interaction_date": interaction_date or None,
            "duration_minutes": duration_minutes,
            "products_discussed": products_discussed,
            "topics": topics,
            "notes": notes,
            "outcome": outcome,
            "rep_name": rep_name,
        })
        return json.dumps(result)

    @tool
    def edit_interaction(
        interaction_id: int,
        interaction_type: str | None = None,
        duration_minutes: int | None = None,
        products_discussed: str | None = None,
        topics: str | None = None,
        notes: str | None = None,
        outcome: str | None = None,
        reprocess_with_llm: bool = False,
    ) -> str:
        """Edit an existing logged interaction. Set reprocess_with_llm=true to re-summarize notes."""
        payload: dict[str, Any] = {"interaction_id": interaction_id, "reprocess_with_llm": reprocess_with_llm}
        for k, v in [
            ("interaction_type", interaction_type),
            ("duration_minutes", duration_minutes),
            ("products_discussed", products_discussed),
            ("topics", topics),
            ("notes", notes),
            ("outcome", outcome),
        ]:
            if v is not None:
                payload[k] = v
        result = TOOL_REGISTRY["edit_interaction"](db, payload)
        return json.dumps(result)

    @tool
    def search_hcp(query: str = "", specialty: str = "", territory: str = "") -> str:
        """Search healthcare professionals by name, institution, NPI, specialty, or territory."""
        result = TOOL_REGISTRY["search_hcp"](db, {
            "query": query, "specialty": specialty, "territory": territory,
        })
        return json.dumps(result)

    @tool
    def get_interaction_history(
        hcp_id: int | None = None,
        hcp_name: str = "",
        limit: int = 10,
    ) -> str:
        """Retrieve past interaction history for an HCP."""
        result = TOOL_REGISTRY["get_interaction_history"](db, {
            "hcp_id": hcp_id, "hcp_name": hcp_name, "limit": limit,
        })
        return json.dumps(result)

    @tool
    def schedule_follow_up(
        hcp_id: int | None = None,
        hcp_name: str = "",
        scheduled_date: str = "",
        purpose: str = "Follow-up visit",
        interaction_id: int | None = None,
    ) -> str:
        """Schedule a follow-up visit or call with an HCP."""
        result = TOOL_REGISTRY["schedule_follow_up"](db, {
            "hcp_id": hcp_id,
            "hcp_name": hcp_name,
            "scheduled_date": scheduled_date,
            "purpose": purpose,
            "interaction_id": interaction_id,
        })
        return json.dumps(result)

    @tool
    def suggest_next_action(hcp_id: int) -> str:
        """Get AI-powered recommendation for the next best sales action for an HCP."""
        result = TOOL_REGISTRY["suggest_next_action"](db, {"hcp_id": hcp_id})
        return json.dumps(result)

    return [
        log_interaction,
        edit_interaction,
        search_hcp,
        get_interaction_history,
        schedule_follow_up,
        suggest_next_action,
    ]


def build_agent_graph(db: Session, rep_name: str = "Field Rep"):
    tools = _make_langchain_tools(db, rep_name)
    llm = get_llm().bind_tools(tools)
    tool_node = ToolNode(tools)

    def call_model(state: AgentState) -> dict:
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        response = llm.invoke(messages)
        return {"messages": [response]}

    def extract_tool_results(state: AgentState) -> dict:
        tool_results = list(state.get("tool_results", []))
        last_interaction = state.get("last_interaction")
        for msg in state["messages"]:
            if isinstance(msg, ToolMessage):
                try:
                    parsed = json.loads(msg.content)
                    tool_results.append(parsed)
                    if parsed.get("success") and parsed.get("data", {}).get("id"):
                        last_interaction = parsed["data"]
                except json.JSONDecodeError:
                    pass
        return {"tool_results": tool_results, "last_interaction": last_interaction}

    def should_continue(state: AgentState) -> Literal["tools", "extract", "__end__"]:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return "extract"

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", tool_node)
    graph.add_node("extract", extract_tool_results)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {
        "tools": "tools",
        "extract": "extract",
    })
    graph.add_edge("tools", "agent")
    graph.add_edge("extract", END)

    return graph.compile()


class HCPAgent:
    """LangGraph agent managing HCP interactions for field representatives."""

    def __init__(self):
        self._sessions: dict[str, list[BaseMessage]] = {}

    def chat(
        self,
        db: Session,
        message: str,
        session_id: str,
        rep_name: str = "Field Rep",
    ) -> dict[str, Any]:
        if session_id not in self._sessions:
            self._sessions[session_id] = []

        history = self._sessions[session_id]
        history.append(HumanMessage(content=message))

        if not settings.groq_api_key:
            return self._fallback_response(db, message, session_id, rep_name, history)

        graph = build_agent_graph(db, rep_name)
        result = graph.invoke({
            "messages": history,
            "tool_results": [],
            "last_interaction": None,
        })

        self._sessions[session_id] = result["messages"]

        last_ai = next(
            (m for m in reversed(result["messages"]) if isinstance(m, AIMessage) and m.content),
            None,
        )
        reply = last_ai.content if last_ai else "I processed your request."

        tool_calls = []
        for tr in result.get("tool_results", []):
            tool_calls.append({
                "tool": tr.get("message", "").split(".")[0] if tr.get("message") else "unknown",
                "success": tr.get("success", False),
                "message": tr.get("message", ""),
            })

        return {
            "session_id": session_id,
            "reply": reply,
            "tool_calls": tool_calls,
            "interaction": result.get("last_interaction"),
        }

    def _fallback_response(
        self,
        db: Session,
        message: str,
        session_id: str,
        rep_name: str,
        history: list[BaseMessage],
    ) -> dict[str, Any]:
        """Rule-based fallback when Groq API key is not configured."""
        lower = message.lower()
        tool_calls = []

        if "search" in lower or "find" in lower or "who is" in lower:
            words = message.split()
            query = " ".join(w for w in words if w.lower() not in ("search", "find", "for", "hcp", "doctor", "dr."))
            result = TOOL_REGISTRY["search_hcp"](db, {"query": query.strip()})
            tool_calls.append({"tool": "search_hcp", "success": result["success"], "message": result["message"]})
            hcps = result.get("data", {}).get("hcps", [])
            if hcps:
                reply = "Found HCPs:\n" + "\n".join(
                    f"- {h['name']} ({h['specialty']}) at {h['institution']} [ID: {h['id']}]"
                    for h in hcps
                )
            else:
                reply = "No HCPs found matching your query."
        elif "history" in lower:
            result = TOOL_REGISTRY["get_interaction_history"](db, {"hcp_name": message, "limit": 5})
            tool_calls.append({"tool": "get_interaction_history", "success": result["success"], "message": result["message"]})
            reply = result["message"]
        elif "log" in lower or "met with" in lower or "visited" in lower:
            result = TOOL_REGISTRY["log_interaction"](db, {
                "hcp_name": message,
                "notes": message,
                "interaction_type": "in_person",
                "rep_name": rep_name,
            })
            tool_calls.append({"tool": "log_interaction", "success": result["success"], "message": result["message"]})
            reply = result["message"]
        else:
            reply = (
                "I'm your HCP CRM assistant. I can help you log interactions, search HCPs, "
                "view history, edit interactions, schedule follow-ups, and suggest next actions. "
                "Configure GROQ_API_KEY for full AI capabilities."
            )

        history.append(AIMessage(content=reply))
        self._sessions[session_id] = history

        return {
            "session_id": session_id,
            "reply": reply,
            "tool_calls": tool_calls,
            "interaction": None,
        }


agent_instance = HCPAgent()
