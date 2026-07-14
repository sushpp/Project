# LangGraph Agent Architecture

## Agent Role in HCP Interaction Management

The LangGraph agent serves as the **central intelligence layer** between field representatives and the CRM database. Rather than forcing reps through rigid multi-step forms, the agent:

- Accepts natural language descriptions of HCP visits, calls, and conferences
- Automatically resolves HCP identities via search when names are mentioned
- Structures unstructured conversation into CRM-ready data
- Chains multiple tools in a single conversation (search → log → schedule follow-up)
- Provides strategic recommendations based on interaction history

## Graph Structure

```python
StateGraph(AgentState)
  ├── agent      # Groq LLM with bound tools
  ├── tools      # ToolNode executing CRM operations
  └── extract    # Collects tool results & last interaction
```

**State Schema:**
- `messages`: Conversation history (LangGraph `add_messages` reducer)
- `tool_results`: Accumulated tool execution results
- `last_interaction`: Most recently logged/edited interaction

## Tool Implementation Details

### Log Interaction
```python
# Input: hcp_id or hcp_name, interaction_type, notes, products, topics
# Process:
#   1. Resolve HCP if only name provided
#   2. Call Groq (llama-3.3-70b) for summarization + entity extraction
#   3. Map sentiment to InteractionOutcome enum
#   4. INSERT into interactions table
# Output: Serialized interaction with AI-generated summary
```

### Edit Interaction
```python
# Input: interaction_id, optional field updates, reprocess_with_llm flag
# Process:
#   1. Load existing interaction
#   2. Apply partial updates
#   3. Optionally re-run LLM enrichment on updated notes
#   4. UPDATE interactions table
# Output: Updated interaction record
```

## LLM Configuration

| Use Case | Model | Rationale |
|----------|-------|-----------|
| Agent conversation & tool routing | `gemma2-9b-it` | Fast, cost-effective for tool selection |
| Summarization & entity extraction | `llama-3.3-70b-versatile` | Higher quality for complex text analysis |
| Next best action suggestions | `llama-3.3-70b-versatile` | Requires deep context understanding |

## Fallback Mode

When `GROQ_API_KEY` is not configured, the agent operates in rule-based fallback mode with keyword matching, allowing local development and UI testing without API access.
