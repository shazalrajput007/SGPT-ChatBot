from datetime import date
import logging
import uuid

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage, trim_messages
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.core.config import get_settings
from app.llm.providers import get_chat_model
from app.llm.tools import web_search

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Tum ek madadgar AI assistant ho. User jis zaban mein poochhe usi mein jawab do. "
    "Jawab Markdown format mein do, aur code hamesha language ke sath code block mein likho. "
    "Agar web search se jawab do to akhir mein sources ke links likho."
)

# Cohere ka Aya Expanse tool calling support nahi karta
NO_TOOL_MODELS = {"cohere:c4ai-aya-expanse-32b"}


def checkpoint_url() -> str:
    # PostgresSaver ko plain postgresql:// URL chahiye
    url = get_settings().DATABASE_URL
    return url.replace("postgresql+psycopg://", "postgresql://")


def _sanitize_history(messages: list) -> list:
    # Broken tool_calls (name=None) aur orphan ToolMessages hatayein
    cleaned = []
    valid_ids: set[str] = set()
    for msg in messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            good_calls = [tc for tc in msg.tool_calls if tc.get("name") and tc.get("id")]
            if len(good_calls) != len(msg.tool_calls):
                msg = msg.model_copy(update={"tool_calls": good_calls, "invalid_tool_calls": []})
            for tc in good_calls:
                valid_ids.add(tc["id"])
        cleaned.append(msg)

    present_tool_ids = {m.tool_call_id for m in cleaned if isinstance(m, ToolMessage)}
    final = []
    for msg in cleaned:
        if isinstance(msg, ToolMessage):
            if msg.tool_call_id in valid_ids:
                final.append(msg)
        elif isinstance(msg, AIMessage) and msg.tool_calls:
            matched = [tc for tc in msg.tool_calls if tc["id"] in present_tool_ids]
            if len(matched) != len(msg.tool_calls):
                msg = msg.model_copy(update={"tool_calls": matched})
            if msg.content or msg.tool_calls:
                final.append(msg)
        else:
            final.append(msg)
    return final


def build_graph(spec, use_search: bool, checkpointer, memories: list[str] | None = None):
    tools = [web_search] if use_search and spec.id not in NO_TOOL_MODELS else []

    if tools and spec.provider == "groq":
        llm_tool = get_chat_model(spec, disable_streaming="tool_calling").bind_tools(tools)
        llm_final = get_chat_model(spec, disable_streaming=False).bind_tools(
            tools, tool_choice="none"
        )
    elif tools:
        llm_tool = get_chat_model(spec).bind_tools(tools)
        llm_final = llm_tool
    else:
        llm_tool = get_chat_model(spec)
        llm_final = llm_tool

    def agent(state: MessagesState, config: RunnableConfig):
        has_tool_result = bool(state["messages"]) and isinstance(
            state["messages"][-1], ToolMessage
        )
        active_llm = llm_final if has_tool_result else llm_tool

        history = trim_messages(
            state["messages"],
            max_tokens=20,
            token_counter=len,  # 20 messages tak
            strategy="last",
            start_on="human",
            include_system=False,
            allow_partial=False,
        )
        history = _sanitize_history(history)

        memory_block = ""
        if memories:
            memory_block = (
                "\n\nUser ke bare mein yaad rakhi hui baatein "
                "(sirf tab use karo jab sawal se relevant hon, warna ignore karo):\n"
                + "\n".join(f"- {m}" for m in memories)
            )

        system = SystemMessage(
            content=f"{SYSTEM_PROMPT}\nAaj ki date: {date.today():%d %B %Y}.{memory_block}"
        )
        return {"messages": [active_llm.invoke([system, *history], config)]}

    g = StateGraph(MessagesState)
    g.add_node("agent", agent)
    g.add_edge(START, "agent")

    if tools:
        g.add_node("tools", ToolNode(tools))
        g.add_conditional_edges("agent", tools_condition)
        g.add_edge("tools", "agent")
    else:
        g.add_edge("agent", END)

    return g.compile(checkpointer=checkpointer)


def delete_checkpoints(conversation_id: uuid.UUID) -> None:
    # Checkpoint cleanup fail ho to bhi conversation delete ka kaam na ruke
    try:
        with PostgresSaver.from_conn_string(checkpoint_url()) as saver:
            saver.delete_thread(str(conversation_id))
    except Exception:
        logger.exception("Checkpoint delete failed for %s", conversation_id)