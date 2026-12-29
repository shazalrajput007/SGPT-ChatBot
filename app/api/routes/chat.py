import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage
from langgraph.checkpoint.postgres import PostgresSaver

from app.api.deps import get_current_user_id
from app.db.session import get_session_factory
from app.llm.graph import build_graph, checkpoint_url
from app.llm.providers import extract_text, get_chat_model
from app.llm.registry import ModelSpec, resolve_model
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import conversation_service
from app.utils.sse import sse_event
from starlette.background import BackgroundTask

from app.services import memory_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

SYSTEM_PROMPT = (
    "Tum ek madadgar AI assistant ho. User jis zaban mein poochhe usi mein jawab do. "
    "Jawab Markdown format mein do, aur code hamesha language ke sath code block mein likho."
)


def _resolve_or_400(model_id: str | None) -> ModelSpec:
    spec = resolve_model(model_id)
    if not spec:
        raise HTTPException(status_code=400, detail="Ye model available nahi hai")
    return spec


def _prepare_turn(user_id: uuid.UUID, conversation_id: uuid.UUID | None, user_text: str):
    with get_session_factory()() as db:
        if conversation_id is None:
            conv = conversation_service.create_conversation(
                db, user_id, title=conversation_service.make_title(user_text)
            )
        else:
            conv = conversation_service.get_conversation(db, conversation_id, user_id)
            if not conv:
                raise HTTPException(status_code=404, detail="Conversation nahi mili")

        conversation_service.add_message(db, conv.id, role="user", content=user_text)
        recent = conversation_service.get_recent_messages(db, conv.id, limit=20)

        lc_messages = [SystemMessage(content=SYSTEM_PROMPT)]
        for msg in recent:
            if msg.role == "user":
                lc_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                lc_messages.append(AIMessage(content=msg.content))

        return conv.id, conv.title, lc_messages


def _save_assistant_reply(conversation_id: uuid.UUID, content: str, model_name: str):
    with get_session_factory()() as db:
        conversation_service.add_message(
            db,
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            model=model_name,
        )


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, user_id: uuid.UUID = Depends(get_current_user_id)):
    spec = _resolve_or_400(payload.model)
    conv_id, _, lc_messages = _prepare_turn(user_id, payload.conversation_id, payload.message)

    try:
        result = get_chat_model(spec).invoke(lc_messages)
    except Exception:
        logger.exception("LLM call failed")
        raise HTTPException(status_code=502, detail="Model se jawab nahi aaya")

    reply = extract_text(result.content)
    _save_assistant_reply(conv_id, reply, spec.id)
    return ChatResponse(reply=reply, model=spec.id, conversation_id=conv_id)


@router.post("/stream")
def chat_stream(payload: ChatRequest, user_id: uuid.UUID = Depends(get_current_user_id)):
    spec = _resolve_or_400(payload.model)
    conv_id, conv_title, lc_messages = _prepare_turn(
        user_id, payload.conversation_id, payload.message
    )
    thread = {"configurable": {"thread_id": str(conv_id)}, "recursion_limit": 8}

    def event_generator():
        full_reply: list[str] = []
        status_sent = False
        try:
            yield sse_event({
                "type": "meta",
                "conversation_id": str(conv_id),
                "title": conv_title,
                "model": spec.id,
            })

            memories = memory_service.relevant_memories(user_id, payload.message)

            with PostgresSaver.from_conn_string(checkpoint_url()) as saver:
                graph = build_graph(spec, payload.web_search, saver, memories)

                is_new_thread = saver.get_tuple(thread) is None
                inputs = lc_messages[1:] if is_new_thread else [lc_messages[-1]]

                for chunk, info in graph.stream(
                    {"messages": inputs}, thread, stream_mode="messages"
                ):
                    if info.get("langgraph_node") != "agent":
                        continue
                    if not isinstance(chunk, (AIMessage, AIMessageChunk)):
                        continue

                    has_tool_call = bool(
                        getattr(chunk, "tool_calls", None)
                        or getattr(chunk, "tool_call_chunks", None)
                    )
                    if has_tool_call and not status_sent:
                        status_sent = True
                        yield sse_event({
                            "type": "status",
                            "message": "🔍 Web par search kar raha hoon...",
                        })

                    text = extract_text(chunk.content)
                    if text:
                        full_reply.append(text)
                        yield sse_event({"type": "token", "content": text})

            reply_text = "".join(full_reply)
            if reply_text:
                _save_assistant_reply(conv_id, reply_text, spec.id)

            yield sse_event({"type": "done"})
        except Exception:
            logger.exception("Streaming failed")
            yield sse_event({"type": "error", "message": "Jawab generate karne mein masla aaya."})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
        # Response bhejne ke baad chalega, UI ko intezar nahi karna parta
        background=BackgroundTask(memory_service.remember_from_turn, user_id, payload.message),
    )